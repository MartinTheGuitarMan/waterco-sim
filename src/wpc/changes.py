"""What changes in the sim, from which sim week, by which decision. One list: decisions/dated-changes.csv.

Acceptance: decisions/2026-12-22-dated-changes-acceptance.md. The nightly run replays every week from the start, so a new
rule needs a start week or it rewrites weeks already reported. A new rule = one line in the list and one `applies` call.
"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
FILE = "decisions/dated-changes.csv"
HEADER = ["name", "week", "decision"]


class ChangeError(ValueError):
    pass


class Changes:
    def __init__(self, weeks):
        self.weeks = dict(weeks)  # name -> first sim week, counted from 1

    def start_h(self, name):
        if name not in self.weeks:
            raise ChangeError(f"no dated change is called {name!r}")
        return 168.0 * (self.weeks[name] - 1)

    def applies(self, name, hour):
        return hour >= self.start_h(name)


def load(root=ROOT):
    """The list, checked. Every problem is reported at once."""
    path = Path(root) / FILE
    if not path.is_file():
        raise ChangeError(f"{FILE} is missing")
    with open(path, newline="") as f:
        rows = list(csv.reader(f))
    if not rows or rows[0] != HEADER:
        raise ChangeError(f"{FILE}: the first line must be {','.join(HEADER)}")
    weeks, bad = {}, []
    for n, r in enumerate(rows[1:], 2):
        if not r:
            continue
        r = [x.strip() for x in r]
        if len(r) != 3 or not all(r):
            bad.append(f"line {n}: needs {', '.join(HEADER)}")
            continue
        name, week, decision = r
        if not re.fullmatch(r"[1-9][0-9]*", week):
            bad.append(f"line {n}: week {week!r} is not a whole number from 1 up")
        if name in weeks:
            bad.append(f"line {n}: {name!r} is on the list twice")
        if not re.fullmatch(r"decisions/[\w.-]+\.md", decision) or not (Path(root) / decision).is_file():
            bad.append(f"line {n}: no decision file {decision!r}")
        weeks.setdefault(name, week)
    if bad:
        raise ChangeError(f"{FILE}: " + "; ".join(bad))
    return Changes({k: int(v) for k, v in weeks.items()})


def rewrites(before, now, weeks_done):
    """Where the list now differs from the one the finished weeks ran with, in a way that reaches into them.
    before = {name: week} from the night's state, or None when no night has recorded one yet."""
    if before is None:
        return []
    bad = []
    for name in sorted(set(before) | set(now)):
        old, new = before.get(name), now.get(name)
        first = min(w for w in (old, new) if w is not None)
        if old != new and first <= weeks_done:
            what = "added" if old is None else "removed" if new is None else f"moved from week {old} to {new}"
            bad.append(f"{name} was {what}, but week {first} has already run")
    return bad
