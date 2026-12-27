"""How WaterCo works, read from the company's own files: org/how-we-work.csv and org/crew.csv.

Acceptance: decisions/company-facts-acceptance.md. The code knows which facts it needs and what kind of value each is,
never the value: a missing or broken file stops the run. A change is a new line with a later from_week.
"""
import csv
import re
from pathlib import Path

from . import approved, assets, checks, package, plant, register

FACTS_FILE, CREW_FILE, SPARES_FILE = "org/how-we-work.csv", "org/crew.csv", "org/spares.csv"
CAST_FILE = package.ROOT / package.ORG / "characters.md"   # who they are, for the log and the meetings
RUNNING = "running again"  # when the pump was back, as the tech wrote it; the company says from which week the log has it
LOG_COLUMNS = ["entry_id", "asset_id", "symptom", "cause", "fix", "time", "spares", RUNNING]  # what the sim can write in a log


class CompanyError(ValueError):
    pass


def _number(lo, hi=None, whole=False):
    def read(v):
        x = float(v)
        if not (lo <= x and (hi is None or x <= hi)) or (whole and x != int(x)):
            raise ValueError
        return int(x) if whole else x
    read.wants = f"a {'whole ' if whole else ''}number from {lo:g}" + ("" if hi is None else f" to {hi:g}")
    return read


def _names(v):
    out = [x.strip() for x in v.split(";")]
    if not all(out):
        raise ValueError
    return out


def _text(v):
    if not v:
        raise ValueError
    return v


PUMP_RULES = ("running first", "duty first", "fewest hours")  # what the sim can follow


def _log_fields(v):
    out = _names(v)
    if not {"entry_id", "asset_id", "time"} <= set(out) <= set(LOG_COLUMNS) or len(set(out)) != len(out):
        raise ValueError
    return out


def _rounds(v):
    out = [(int(h), who.strip()) for h, _, who in (x.partition(" ") for x in _names(v))]
    if any(not 0 <= h < 24 or not who for h, who in out):
        raise ValueError
    return out


def _pump_rule(v):
    out = _names(v)
    if not out or not set(out) <= set(PUMP_RULES):
        raise ValueError
    return out


def _hours(v):
    out = [float(x) for x in _names(v)]
    if not out or any(not 0 <= h < 24 for h in out):
        raise ValueError
    return out


_pump_rule.wants, _hours.wants = "one or more of " + ", ".join(PUMP_RULES), "hours from 0 to 24, separated by ;"
_rounds.wants = "an hour and a name, separated by ;"
_names.wants, _text.wants = "names separated by ;", "some text"
_log_fields.wants = "entry_id, asset_id, time and any of " + ", ".join(LOG_COLUMNS)
KINDS = {
    "on-call rota": _names, "on-call mandate (SEK)": _number(0), "safety asset types": _names,
    "day shift starts (hour)": _number(0, 24), "day shift ends (hour)": _number(0, 24),
    "night starts (hour)": _number(0, 24), "night ends (hour)": _number(0, 24),
    "PM interval (days)": _number(0, whole=True), "storage setpoint (share)": _number(0.05, 0.98),
    "labour rate (SEK per hour)": _number(0), "hours booked per job": _number(0),
    "weeks between tier 3 meetings": _number(1, whole=True), "weeks between tier 4 meetings": _number(1, whole=True),
    "log fields": _log_fields, "jobs for electrical techs": _names, "walkdown team": _text,
    "operator rounds (hour and who)": _rounds, "tech time on other work (share)": _number(0, 0.99),
    "which pump runs": _pump_rule, "days between pump swaps": _number(0, whole=True),
    "backwash starts (hour)": _hours, "backwash length (hours)": _number(0, 24),
}
ROLES = ("engineer", "tech", "operator", "CEO", "left")


def _table(root, file, header, key):
    """{key: {first week: row}} in file order, with every problem found."""
    path = Path(root) / file
    if not path.is_file():
        raise CompanyError(f"{file} is missing")
    with open(path, newline="") as f:
        rows = list(csv.reader(f))
    if not rows or rows[0] != header:
        raise CompanyError(f"{file}: the first line must be {','.join(header)}")
    out, bad = {}, []
    for n, r in enumerate(rows[1:], 2):
        if not r:
            continue
        if len(r) != len(header):
            bad.append(f"line {n}: has {len(r)} columns, needs {len(header)}")
            continue
        row = dict(zip(header, (x.strip() for x in r)))
        if not re.fullmatch(r"[1-9][0-9]*", row["from_week"]):
            bad.append(f"line {n}: from_week {row['from_week']!r} is not a whole number from 1 up")
            continue
        name = row[key] if isinstance(key, str) else " / ".join(row[c] for c in key)
        weeks = out.setdefault(name, {})
        if int(row["from_week"]) in weeks:
            bad.append(f"line {n}: {name!r} is given twice for week {row['from_week']}")
        weeks[int(row["from_week"])] = row
    return out, bad


class Company:
    def __init__(self, facts, crew, spares=None, paired=None, entries=None, ordered=None, approved=None, root=package.ROOT):
        self.root = root   # the folder this company lies in
        self.approved = approved or {}  # {(job, step): {week: line}}: new equipment and what has to be done for it
        self.ordered = ordered or {}  # {check: {week: line}}: what the company sends people to look at
        self.entries, self._registers, self._start = entries or {}, {}, None  # {asset id: {week: line}}: what the company decided about its register
        self.paired = paired or {}  # {learner: {week: with whom, or nobody}}
        self.spares = spares or {}  # {part: {week: how many to keep on the shelf}}
        self.facts, self.crew = facts, crew  # {fact: {week: text}}, {person: {week: row}}
        self._read = {k: {w: KINDS[k](v) for w, v in ws.items()} for k, ws in facts.items()}

    @staticmethod
    def _at(weeks, hour):
        now = int(hour // 168) + 1
        past = [w for w in weeks if w <= now]
        return weeks[max(past)] if past else None

    def fact(self, name, hour=0.0):
        return self._at(self._read[name], hour)

    def people(self, hour=0.0, role=None, trade=None):
        """Rows of the people at work, in file order; optionally one role or one trade."""
        now = [r for r in (self._at(ws, hour) for ws in self.crew.values()) if r and r["role"] != "left"]
        return [r for r in now if role in (None, r["role"]) and (trade is None or r[trade] == "yes")]

    def names(self, hour=0.0, role=None, trade=None):
        return [r["person"] for r in self.people(hour, role, trade)]

    def person(self, name, hour=0.0):
        return self._at(self.crew[name], hour)

    def keep(self, part, hour=0.0):
        """How many of a part the company keeps on the shelf."""
        return self._at(self.spares[part], hour)

    def pairs(self, hour=0.0):
        """[(learner, with whom)] now."""
        return [(a, b) for a, ws in self.paired.items() if (b := self._at(ws, hour))]

    @property
    def plant(self):
        """What really stands there. Hidden: the sim reads it, the company does not."""
        return plant.load(self.root)

    def register(self, hour=0.0):
        """The company's own asset list now, {asset id: row}. It may differ from the plant. Not to be written to."""
        week = max((w for w in register.weeks(self.entries) if w <= int(hour // 168) + 1), default=0)
        if week not in self._registers:
            self._start = self._start or assets.build(root=self.root)
            self._registers[week] = register.at(self._start, self.entries, week)
        return self._registers[week]

    def table(self):
        """Everything as plain text for the night's memory: {name: {week: value}}."""
        out = {f"fact {k}": {str(w): v for w, v in ws.items()} for k, ws in self.facts.items()}
        out.update({f"person {k}": {str(w): "; ".join(r[c] for c in CREW_HEADER[1:-1]) for w, r in ws.items()} for k, ws in self.crew.items()})
        out.update({f"spares {k}": {str(w): str(v) for w, v in ws.items()} for k, ws in self.spares.items()})
        out.update({f"pair {k}": {str(w): v for w, v in ws.items()} for k, ws in self.paired.items()})
        out.update({f"register {k}": {str(w): "; ".join(r[c] for c in register.HEADER[1:-2]) for w, r in ws.items()} for k, ws in self.entries.items()})
        out.update({f"check {k}": {str(w): "; ".join(r[c] for c in checks.HEADER[1:-2]) for w, r in ws.items()} for k, ws in self.ordered.items()})
        out.update({f"approved {k}": {str(w): "; ".join(r[c] for c in approved.HEADER[2:-2]) for w, r in ws.items()} for k, ws in self.approved.items()})
        return out


FACTS_HEADER = ["fact", "value", "from_week", "note"]
CREW_HEADER = ["person", "role", "mechanical", "electrical", "on-call habit", "from_week"]
SPARES_HEADER = ["part", "keep on the shelf", "from_week", "note"]
PAIRS_FILE = "org/pairs.csv"   # who learns beside whom. The company makes it when it decides to; without it nobody is paired
PAIRS_HEADER = ["learner", "with", "from_week", "note"]
_cache = {}


def entries(root, start=None):
    """(the company's entries in its register, what is wrong with them). start = the starting list."""
    if not (Path(root) / register.FILE).is_file():
        return {}, []
    out, bad = _table(root, register.FILE, register.HEADER, "asset_id")
    bad = bad or register.problems(start or assets.build(root=root), out, root)
    return out, [f"{register.FILE}: {b}" for b in bad]


def load(root=package.ROOT):
    """The company's files, checked. Every problem is reported at once."""
    paths = [Path(root) / FACTS_FILE, Path(root) / CREW_FILE, Path(root) / SPARES_FILE, Path(root) / PAIRS_FILE, Path(root) / register.FILE, Path(root) / checks.FILE, Path(root) / approved.FILE, Path(root) / assets.FILE, Path(root) / assets.CRITICALITY]
    key = tuple((str(p), p.stat().st_mtime_ns, p.stat().st_size) if p.is_file() else str(p) for p in paths)
    if key in _cache:
        return _cache[key]
    raw, bad = _table(root, FACTS_FILE, FACTS_HEADER, "fact")
    bad = [f"{FACTS_FILE}: {b}" for b in bad]
    for name in sorted(set(KINDS) - set(raw)):
        bad.append(f"{FACTS_FILE}: {name!r} is missing")
    for name, weeks in raw.items():
        if name not in KINDS:
            bad.append(f"{FACTS_FILE}: the sim does not know the fact {name!r}")
            continue
        if 1 not in weeks:
            bad.append(f"{FACTS_FILE}: {name!r} has no value for week 1")
        for w, r in weeks.items():
            try:
                KINDS[name](r["value"])
            except ValueError:
                bad.append(f"{FACTS_FILE}: {name!r} from week {w} must be {KINDS[name].wants}, got {r['value']!r}")
    crew, more = _table(root, CREW_FILE, CREW_HEADER, "person")
    bad += [f"{CREW_FILE}: {b}" for b in more]
    for name, weeks in crew.items():
        for r in weeks.values():
            if r["role"] not in ROLES:
                bad.append(f"{CREW_FILE}: {name}: role must be one of {', '.join(ROLES)}, got {r['role']!r}")
            if not {r["mechanical"], r["electrical"]} <= {"yes", "no"}:
                bad.append(f"{CREW_FILE}: {name}: mechanical and electrical must be yes or no")
    spares, more = _table(root, SPARES_FILE, SPARES_HEADER, "part")
    bad += [f"{SPARES_FILE}: {b}" for b in more]
    for part, weeks in spares.items():
        if 1 not in weeks:
            bad.append(f"{SPARES_FILE}: {part!r} has no value for week 1")
        for r in weeks.values():
            if not re.fullmatch(r"[0-9]+", r["keep on the shelf"]):
                bad.append(f"{SPARES_FILE}: {part!r}: keep on the shelf must be a whole number from 0 up, got {r['keep on the shelf']!r}")
    paired = {}
    if paths[3].is_file():
        paired, more = _table(root, PAIRS_FILE, PAIRS_HEADER, "learner")
        bad += [f"{PAIRS_FILE}: {b}" for b in more]
    listed, more = entries(root)
    bad += more
    ordered = {}
    if paths[5].is_file():
        ordered, more = _table(root, checks.FILE, checks.HEADER, "check")
        bad += [f"{checks.FILE}: {b}" for b in more or checks.problems(ordered, root)]
    steps = {}
    if paths[6].is_file():
        steps, more = _table(root, approved.FILE, approved.HEADER, approved.KEY)
        bad += [f"{approved.FILE}: {b}" for b in more or approved.problems(steps, root)]
    if not bad:
        co = Company({k: {w: r["value"] for w, r in ws.items()} for k, ws in raw.items()}, crew,
                     {k: {w: int(r["keep on the shelf"]) for w, r in ws.items()} for k, ws in spares.items()},
                     {k: {w: r["with"] for w, r in ws.items()} for k, ws in paired.items()}, listed, ordered, steps, root)
        for w in sorted({w for t in (raw, crew, paired, ordered, steps) for ws in t.values() for w in ws}):
            h = 168.0 * (w - 1)
            for e in co.fact("on-call rota", h):
                if e not in co.names(h):
                    bad.append(f"{FACTS_FILE}: {e} is on the on-call rota in week {w} but not at work in {CREW_FILE}")
            for _, e in co.fact("operator rounds (hour and who)", h):
                if e not in co.names(h, "operator"):
                    bad.append(f"{FACTS_FILE}: {e} walks a round in week {w} but is not an operator in {CREW_FILE}")
            both = [p for pair in co.pairs(h) for p in pair]
            bad += [f"{PAIRS_FILE}: {p} is in a pair in week {w} but is not a tech at work" for p in both if p not in co.names(h, "tech")]
            bad += [f"{PAIRS_FILE}: {p} is in two pairs in week {w}" for p in sorted({p for p in both if both.count(p) > 1})]
            sent = [(checks.FILE, name, r) for name, _, r in checks.at(ordered, h)] + [(approved.FILE, " / ".join(k), r) for k, r in approved.at(steps, h).items()]
            for file, name, r in sent:
                there = {p: co.person(p, h) for p in checks.split(r["who"]) if p in co.names(h)}
                bad += [f"{file}: {name!r}: {p} is not at work in week {w}" for p in checks.split(r["who"]) if p not in there]
                if there and r["trade"] and not any(x[r["trade"]] == "yes" for x in there.values()):
                    bad.append(f"{file}: {name!r}: nobody who goes has the {r['trade']} trade in week {w}")
            for trade in ("mechanical", "electrical"):
                if not co.people(h, "tech", trade):
                    bad.append(f"{CREW_FILE}: no {trade} tech in week {w}")
    if bad:
        raise CompanyError("; ".join(bad))
    _cache[key] = co
    return co


def wait_for_day_shift(hour, co):
    """Hours until a day shift is on."""
    h, a, b = hour % 24, co.fact("day shift starts (hour)", hour), co.fact("day shift ends (hour)", hour)
    return 0.0 if a <= h < b else (a - h) % 24


def pm_due(last, n, day, co):
    """Is the n-th rotating asset (by asset id) due for PM on this day? `last` remembers the day of each one's latest."""
    every = co.fact("PM interval (days)", 24.0 * day)
    if n not in last:
        first = co.fact("PM interval (days)")
        last[n] = (n * 7) % first - first if first else 0
    if every and day - last[n] >= every:
        last[n] = day
        return True
    return False


def pm_hours(n, hours, co):
    """When the n-th rotating asset gets its PM on the calendar, up to `hours`."""
    last = {}
    return [d * 24 + 10 for d in range(int((hours - 10) // 24) + 1 if hours >= 10 else 0) if pm_due(last, n, d, co)]


def rewrites(before, now, weeks_done):
    """Facts that would now have another value in a finished week. before = Company.table() from the night's state, or None."""
    if before is None:
        return []
    at = lambda weeks, w: next((weeks[k] for k in sorted(weeks, key=int, reverse=True) if int(k) <= w), None)
    bad = []
    for name in sorted(set(before) | set(now)):
        for w in range(1, weeks_done + 1):
            old, new = at(before.get(name, {}), w), at(now.get(name, {}), w)
            if old != new:
                bad.append(f"{name} would change in week {w}, which has already run ({old!r} to {new!r})")
                break
    return bad
