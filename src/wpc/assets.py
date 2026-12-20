"""WaterCo asset register: site > area > unit > asset. Invented data, deterministic.

Run `python -m wpc.assets` to (re)write org/assets.csv and org/asset-dropdown.txt.
"""
# criticality comes from the engineers' ruling (decisions/2026-12-20-criticality.md); types it does not cover stay blank.
import csv
import random
import sys
from pathlib import Path

SEED = 20261220
FIELDS = ["asset_id", "parent_id", "level", "site", "area", "unit", "asset_type",
          "name", "duty", "criticality", "rotating", "installed"]
STATION_PUMPS = [3, 2, 2, 3, 2, 2, 3]  # seven unmanned booster stations
CRITICALITY_FILE = Path(__file__).resolve().parent.parent.parent / "org" / "criticality.csv"



def build(table=None):
    rng = random.Random(SEED)
    rows = []

    def add(asset_id, parent, level, area, unit, atype, name, duty="n/a", crit="", rot=False):
        rows.append({"asset_id": asset_id, "parent_id": parent, "level": level, "site": "WC1",
                     "area": area, "unit": unit, "asset_type": atype, "name": name, "duty": duty,
                     "criticality": crit, "rotating": "yes" if rot else "no",
                     "installed": "" if level != "asset" else str(rng.randint(1994, 2022))})

    add("WC1", "", "site", "", "", "site", "WaterCo, main site")
    add("WC1-PL", "WC1", "area", "plant", "", "area", "Treatment plant")
    add("WC1-NW", "WC1", "area", "network", "", "area", "Distribution network")

    add("WC1-PL-IN", "WC1-PL", "unit", "plant", "intake", "unit", "Raw water intake")
    for i, duty in enumerate(["duty", "duty", "standby"], 1):
        add(f"WC1-PL-IN-RWP{i:02d}", "WC1-PL-IN", "asset", "plant", "intake", "raw water pump",
            f"Raw water pump {i}", duty, "", True)

    for ln in (1, 2):
        u = f"WC1-PL-L{ln}"
        add(u, "WC1-PL", "unit", "plant", f"line {ln}", "unit", f"Treatment line {ln}")
        add(f"{u}-BWP01", u, "asset", "plant", f"line {ln}", "backwash pump", f"Line {ln} backwash pump", "duty", "", True)
        add(f"{u}-BLW01", u, "asset", "plant", f"line {ln}", "blower", f"Line {ln} backwash blower", "duty", "", True)
        for k, what in enumerate(["coagulant", "hypochlorite", "pH correction"], 1):
            add(f"{u}-DOS{k:02d}", u, "asset", "plant", f"line {ln}", "dosing pump",
                f"Line {ln} {what} dosing pump", "duty", "", True)

    add("WC1-PL-HL", "WC1-PL", "unit", "plant", "high-lift", "unit", "High-lift pump hall")
    for i, duty in enumerate(["duty", "duty", "duty", "standby"], 1):
        add(f"WC1-PL-HL-HLP{i:02d}", "WC1-PL-HL", "asset", "plant", "high-lift", "high-lift pump",
            f"High-lift pump {i}", duty, "", True)

    for s, n in enumerate(STATION_PUMPS, 1):
        u = f"WC1-NW-BS{s}"
        add(u, "WC1-NW", "unit", "network", f"booster station {s}", "unit", f"Booster station {s}")
        for i in range(1, n + 1):
            duty = "standby" if i == n else "duty"
            add(f"{u}-BP{i:02d}", u, "asset", "network", f"booster station {s}", "booster pump",
                f"Station {s} booster pump {i}", duty, "", True)
        add(f"{u}-RTU01", u, "asset", "network", f"booster station {s}", "telemetry unit",
            f"Station {s} telemetry unit (4G/radio)", "n/a", "", False)

    for r, kind in enumerate(["reservoir", "reservoir", "water tower"], 1):
        u = f"WC1-NW-R{r}"
        add(u, "WC1-NW", "unit", "network", f"{kind} {r}", "unit", f"{kind.capitalize()} {r}")
        add(f"{u}-LT01", u, "asset", "network", f"{kind} {r}", "level transmitter", f"{kind.capitalize()} {r} level transmitter", "n/a", "", False)
    classify(rows, table if table is not None else CRITICALITY_FILE)
    return rows


def load_criticality(path):
    """Rows of the criticality table; mistakes raise an error that names the row."""
    import csv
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


def _unit_code(asset_id):
    parts = asset_id.split("-")
    return parts[2] if len(parts) > 2 else ""


def classify(rows, table):
    """Fill the criticality column from the table: asset id beats type@unit beats type."""
    rules = load_criticality(table) if not isinstance(table, list) else table
    assets_ = [r for r in rows if r["level"] == "asset"]
    for scope, cls, _ in rules:
        hit = [r for r in assets_ if scope == r["asset_id"] or scope == r["asset_type"]
               or scope == f"{r['asset_type']}@{_unit_code(r['asset_id'])}"]
        if not hit:
            raise ValueError(f"criticality scope {scope!r} matches no asset")
    for r in assets_:
        best, rank = "", -1
        for scope, cls, _ in rules:
            k = 2 if scope == r["asset_id"] else 1 if scope == f"{r['asset_type']}@{_unit_code(r['asset_id'])}" else 0 if scope == r["asset_type"] else -1
            if k > rank:
                best, rank = cls, k
        r["criticality"] = best
    for r in rows:
        if r["level"] != "asset":
            r["criticality"] = ""


def unclassified(rows):
    """Asset ids that still have no criticality class."""
    return [r["asset_id"] for r in rows if r["level"] == "asset" and not r["criticality"]]


def validate(rows):
    """Return a list of problems; empty means the register is sound."""
    bad = []
    ids = [r["asset_id"] for r in rows]
    for i in sorted({x for x in ids if ids.count(x) > 1}):
        bad.append(f"duplicate id {i}")
    known = set(ids)
    for r in rows:
        if r["parent_id"] and r["parent_id"] not in known:
            bad.append(f"{r['asset_id']}: missing parent {r['parent_id']}")
    plant = [r for r in rows if r["area"] == "plant" and r["level"] == "asset"]
    rot = [r for r in plant if r["rotating"] == "yes"]
    if len([r for r in rows if r["level"] == "site"]) != 1:
        bad.append("need exactly one site")
    if len([r for r in rows if r["unit"].startswith("line ")]) and \
            len({r["unit"] for r in plant if r["unit"].startswith("line ")}) != 2:
        bad.append("plant needs 2 treatment lines")
    rwp = [r for r in plant if r["asset_type"] == "raw water pump"]
    if len(rwp) != 3 or [r["duty"] for r in rwp].count("standby") != 1:
        bad.append("raw water pumps must be 3 with N+1")
    if len([r for r in plant if r["asset_type"] == "high-lift pump"]) != 4:
        bad.append("need 4 high-lift pumps")
    for ln in ("line 1", "line 2"):
        types = {r["asset_type"] for r in plant if r["unit"] == ln}
        for t in ("backwash pump", "blower", "dosing pump"):
            if t not in types:
                bad.append(f"{ln} lacks {t}")
    if not 15 <= len(rot) <= 20:
        bad.append(f"{len(rot)} critical rotating plant assets, need 15 to 20")
    stations = [r for r in rows if r["level"] == "unit" and r["unit"].startswith("booster station")]
    if not 6 <= len(stations) <= 8:
        bad.append(f"{len(stations)} booster stations, need 6 to 8")
    for st in stations:
        pumps = [r for r in rows if r["parent_id"] == st["asset_id"] and r["asset_type"] == "booster pump"]
        duties = [p["duty"] for p in pumps]
        if not 2 <= len(pumps) <= 3 or "standby" not in duties or "duty" not in duties:
            bad.append(f"{st['asset_id']}: needs 2 or 3 pumps with duty and standby")
    storage = [r for r in rows if r["level"] == "unit" and r["unit"].split(" ")[0] in ("reservoir", "water")]
    if not 2 <= len(storage) <= 3:
        bad.append(f"{len(storage)} reservoirs or towers, need 2 or 3")
    return bad


def dropdown(rows):
    """Asset ids a technician can pick in the log: assets only, not sites or units."""
    return [r["asset_id"] for r in rows if r["level"] == "asset"]


def write(outdir):
    rows = build()
    problems = validate(rows)
    if problems:
        raise SystemExit("register invalid: " + "; ".join(problems))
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
    n, d = write(sys.argv[1] if len(sys.argv) > 1 else "org")
    print(f"{n} rows, {d} pickable assets")
