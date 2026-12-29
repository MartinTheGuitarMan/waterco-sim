"""Jobs the company has approved: new equipment, step by step from paper to use.

Acceptance: decisions/approved-jobs-acceptance.md. The company's file says which steps, in which order and by whom; the hidden goods file says
when a supplier really delivers. The company sees the promise, and the delivery when it comes.
"""
import random
import re
from pathlib import Path

from . import package, water

# its table: the company makes it when it has decided the steps
HEADER = ["job", "step", "kind", "goods", "places", "who", "trade", "hours", "after", "low_limit_m", "every_days", "from_week", "decision"]
KEY = ("job", "step")
PAPER, CHECK, ORDER, INSTALL, TEST = KINDS = ("paper", "check", "order", "install", "test")
JOB = "approved job"   # what such work is called in the core
GOODS = "goods.csv"
GOODS_FIELDS = ["goods", "promised_days", "lead_from_days", "lead_to_days", "install_hours", "test_hours", "first_test_fails", "measures", "note"]
LOW = "low pressure"


def split(text):
    return [x.strip() for x in text.split(";") if x.strip()]


def goods(where=None):
    """What the sim can deliver: {goods: numbers}. Hidden, except the promise."""
    out, bad, pkg = {}, [], package.at(where)
    for r in water._rows(pkg.plant / GOODS, GOODS_FIELDS, GOODS):
        g = dict(measures=r["measures"])
        if r["goods"] in out or not r["goods"]:
            bad.append(f"{r['goods']!r}: needs a name of its own")
        if r["measures"] not in ("", LOW):
            bad.append(f"{r['goods']}: the Matrix cannot measure {r['measures']!r}")
        for c in GOODS_FIELDS[1:7]:
            try:
                g[c] = float(r[c])
            except ValueError:
                g[c] = -1.0
            if not 0 <= g[c] < 1e5 or c.endswith("_hours") and g[c] == 0 or c == "first_test_fails" and g[c] >= 1:
                bad.append(f"{r['goods']}: {c} cannot be {r[c]!r}")
        if g["lead_from_days"] > g["lead_to_days"]:
            bad.append(f"{r['goods']}: lead_from_days is after lead_to_days")
        out[r["goods"]] = g
    if bad:
        raise water.NetworkError(f"{pkg.label(pkg.plant / GOODS)}: " + "; ".join(bad))
    return out


def at(entries, hour):
    """{(job, step): line} that hold now."""
    now, out = int(hour // 168) + 1, {}
    for weeks in entries.values():
        past = [w for w in weeks if w <= now]
        if past:
            r = weeks[max(past)]
            out[r["job"], r["step"]] = r
    return out


def begun(entries, hour):
    return bool(at(entries, hour))


def before(lines, key):
    """Every step this one waits for, near and far; None if it goes round in a circle."""
    seen, todo = set(), [(key[0], s) for s in split(lines[key]["after"])]
    while todo:
        k = todo.pop()
        if k == key:
            return None
        if k not in seen and k in lines:
            seen.add(k)
            todo += [(k[0], s) for s in split(lines[k]["after"])]
    return seen


def problems(entries, root):
    """What is wrong with the file, whatever the sim can deliver."""
    bad = []
    number = lambda text: re.fullmatch(r"\d+(\.\d+)?", text) and float(text) > 0
    for weeks in entries.values():
        if len({r["kind"] for r in weeks.values()}) > 1:
            r = next(iter(weeks.values()))
            bad.append(f"{r['job']!r}, {r['step']!r}: a step cannot change kind")
        for w, r in weeks.items():
            say = lambda text: bad.append(f"{r['job']!r}, {r['step']!r} from week {w}: {text}")
            k, places, who = r["kind"], split(r["places"]), split(r["who"])
            if not r["job"] or not r["step"] or ";" in r["step"]:
                say("needs a job and a step, without ';'")
            if k not in KINDS:
                say(f"kind must be one of {', '.join(KINDS)}, got {k!r}")
                continue
            if not re.fullmatch(r"decisions/[\w.-]+\.md", r["decision"]) or not (Path(root) / r["decision"]).is_file():
                say(f"no decision file {r['decision']!r}")
            desk = k in (PAPER, CHECK)
            if desk and (not number(r["hours"]) or not who):
                say(f"a {k} needs who and hours")
            if not desk and r["hours"]:
                say("hours are only for paper and check: the rest takes the time it takes")
            if desk and (places or r["goods"] or r["trade"]) or not desk and not (places and r["goods"]):
                say(f"a {k} has no goods, places or trade" if desk else f"a {k} needs goods and places")
            if len(set(places)) != len(places) or len(set(who)) != len(who) or len(who) > 2:
                say("places are named once each, and who is one or two names")
            if k == ORDER and (who or r["trade"]):
                say("an order needs no who and no trade")
            if k in (INSTALL, TEST) and r["trade"] not in ("mechanical", "electrical"):
                say(f"trade must be mechanical or electrical, got {r['trade']!r}")
            if r["every_days"] and (k != TEST or not re.fullmatch(r"[1-9]\d*", r["every_days"])):
                say("every_days is a whole number of days, for a test")
            if r["low_limit_m"] and (k != TEST or not number(r["low_limit_m"])):
                say("low_limit_m is metres of water, for a test")
    if bad:
        return bad
    for w in sorted({w for ws in entries.values() for w in ws}):
        lines = at(entries, 168.0 * (w - 1))
        for key, r in lines.items():
            say = lambda text: bad.append(f"{key[0]!r}, {key[1]!r} in week {w}: {text}")
            if gone := [s for s in split(r["after"]) if (key[0], s) not in lines]:
                say(f"waits for {', '.join(gone)}, which the job does not have")
            past = before(lines, key)
            if past is None:
                say("waits for itself")
                continue
            need = {INSTALL: ORDER, TEST: INSTALL}.get(r["kind"])
            for p in split(r["places"]) if need else ():
                if not any(lines[k]["kind"] == need and lines[k]["goods"] == r["goods"] and p in split(lines[k]["places"]) for k in past):
                    say(f"no {need} of {r['goods']} for {p} comes before it")
            if r["kind"] == CHECK:
                wrote = [lines[key[0], s] for s in split(r["after"]) if (key[0], s) in lines and lines[key[0], s]["kind"] == PAPER]
                if not wrote:
                    say("a check comes right after the paper it reads")
                if same := {p for x in wrote for p in split(x["who"])} & set(split(r["who"])):
                    say(f"{', '.join(sorted(same))} cannot check their own paper")
            twice = [k for k, o in lines.items() if k < key and o["kind"] == r["kind"] == ORDER and o["job"] == r["job"] and o["goods"] == r["goods"] and set(split(o["places"])) & set(split(r["places"]))]
            if twice:
                say("the same goods are ordered twice for one place")
    return bad


def refused(entries, known, units, file="approved jobs"):
    """What the sim cannot carry out, by name. known = the goods file, units = {place: it can measure pressure there}."""
    bad = []
    for weeks in entries.values():
        for w, r in weeks.items():
            say = lambda text: bad.append(f"{file}: {r['job']!r}, {r['step']!r} from week {w}: {text}")
            if r["goods"] and r["goods"] not in known:
                say(f"the sim has no goods {r['goods']!r}")
                continue
            measures = r["goods"] and known[r["goods"]]["measures"]
            for p in split(r["places"]):
                if p not in units:
                    say(f"there is no place {p!r}")
                elif measures and not units[p]:
                    say(f"there is no {measures} to measure at {p}")
            if r["kind"] == TEST and bool(measures) != bool(r["low_limit_m"]):
                say(f"a test of {r['goods']} " + ("needs the low_limit_m the company has decided" if measures else "has no low_limit_m"))
    return bad


class Approved:
    """Where every approved job is. `core` gives people and time."""

    def __init__(self, core, entries, known):
        self.core, self.entries, self.goods = core, entries, known
        self.steps = {}     # {(job, step, place): dict(began, done, line, ...)}
        self.log = []       # (hour, job, step, place, what): everything the company could have noticed
        self.sounding, self.alarms = {}, []

    def rng(self, what, *key):
        return random.Random(f"approved {self.core.seed} {what} {' | '.join(key)}")

    def ready(self, lines, key, place, t):
        """Is everything this step waits for done, at this place or, if the step before is not by place, at all?"""
        for s in split(lines[key]["after"]):
            p = split(lines[key[0], s]["places"]) or [""]
            for q in [place] if place in p else p:
                if (self.steps.get((key[0], s, q)) or {}).get("done") is None:
                    return False
        return True

    def step(self, t):
        for k, s in self.steps.items():
            if s["line"]["kind"] == ORDER and s["done"] is None and s["arrives"] <= t:
                s["done"] = t
                self.log.append((t, *k, "delivered"))
        lines = at(self.entries, t)
        for key, r in lines.items():
            for place in split(r["places"]) or [""]:
                k = (*key, place)
                if k in self.steps:
                    again = self.steps[k].get("again")
                    if again is not None and t >= again:
                        self.steps[k].update(again=None, line=r)
                        self.work(k, r, t)
                elif self.ready(lines, key, place, t):
                    if r["kind"] != ORDER:
                        self.steps[k] = dict(line=r, began=t, done=None)
                        self.work(k, r, t)
                    elif self.core.on_shift(t):
                        g = self.goods[r["goods"]]
                        self.steps[k] = dict(line=r, began=t, done=None, promised=t + 24 * g["promised_days"], arrives=t + 24 * self.rng("delivery", *k).uniform(g["lead_from_days"], g["lead_to_days"]))
                        self.log.append((t, *k, "ordered"))

    def work(self, k, r, t):
        hours = float(r["hours"]) if r["hours"] else self.goods[r["goods"]]["install_hours" if r["kind"] == INSTALL else "test_hours"]
        x = self.core.add_job(t, self.core.place(k[2]), JOB, hours, t + self.core.until_day_shift(t), "the company", f"{k[0]}: {k[1]}", event=self.core.event("approved job", k))
        x.update(approved=k, sent=split(r["who"]), trade=r["trade"])

    def worked(self, x, t):
        """A piece of work is finished."""
        k, who = x["approved"], [p for p in (x["person"], x["other"]) if p]
        s = self.steps[k]
        s.setdefault("by", []).append((t, who, x["spent"]))
        if s["line"]["kind"] != TEST:
            s["done"] = t
            self.log.append((t, *k, {PAPER: "written", CHECK: "checked", INSTALL: "installed"}[s["line"]["kind"]]))
            return
        if s["done"] is None:
            tries = s["tries"] = s.get("tries", 0) + 1
            if self.rng("test", *k, str(tries)).random() < self.goods[s["line"]["goods"]]["first_test_fails"]:
                s["again"] = 24.0 * (int(t // 24) + 1)
                self.log.append((t, *k, "test failed"))
                return
            s["done"] = t
        self.log.append((t, *k, "tested, in use"))
        if s["line"]["every_days"]:
            s["again"] = 24.0 * (int(t // 24) + int(s["line"]["every_days"]))

    def listen(self, t, pressure):
        """pressure = {place: metres now}. Only an alarm in use says anything."""
        for (job, step, place), s in self.steps.items():
            if s["line"]["kind"] != TEST or s["done"] is None or not self.goods[s["line"]["goods"]]["measures"]:
                continue
            low = pressure[place] < float(s["line"]["low_limit_m"])
            if low and place not in self.sounding:
                self.sounding[place] = dict(place=place, goods=s["line"]["goods"], start=t, end=None)
                self.alarms.append(self.sounding[place])
            elif not low and place in self.sounding:
                self.sounding.pop(place)["end"] = t

    def moved_on(self, lines, key, place, hour):
        """Has a step that waited for this one begun, here or, if it is not by the same places, anywhere?"""
        for k, o in lines.items():
            if k[0] == key[0] and key[1] in split(o["after"]):
                there = split(o["places"]) or [""]
                if any((*k, q) in self.steps and self.steps[*k, q]["began"] < hour for q in ([place] if place in there else there)):
                    return True
        return False

    def rows(self, hour):
        """What the company knows at an hour: [(job, [(step, what, places, since, promised)])]."""
        out = []
        lines = at(self.entries, hour - 1)
        for job in dict.fromkeys(j for j, _ in lines):
            now = {}
            for (j, step), r in lines.items():
                for place in split(r["places"]) or [""] if j == job else ():
                    seen = [(t, what) for t, *k, what in self.log if k == [j, step, place] and t < hour]
                    s = self.steps.get((j, step, place))
                    if s is None or s["began"] >= hour:
                        continue
                    since, what = seen[-1] if seen else (s["began"], "waits for people")
                    if what in ("delivered", "written", "checked", "installed") and self.moved_on(lines, (j, step), place, hour):
                        continue
                    now.setdefault((step, what, since, s["promised"] if what == "ordered" else None), []).append(place)
            out.append((job, [(step, what, [p for p in places if p], since, promised) for (step, what, since, promised), places in now.items()]))
        return out
