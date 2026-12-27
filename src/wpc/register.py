"""The company's own asset register: the starting list plus the entries the company has decided, week by week.

Acceptance: decisions/company-register-acceptance.md. It may differ from the real plant, and nothing here compares the two:
an entry is refused only when it cannot be carried out. The starting list is org/assets.csv and the plant itself is on the hidden side; neither ever reads this.
"""
import re
from pathlib import Path

FILE = "org/register.csv"   # the company makes it when it decides something; without it the register is the starting list
CELLS = ["parent_id", "asset_type", "name", "duty", "criticality", "rotating", "installed"]
HEADER = ["asset_id", "entry", *CELLS, "from_week", "decision"]
NONE = "none"   # empties a class or a year; an empty cell in a change means "as before"
WANTS = {"duty": (r"duty|standby|n/a", "duty, standby or n/a"), "criticality": (r"[ABC]|none", "A, B or C, or none"),
         "rotating": (r"yes|no", "yes or no"), "installed": (r"(19|20)\d\d|none", "a year or none")}


def _cells(r):
    """Problems inside one line, whatever is on the list."""
    what, given = r["entry"], [c for c in CELLS if r[c]]
    if what not in ("add", "change", "remove"):
        return [f"entry must be add, change or remove, got {what!r}"]
    bad = [f"{c} must be {say}, got {r[c]!r}" for c, (rx, say) in WANTS.items() if r[c] and not re.fullmatch(rx, r[c])]
    if not re.fullmatch(r"[A-Z0-9]+(-[A-Z0-9]+)*", r["asset_id"]):
        bad.append("an asset id is capital letters and digits in groups with - between")
    if what == "remove" and given:
        bad.append(f"a remove has no other cells, got {', '.join(given)}")
    if what == "change" and not given:
        bad.append("a change that changes nothing")
    if what == "add":
        need = ["parent_id", "asset_type", "name"] + (["rotating"] if r["asset_type"] != "unit" else [])
        bad += [f"an add needs {c}" for c in need if not r[c]]
    return bad


def _week(rows, entries):
    """Carry out one week's entries on rows {asset id: row}. Returns what could not be done."""
    bad = []
    for i, r in entries.items():
        if r["entry"] == "remove":
            if i not in rows or rows[i]["level"] not in ("asset", "unit"):
                bad.append(f"{i}: cannot be removed, it is not a listed asset or unit")
            else:
                del rows[i]
    for i, r in entries.items():
        given = {c: "" if r[c] == NONE else r[c] for c in CELLS if r[c]}
        if r["entry"] == "add":
            if i in rows:
                bad.append(f"{i}: cannot be added, it is listed already")
                continue
            rows[i] = {"asset_id": i, "parent_id": "", "level": "unit" if r["asset_type"] == "unit" else "asset", "site": "", "area": "", "unit": "",
                       "asset_type": "", "name": "", "duty": "n/a", "criticality": "", "rotating": "no", "installed": "", **given}
        elif r["entry"] == "change":
            if i not in rows or rows[i]["level"] not in ("asset", "unit"):
                bad.append(f"{i}: cannot be changed, it is not a listed asset or unit")
                continue
            if (rows[i]["level"] == "unit") != (given.get("asset_type", rows[i]["asset_type"]) == "unit"):
                bad.append(f"{i}: a unit cannot become an asset, or an asset a unit")
                continue
            rows[i] = {**rows[i], **given}
        else:
            continue
        if rows[i]["level"] == "unit" and set(given) - {"parent_id", "asset_type", "name"}:
            bad.append(f"{i}: a unit has only a parent and a name")
    for i, r in rows.items():
        up = rows.get(r["parent_id"])
        if r["level"] in ("asset", "unit") and (up is None or up["level"] != {"asset": "unit", "unit": "area"}[r["level"]]):
            bad.append(f"{i}: its parent {r['parent_id']!r} is not a listed {'unit' if r['level'] == 'asset' else 'area'}")
    if not bad:   # where a thing stands follows from its parent; units first
        for r in sorted(rows.values(), key=lambda r: r["level"] == "asset"):
            if r["level"] in ("asset", "unit"):
                up = rows[r["parent_id"]]
                r.update(site=up["site"], area=up["area"], unit=up["unit"] if r["level"] == "asset" else r["unit"] or r["name"].lower())
    return bad


def at(start, entries, week):
    """{asset id: row} in a sim week (counted from 1). start = the starting list, entries = {asset id: {from week: line}}."""
    rows = {r["asset_id"]: dict(r) for r in start}
    for w in weeks(entries):
        if w <= week:
            _week(rows, {i: ws[w] for i, ws in entries.items() if w in ws})
    return rows


def weeks(entries):
    return sorted({w for ws in entries.values() for w in ws})


def problems(start, entries, root):
    """Everything that is wrong with the entries, week by week."""
    bad = []
    for i, ws in entries.items():
        for w, r in ws.items():
            bad += [f"{i} from week {w}: {b}" for b in _cells(r)]
            if not re.fullmatch(r"decisions/[\w.-]+\.md", r["decision"]) or not (Path(root) / r["decision"]).is_file():
                bad.append(f"{i} from week {w}: no decision file {r['decision']!r}")
    if bad:
        return bad
    rows = {r["asset_id"]: dict(r) for r in start}
    for w in weeks(entries):
        if late := _week(rows, {i: ws[w] for i, ws in entries.items() if w in ws}):
            return [f"week {w}: {b}" for b in late]   # later weeks build on this one
    return []


def nearest(machine, listed, rng):
    """What somebody picks from the list for a machine that is not on it: same place and type, same place, same type, anything."""
    things = [r for r in listed.values() if r["level"] == "asset"]
    here = lambda r: r["parent_id"] == machine["parent_id"]
    same = lambda r: r["asset_type"] == machine["asset_type"]
    for fits in (lambda r: here(r) and same(r), here, same, lambda r: True):
        if found := [r["asset_id"] for r in things if fits(r)]:
            return rng.choice(found)
    return ""   # an empty list has nothing to pick
