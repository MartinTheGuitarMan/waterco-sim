"""Checks the company orders: who is sent to look at or test what, how often, from which week.

Acceptance: decisions/a-check-the-company-orders-acceptance.md. This file reads what the company wrote and says when a check is due.
The core carries them out as jobs. What is true about the plant comes from the hidden side, and only when somebody has been there.
"""
import re
from pathlib import Path

from . import package, water

# its table: the company makes it when it decides something; without it nobody is sent
HEADER = ["check", "kind", "question", "assets", "who", "trade", "every_days", "from_week", "decision"]
START, LOAD, LOOK, FACT, STOP = "start", "load test", "look", "fact", "stop"
KINDS = (START, LOAD, LOOK, FACT, STOP)
JOB = "ordered check"   # what such a job is called in the core and the log
FACTS, FACT_FIELDS = "facts.csv", ["asset_id", "question", "answer", "note"]
# facts that hold from a week on (decisions/is-the-dosing-pump-there-acceptance.md): added later, so that no finished week moves
DATED, DATED_FIELDS = "facts-dated.csv", [*FACT_FIELDS, "from_week"]
IT, THERE = "is it there", ("yes", "no")


def split(text):
    return [x.strip() for x in text.split(";") if x.strip()]


def problems(entries, root):
    """What is wrong with the lines themselves. What the sim cannot carry out is `refused`."""
    bad = []
    for name, weeks in entries.items():
        for w, r in weeks.items():
            say = lambda text: bad.append(f"{name!r} from week {w}: {text}")
            if r["kind"] not in KINDS:
                say(f"kind must be one of {', '.join(KINDS)}, got {r['kind']!r}")
            if not re.fullmatch(r"decisions/[\w.-]+\.md", r["decision"]) or not (Path(root) / r["decision"]).is_file():
                say(f"no decision file {r['decision']!r}")
            if r["kind"] == STOP:
                if given := [c for c in ("question", "assets", "who", "trade", "every_days") if r[c]]:
                    say(f"a stop has no other cells, got {', '.join(given)}")
                if not any(k < w for k in weeks):
                    say("there is nothing to stop")
                continue
            if not split(r["assets"]) or len(set(split(r["assets"]))) != len(split(r["assets"])):
                say("needs one or more assets, each once")
            if len(split(r["who"])) > 2 or len(set(split(r["who"]))) != len(split(r["who"])):
                say("who is one or two names, or empty")
            if r["trade"] not in ("mechanical", "electrical"):
                say(f"trade must be mechanical or electrical, got {r['trade']!r}")
            if not re.fullmatch(r"\d*", r["every_days"]):
                say(f"every_days must be a whole number or empty, got {r['every_days']!r}")
            if (r["kind"] == FACT) != bool(r["question"]):
                say("a fact needs a question, and nothing else has one")
    return bad


def at(entries, hour):
    """[(name, first hour, line)] of the checks that hold now."""
    now, out = int(hour // 168) + 1, []
    for name, weeks in entries.items():
        past = [w for w in weeks if w <= now]
        if past and weeks[max(past)]["kind"] != STOP:
            out.append((name, 168.0 * (max(past) - 1), weeks[max(past)]))
    return out


def due(entries, day):
    """[(name, line, asset)] that fall due on a day (0 is the first)."""
    out = []
    for name, first, r in at(entries, 24.0 * day):
        n, every = day - int(first // 24), int(r["every_days"] or 0)
        if n == 0 or (every and n % every == 0):
            out += [(name, r, a) for a in split(r["assets"])]
    return out


def begun(entries, hour):
    """Has the company ordered anything by now?"""
    return any(168.0 * (w - 1) <= hour for ws in entries.values() for w in ws)


class Facts(dict):
    """{(asset id, question): answer}. since = {the same key: the first sim week it holds}, 1 for what always did."""

    def __init__(self, *a, since=None):
        super().__init__(*a)
        self.since = {**dict.fromkeys(self, 1), **(since or {})}


def dated(where=None):
    """The facts that hold from a week on, as written: {(asset id, question): row}. Without the file there are none."""
    out, bad, pkg = {}, [], package.at(where)
    path = pkg.plant / DATED
    if not path.is_file():
        return out
    for r in water._rows(path, DATED_FIELDS, DATED):
        k, say = (r["asset_id"], r["question"]), lambda text: bad.append(f"{r['asset_id']}: {text}")
        if k in out or not all(k) or not r["answer"]:
            say("needs a question and an answer, each question once")
        if not re.fullmatch(r"[1-9][0-9]*", r["from_week"]):
            say(f"from_week {r['from_week']!r} is not a whole number from 1 up")
        if r["question"] == IT and r["answer"] not in THERE:
            say(f"{IT!r} is answered {' or '.join(THERE)}")
        out[k] = r
    if out:
        from . import plant   # not at the top: the plant reads these facts
        known = plant.load(pkg).things
        bad += [f"{a}: no such machine in the plant" for a, _ in out if a not in known]
    if bad:
        raise water.NetworkError(f"{pkg.label(path)}: " + "; ".join(bad))
    return out


def facts(where=None):
    """What is true about the plant and nobody has written down, from the first day or from a week on."""
    out, pkg = {}, package.at(where)
    for r in water._rows(pkg.plant / FACTS, FACT_FIELDS, FACTS):
        k = r["asset_id"], r["question"]
        if k in out or not all(k) or not r["answer"]:
            raise water.NetworkError(f"{pkg.label(pkg.plant / FACTS)}: {k[0]}: needs a question and an answer, each question once")
        out[k] = r["answer"]
    later = dated(pkg)
    if both := [a for a, q in later if (a, q) in out]:
        raise water.NetworkError(f"{pkg.label(pkg.plant / DATED)}: {', '.join(both)}: the question is in {FACTS} already")
    out.update({k: r["answer"] for k, r in later.items()})
    return Facts(out, since={k: int(r["from_week"]) for k, r in later.items()})


def gone(known):
    """{asset id: the sim hour from which it is not there}, by what is known about the plant."""
    since = getattr(known, "since", {})
    return {a: 168.0 * (since.get((a, q), 1) - 1) for (a, q), answer in known.items() if q == IT and answer == "no"}


def asks_facts(entries, hour):
    """Has any check that asks for a fact begun by now?"""
    return any(r["kind"] == FACT and 168.0 * (w - 1) <= hour for ws in entries.values() for w, r in ws.items())


def refused(entries, pumps, starters, known, file="checks"):
    """Checks the sim cannot carry out, by name: it never answers "all fine" for a machine it does not know.
    pumps = asset ids that wear, starters = those that can carry load, known = the facts, each from its week."""
    bad, since = [], getattr(known, "since", {})
    for name, weeks in entries.items():
        for w, r in weeks.items():
            can = {START: {*pumps, *starters}, LOAD: set(starters), LOOK: set(pumps), FACT: {a for a, q in known if q == r["question"] and since.get((a, q), 1) <= w}}.get(r["kind"], set())
            for a in split(r["assets"]):
                if a not in can:
                    what = f"the question {r['question']!r}" if r["kind"] == FACT else f"a {r['kind']}"
                    bad.append(f"{file}: {name!r} from week {w}: the sim cannot answer {what} for {a}")
    return bad
