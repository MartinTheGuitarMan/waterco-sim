"""Asset lists: site > area > unit > asset. Reads and checks them; which assets there are is the company's or the plant's file.

`org/assets.csv` is the list a company starts from. `python -m wpc.assets` writes the classes the engineers have given into it, and org/asset-dropdown.txt.
"""
import csv
import re
import sys
from pathlib import Path

from . import package

FILE, CRITICALITY = f"{package.ORG}/assets.csv", f"{package.ORG}/criticality.csv"
FIELDS = ["asset_id", "parent_id", "level", "site", "area", "unit", "asset_type",
          "name", "duty", "criticality", "rotating", "installed"]
UP = {"site": None, "area": "site", "unit": "area", "asset": "unit"}   # what each level stands in
AREAS = ("plant", "network")   # the two halves of a waterworks


class ListError(ValueError):
    pass


def read(root, name, fields):
    """The rows of one list, in file order. Everything that is wrong with them is said at once."""
    path = Path(root) / name
    if not path.is_file():
        raise ListError(f"{name} is missing")
    with open(path, newline="") as f:
        got = csv.DictReader(f)
        if got.fieldnames != fields:
            raise ListError(f"{name}: the first line must be {','.join(fields)}")
        rows = [{k: v or "" for k, v in r.items() if k is not None} for r in got]
    if bad := problems(rows):
        raise ListError(f"{name}: " + "; ".join(bad))
    return rows


def problems(rows):
    """What makes a list impossible to use, whatever the company. Empty means sound."""
    bad, seen = [], {}
    for n, r in enumerate(rows, 2):
        i = r["asset_id"]
        say = lambda text: bad.append(f"row {n} ({i or 'no id'}): {text}")
        if not re.fullmatch(r"[^\s,;=|]+", i):
            say("an id is one word without , ; = or |")
        if i in seen:
            say("duplicate id")
        seen.setdefault(i, r)
        if r["level"] not in UP:
            say(f"level must be one of {', '.join(UP)}, got {r['level']!r}")
        if r["duty"] not in ("duty", "standby", "n/a"):
            say(f"duty must be duty, standby or n/a, got {r['duty']!r}")
        if r["rotating"] not in ("yes", "no"):
            say(f"rotating must be yes or no, got {r['rotating']!r}")
        if r["installed"] and not re.fullmatch(r"(19|20)\d\d", r["installed"]):
            say(f"installed must be a year or empty, got {r['installed']!r}")
        if r["level"] != "site" and r["area"] not in AREAS:
            say(f"area must be {' or '.join(AREAS)}, got {r['area']!r}")
    for n, r in enumerate(rows, 2):
        up, want = seen.get(r["parent_id"]), UP.get(r["level"])
        if want and up is None:
            bad.append(f"row {n} ({r['asset_id']}): missing parent {r['parent_id']!r}")
        elif want and up["level"] != want:
            bad.append(f"row {n} ({r['asset_id']}): its parent {r['parent_id']} is not a {want}")
    if len([r for r in rows if r["level"] == "site"]) != 1:
        bad.append("needs exactly one site")
    return bad


def build(table=None, root=package.ROOT):
    """The list the company starts from, each asset with the class the company has given it."""
    rows = read(root, FILE, FIELDS)
    classify(rows, table if table is not None else Path(root) / CRITICALITY)
    return rows


def load_criticality(path):
    """Rows of the criticality table; mistakes raise an error that names the row."""
    out, seen = [], set()
    with open(path, newline="") as f:
        for n, r in enumerate(csv.DictReader(f), 2):
            scope, cls, src = (r.get("scope") or "").strip(), (r.get("class") or "").strip(), (r.get("source") or "").strip()
            if cls not in ("A", "B", "C"):
                raise ValueError(f"{Path(path).name} row {n} ({scope!r}): class must be A, B or C, got {cls!r}")
            if not src:
                raise ValueError(f"{Path(path).name} row {n} ({scope!r}): source is empty")
            if scope in seen:
                raise ValueError(f"{Path(path).name} row {n} ({scope!r}): duplicate scope")
            seen.add(scope)
            out.append((scope, cls, src))
    return out


def _unit_code(unit):
    """The unit's own part of its id: what is left when its parent's id is taken away."""
    i, up = unit["asset_id"], unit["parent_id"]
    return i[len(up):].lstrip("-") if i.startswith(up) else i


def classify(rows, table):
    """Fill the criticality column from the table: asset id beats type@unit beats type."""
    rules = load_criticality(table) if not isinstance(table, list) else table
    code = {r["asset_id"]: _unit_code(r) for r in rows if r["level"] == "unit"}
    assets_ = [r for r in rows if r["level"] == "asset"]
    for scope, cls, _ in rules:
        hit = [r for r in assets_ if scope == r["asset_id"] or scope == r["asset_type"]
               or scope == f"{r['asset_type']}@{code[r['parent_id']]}"]
        if not hit:
            raise ValueError(f"criticality scope {scope!r} matches no asset")
    for r in assets_:
        best, rank = "", -1
        for scope, cls, _ in rules:
            k = 2 if scope == r["asset_id"] else 1 if scope == f"{r['asset_type']}@{code[r['parent_id']]}" else 0 if scope == r["asset_type"] else -1
            if k > rank:
                best, rank = cls, k
        r["criticality"] = best
    for r in rows:
        if r["level"] != "asset":
            r["criticality"] = ""


def unclassified(rows):
    """Asset ids that still have no criticality class."""
    return [r["asset_id"] for r in rows if r["level"] == "asset" and not r["criticality"]]


def dropdown(rows):
    """Asset ids a technician can pick in the log: assets only, not sites or units."""
    return [r["asset_id"] for r in rows if r["level"] == "asset"]


def write(outdir):
    rows = build()
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "assets.csv", "w", newline="") as f:
        w = csv.DictWriter(f, FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    (out / "asset-dropdown.txt").write_text(
        "".join(f"{i}\n" for i in dropdown(rows)))
    return len(rows), len(dropdown(rows))


if __name__ == "__main__":
    n, d = write(sys.argv[1] if len(sys.argv) > 1 else package.ROOT / package.ORG)
    print(f"{n} rows, {d} pickable assets")
