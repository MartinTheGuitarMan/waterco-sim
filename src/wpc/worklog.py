"""WaterCo chapter 1 maintenance log and a simulated Copilot. Standalone, seeded, invented text.

Acceptance: decisions/2026-12-20-maintenance-log-acceptance.md. The cast (log quality, delay, AI trust)
is read from the table `who they are`, the same sheet Chat uses in meetings.
"""
import math
import random
import re
from collections import Counter
from datetime import timedelta
from pathlib import Path

from . import checks, company, luck, register

CONTENT = ["symptom", "cause", "fix", "spares"]

# what is really true for each kind of job: detailed symptom, terse symptom, cause, terse cause, fix, spares
KNOW = {
    "bearing": dict(sym="high vibration and a grinding noise at the drive end", tsym="noisy", cause="worn drive-end bearing",
                    tcause="bearing", fix="replaced the drive-end bearing and re-aligned the coupling", spares="bearing set"),
    "seal": dict(sym="water leaking at the shaft seal, warm casing", tsym="leaking", cause="worn mechanical seal",
                 tcause="seal", fix="replaced the mechanical seal and checked the shaft sleeve", spares="seal kit"),
    "winding": dict(sym="tripped on motor overcurrent, high current draw", tsym="tripped", cause="motor winding fault",
                    tcause="motor", fix="megger test failed, motor swapped for the workshop spare", spares="motor"),
    "blockage": dict(sym="low flow and high differential pressure", tsym="low flow", cause="blocked suction strainer",
                     tcause="blocked", fix="cleaned the suction strainer and flushed the line", spares="none"),
    "pm": dict(sym="", tsym="", cause="", tcause="", fix="routine PM: inspected, lubricated, checked alignment and vibration",
               spares="grease"),
}
KNOW["check"] = dict(sym="reported as not sounding right", tsym="reported", cause="", tcause="", fix="checked on site, nothing found", spares="none")
KNOW["stuck"] = dict(sym="did not start when asked, the shaft was hard to turn", tsym="not starting", cause="seized after a long standstill",
                     tcause="seized", fix="freed the shaft, lubricated it and ran it up", spares="none")
KNOW["no load"] = dict(sym="started but could not carry its load", tsym="losing power", cause="old fuel and fouled injectors",
                       tcause="fuel", fix="changed the fuel and filters and ran it under load", spares="none")
KNOW["trip"] = dict(sym="stopped on a trip and would not reset", tsym="tripped", cause="", tcause="", fix="checked on site, reset it and ran it up", spares="none")
KNOW[checks.JOB] = dict(sym="", tsym="", cause="", tcause="", fix="", spares="none")
TYPES = ["bearing", "seal", "winding", "blockage"]
WRONG = {  # plausible but wrong causes an over-creative helper might propose
    "bearing": ["cavitation", "impeller damage", "loose coupling bolts"],
    "seal": ["worn bearing", "pipe vibration", "over-pressure"],
    "winding": ["failed contactor", "supply voltage dip", "worn bearing"],
    "blockage": ["worn impeller", "air in the suction line", "faulty level sensor"],
}


def load_cast(path=None):
    """Read each person's Sim: line from the cast file. Key = nickname in quotes, else first name."""
    path = Path(path) if path else company.load().side.path("who they are")
    cast, key = {}, None
    for line in path.read_text().splitlines():
        m = re.match(r"^### (.+?) — ", line)
        if m:
            name = m.group(1)
            q = re.search(r'"([^"]+)"', name)
            key = q.group(1) if q else name.split()[0]
        elif key and line.startswith("- Sim:"):
            cast[key] = {k: float(v) for k, v in re.findall(r"(\w+) ([0-9.]+)", line)}
            key = None
    return cast


def cause_type_of_text(text):
    """Fault type a free-text cause points to, by keyword; None if it points to none of them."""
    t = text.lower()
    for ftype, keys in (("bearing", ("bearing",)), ("seal", ("seal",)), ("winding", ("winding", "motor")),
                        ("blockage", ("strainer", "block", "clog"))):
        hits = [k for k in keys if k in t]
        if hits and not (ftype == "seal" and "bearing" in t):
            return ftype
    return None


def _cause_of(text):
    for t in (*TYPES, "stuck", "no load"):
        if text in (KNOW[t]["cause"], KNOW[t]["tcause"]):
            return t
    return None


def human_entry(event, author, cast, rng, names):
    """What this person writes for a job. Quality sets how much is filled in and how accurate it is."""
    q = cast[author]["log_quality"]
    kind = event["type"]
    k = KNOW[kind]
    detailed = q >= 0.6
    cause_type = kind
    if kind not in ("pm", checks.JOB, "trip") and rng.random() > 0.6 + 0.4 * q:  # a wrong call in the log, less often for careful people
        cause_type = rng.choice([t for t in TYPES if t != kind])
    ck = KNOW[cause_type]
    e = {"asset_id": event["asset_id"], "symptom": "", "cause": "", "fix": "", "spares": ""}
    if kind == checks.JOB:
        e["fix"] = f"{kind}: {event['what'] + ', ' if detailed else ''}{event['said']}"
        return e, cause_type
    if kind == "check":
        e["symptom"], e["fix"] = k["sym"] if detailed else k["tsym"], k["fix"] if detailed else "nothing found"
        return e, cause_type
    if kind == "trip":
        e["symptom"], e["fix"] = k["sym"] if detailed else k["tsym"], k["fix"] if detailed else "reset"
        return e, cause_type
    if kind == "pm":
        e["fix"] = k["fix"] if detailed else "PM done"
        e["spares"] = k["spares"] if rng.random() < 0.2 + 0.8 * q else ""
        return e, cause_type
    if rng.random() < 0.4 + 0.6 * q:
        e["symptom"] = (k["sym"] + f" on {names[event['asset_id']].lower()}") if detailed else k["tsym"]
    if rng.random() < 0.2 + 0.8 * q:
        e["cause"] = ck["cause"] if detailed else ck["tcause"]
    e["fix"] = (ck["fix"] if detailed else ("fixed" if rng.random() < 1 - q else ck["tcause"] + " replaced"))
    if rng.random() < 0.2 + 0.8 * q:
        e["spares"] = ck["spares"]
    return e, cause_type


class Copilot:
    """A seeded stand-in for the log helper: fills missing or terse fields, tidies wording, nudges on spares.
    With probability `creativity` the cause it proposes is invented (plausible, wrong)."""

    def __init__(self, creativity=0.0, seed=0):
        self.creativity, self.rng = creativity, random.Random(seed)

    def propose(self, entry, event_kind):
        out, invented = {}, False
        if event_kind == "pm":
            if entry["fix"] == "PM done":
                out["fix"] = KNOW["pm"]["fix"]
            if not entry["spares"]:
                out["spares"] = KNOW["pm"]["spares"]
            return out, invented
        guess = _cause_of(entry["cause"]) or next((t for t in TYPES if entry["symptom"] and (
            entry["symptom"] == KNOW[t]["tsym"] or entry["symptom"].startswith(KNOW[t]["sym"]))), None)
        if not entry["cause"] or entry["cause"] == KNOW.get(guess or "", {}).get("tcause"):
            if self.rng.random() < self.creativity:
                base = guess or self.rng.choice(TYPES)
                out["cause"] = self.rng.choice(WRONG[base])
                invented = True
            else:
                g = guess or "bearing"
                out["cause"] = KNOW[g]["cause"]
            if "cause" in out and not invented:
                guess = guess or "bearing"
        if not entry["symptom"]:
            out["symptom"] = KNOW[guess or "bearing"]["tsym"]
        if entry["fix"] in ("fixed", "") or entry["fix"].endswith(" replaced"):
            out["fix"] = KNOW[guess or "bearing"]["fix"] if not invented else entry["fix"]
        if not entry["spares"]:
            out["spares"] = KNOW[guess or "bearing"]["spares"]
        return out, invented


# How people write when a pump was back. Invented, set in decisions/measure-mttr-acceptance.md before the first run.
# q is log quality. Shares are for q = 0 and shrink to nothing at q = 1.
LEFT_EMPTY, WROTE_NOW = 0.4, 0.3
FORGETS, FORGETS_MOST = 0.1, 2.0   # hours of error per hour waited, and the largest standard deviation
ROUNDS_TO = ((0.9, 1), (0.6, 5), (0.0, 30))   # from this quality on: minutes


def running_again(done, logged, q, rng):
    """The sim hour somebody writes for when the pump was running again, or None when they leave it empty."""
    empty, now, error = rng.random(), rng.random(), rng.gauss(0, 1)
    if empty < LEFT_EMPTY * (1 - q):
        return None
    if now < WROTE_NOW * (1 - q):
        return logged
    step = next(m for least, m in ROUNDS_TO if q >= least) / 60
    said = done + error * min(FORGETS * (1 - q) * (logged - done), FORGETS_MOST)
    return max(0.0, min(round(said / step) * step, logged))


def make_events(res, seed):
    """Sim faults that were repaired inside the run, plus the calendar PMs the company has decided on.
    `event` names each one by its machine and kind, so the entry about it has the same luck whatever happened elsewhere."""
    hours = res.t[-1] if res.t else 0
    nth = Counter()

    def next_of(kind, a):
        nth[kind, a] += 1
        return kind, a, nth[kind, a]
    begun = [next_of(e["type"], e["asset_id"]) for e in res.truth]   # all of them, so that one still open does not move the others
    ev = [dict(event=begun[i], type=e["type"], asset_id=e["asset_id"], onset_h=e["onset_h"], work_h=e["repair_h"], idx=i, who=e.get("who"), hours=e.get("hours"))
          for i, e in enumerate(res.truth) if e["repair_h"] is not None and e["repair_h"] <= hours]
    ids = sorted({a for a, _ in res.series if a != res.site})
    for n, a in enumerate(ids):
        ev += [dict(event=("pm", a, round(h * 60)), type="pm", asset_id=a, onset_h=h, work_h=h, idx=-1) for h in company.pm_hours(n, min(hours, res.core_from), res.company) if h < min(res.core_from, res.gone.get(a, res.core_from))]
    ev += [dict(event=("pm", p["asset_id"], round(p["due_h"] * 60)), type="pm", asset_id=p["asset_id"], onset_h=p["due_h"], work_h=p["work_h"], idx=-1, who=p.get("who"), hours=p.get("hours")) for p in res.pms if p["work_h"] <= hours]
    ev += [dict(event=next_of("check", c["asset_id"]), type="check", asset_id=c["asset_id"], onset_h=c["told_h"], work_h=c["work_h"], idx=-1, who=c["who"], hours=c.get("hours")) for c in res.checks if c["who"]]
    for c in res.core.ordered if res.core is not None else ():
        ev.append(dict(event=("ordered check", c["check"], c["asset_id"], round(c["due_h"] * 60)), type=checks.JOB, asset_id=c["asset_id"], onset_h=c["due_h"], work_h=c["t"], idx=-1, who=c["who"][0], hours=c["hours"], what=c["check"], said=c["said"]))
    return sorted(ev, key=lambda e: (e["work_h"], e["asset_id"]))


def author_for(event, choose, co):
    """choose(names): who of them it was."""
    electrical = {event["type"], co.plant.kind(event["asset_id"])} & set(co.fact("jobs for electrical techs", event["work_h"]))
    return choose(co.names(event["work_h"], "tech", "electrical" if electrical else "mechanical"))


def clock(hour, start):
    """A sim hour as the log shows it."""
    return (start + timedelta(hours=hour)).isoformat(timespec="minutes") if start else f"{hour:.2f}h"


def write_entry(event, author, cast, rng, names, copilot=None, accept_all=False, entry_no=0, start=None, at_work=None, listed=None, pick=None, things=None):
    """at_work(person, hour): the hour they can write, from the hour they would have by habit.
    listed(hour): the company's register then; pick: the chance used when the machine is not on it.
    things: what really stands there, {asset id: row}."""
    e, cause_type = human_entry(event, author, cast, rng, names)
    side = dict(author=author, asset_id=event["asset_id"], kind="check" if event["type"] == checks.JOB else event["type"] if event["type"] in ("pm", "check") else "corrective", event_idx=event["idx"],
                true_cause=event["type"], work_h=event["work_h"], onset_h=event["onset_h"], offered=False, accepted=False,
                invented=False, cause_proposed=False, hours=event.get("hours"))
    ld = cast[author]["log_delay"]
    delay = -math.log(max(rng.random(), 1e-9)) * ld * 60.0
    side["logged_h"] = event["work_h"] + delay
    if at_work is not None:
        side["logged_h"] = at_work(author, side["logged_h"], event["work_h"])
    if listed is not None:
        now = listed(side["logged_h"])
        if event["asset_id"] not in now:
            e["asset_id"] = register.nearest(things[event["asset_id"]], now, pick)
        if copilot is not None:
            copilot.listed = now
    if copilot is not None and event["type"] not in ("check", checks.JOB, "trip"):
        sug, invented = copilot.propose(e, event["type"])
        if invented is None:  # a model's proposal: wrongness is judged here, on the truth side, never by the helper
            invented = "cause" in sug and cause_type_of_text(sug["cause"]) != event["type"]
        if sug:
            side["offered"] = True
            side["cause_proposed"] = "cause" in sug
            side["invented"] = invented and "cause" in sug
            if accept_all or rng.random() < cast[author]["ai_trust"]:
                e.update(sug)
                side["accepted"] = True
    c = _cause_of(e["cause"]) if e["cause"] else None
    side["cause_filled"] = bool(e["cause"])
    side["cause_true"] = None if event["type"] == "pm" or not e["cause"] else (c == event["type"])
    if side["accepted"] and side["invented"]:
        side["cause_true"] = False
    when = clock(side["logged_h"], start)
    row = {"entry_id": f"WO-{entry_no:05d}", **{k: e[k] for k in ("asset_id", "symptom", "cause", "fix")}, "time": when,
           "spares": e["spares"]}
    side["entry_id"] = row["entry_id"]
    return row, side


def writing_time(res):
    """From the dated change on, nobody writes outside their working time."""
    if res.core is None:
        return None

    def when(author, habit, done):
        if habit < res.write_from:
            return habit
        at = res.core.next_present(author, habit)
        return done if at is None else at   # gone before the next shift: written when the job ended
    return when


def build_log(res, cast, seed, copilot=None, accept_all=False):
    """Everything written so far. An entry about work done before the start week of `luck-1-own` uses the shared dice, in the old order; later ones have their own."""
    shared, own = random.Random(seed * 7919 + 1), luck.Luck(seed)
    rows, sides, at_work = [], [], writing_time(res)
    if copilot is not None:
        copilot.spares = list(res.company.plant.prices)
    for n, ev in enumerate(make_events(res, seed), 1):
        a, named = ev["asset_id"], ev["work_h"] >= res.luck_from
        dice = lambda what, old: own.draw(what, ev["event"]) if named else old()
        rng = dice("entry", lambda: shared)
        choose = (lambda names: own.pick(names, "author", ev["event"])) if named else rng.choice
        names = {a: res.company.register(ev["work_h"]).get(a, {}).get("name") or res.company.plant.kind(a)}   # no name on the list: they write what kind it is
        row, side = write_entry(ev, ev.get("who") or author_for(ev, choose, res.company), cast, rng, names, copilot, accept_all, n, res.start, at_work,
                                res.company.register, dice("vague", lambda: random.Random(f"{seed}|register|{n}")), res.company.plant.things)
        for k in set(CONTENT) - set(res.company.fact("log fields", ev["work_h"])):
            row[k] = ""  # the company's log has no such column
        row[company.RUNNING] = ""
        if company.RUNNING in res.company.fact("log fields", side["logged_h"]) and side["kind"] == "corrective":
            back = running_again(ev["work_h"], side["logged_h"], cast[side["author"]]["log_quality"], dice("running again", lambda: random.Random(f"{seed}|{company.RUNNING}|{n}")))
            if back is not None:
                row[company.RUNNING] = clock(back, res.start)
        row["_onset_h"] = ev["onset_h"]
        rows.append(row)
        sides.append(side)
    return rows, sides


def completeness(rows):
    return sum(1 for r in rows for k in CONTENT if r[k]) / max(1, len(rows) * len(CONTENT))


def validate_log(rows, dropdown):
    """Problems in a log; empty means sound."""
    bad, ok_ids = [], set(dropdown)
    for i, r in enumerate(rows):
        extra = set(r) - set(company.LOG_COLUMNS) - {"_onset_h"}
        if extra:
            bad.append(f"row {i}: extra fields {sorted(extra)}")
        if r.get("asset_id") not in ok_ids:
            bad.append(f"row {i}: asset id {r.get('asset_id')!r} not in the dropdown")
        if not any(r.get(k) for k in CONTENT):
            bad.append(f"row {i}: all content fields empty")
    return bad


def validate_timing(sides):
    """Work must come after the fault began (a routine PM may start on its own date) and logging after the work."""
    bad = []
    for s in sides:
        strict = s["kind"] == "corrective"
        if (s["work_h"] <= s["onset_h"]) if strict else (s["work_h"] < s["onset_h"]):
            bad.append(f"{s['entry_id']}: work time is not after the fault began")
        if s["logged_h"] < s["work_h"]:
            bad.append(f"{s['entry_id']}: logged before the work was done")
    return bad
