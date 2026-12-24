"""WaterCo asset register: site > area > unit > asset. Invented data, deterministic.

Run `python -m wpc.assets` to (re)write org/assets.csv and org/asset-dropdown.txt.
"""
# criticality comes from the engineers' ruling (decisions/2026-12-20-criticality.md); types it does not cover stay blank.
import csv
import random
import sys
from pathlib import Path

from . import package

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


# ---- The true plant (asset walkdown, decisions/2026-12-21-walkdown.md) -------------------------------------------
# build() above is the starting list the plant works from and never changes. true_plant() is what a walkdown finds:
# the starting list, minus what was scrapped but still listed, plus what the list never held. The gaps are a committed
# table, not random noise. New assets are register-only (no behaviour in the sim) and start unclassified.
FIELDS_TRUE = FIELDS + ["count", "status", "note"]
SCRAPPED = {"WC1-PL-L2-DOS03": "pH correction dosing pump, scrapped years ago, still on the list"}
UNKNOWN_YEAR = {"WC1-PL-EL-TRF02", "WC1-PL-EL-SWG01", "WC1-PL-IN-UPS01", "WC1-PL-HL-SBC01", "WC1-NW-BS3-HTR01",
                "WC1-PL-CW-CWT01", "WC1-PL-L1-FIL02", "WC1-PL-L2-FIL01"}  # no readable nameplate


def _notes():
    with open(package.ROOT / package.PLANT / "asset-notes.csv", newline="") as f:
        return {r["asset_id"]: r["note"] for r in csv.DictReader(f)}


def _extras():
    """(asset_id, parent, area, unit, type, name, duty, rotating, count, status, note); units have type 'unit'."""
    x = []
    u = lambda i, p, a, un, n: x.append((i, p, a, un, "unit", n, "n/a", False, "", "", ""))
    a = lambda i, p, a_, un, t, n, d="n/a", rot=False, cnt="", st="", note="": x.append((i, p, a_, un, t, n, d, rot, cnt, st, note))
    # intake
    a("WC1-PL-IN-FLM01", "WC1-PL-IN", "plant", "intake", "flow meter", "Raw water flow meter")
    a("WC1-PL-IN-UPS01", "WC1-PL-IN", "plant", "intake", "ups cabinet", "Intake UPS cabinet", st="found",
      note="nobody remembers buying it; no purchase record")
    a("WC1-PL-IN-SMP01", "WC1-PL-IN", "plant", "intake", "sampling pump", "Raw water sampling pump", "duty", True)
    # treatment lines
    for ln in (1, 2):
        un = f"WC1-PL-L{ln}"; lab = f"line {ln}"
        for k in (1, 2):
            a(f"{un}-MIX{k:02d}", un, "plant", lab, "flocculation mixer", f"Line {ln} flocculation mixer {k}", "duty", True)
            a(f"{un}-FIL{k:02d}", un, "plant", lab, "filter", f"Line {ln} filter {k}")
            a(f"{un}-FVL{k:02d}", un, "plant", lab, "filter valve", f"Line {ln} filter {k} valve")
            a(f"{un}-FAC{k:02d}", un, "plant", lab, "valve actuator", f"Line {ln} filter {k} valve actuator")
        a(f"{un}-SLP01", un, "plant", lab, "sludge pump", f"Line {ln} sludge pump", "duty", True)
        a(f"{un}-TUR01", un, "plant", lab, "turbidity analyser", f"Line {ln} turbidity analyser")
    # clear water and contact
    u("WC1-PL-CW", "WC1-PL", "plant", "clear water", "Clear water and contact tanks")
    a("WC1-PL-CW-CWT01", "WC1-PL-CW", "plant", "clear water", "clear water tank", "Clear water tank")
    a("WC1-PL-CW-CCT01", "WC1-PL-CW", "plant", "clear water", "chlorine contact tank", "Chlorine contact tank")
    a("WC1-PL-CW-CL01", "WC1-PL-CW", "plant", "clear water", "residual chlorine analyser", "Residual chlorine analyser")
    a("WC1-PL-CW-PH01", "WC1-PL-CW", "plant", "clear water", "ph analyser", "Outlet pH analyser")
    a("WC1-PL-CW-FLM01", "WC1-PL-CW", "plant", "clear water", "flow meter", "Outlet flow meter")
    # high-lift hall
    for i in range(1, 5):
        a(f"WC1-PL-HL-VSD{i:02d}", "WC1-PL-HL", "plant", "high-lift", "variable-speed drive", f"High-lift pump {i} drive")
    a("WC1-PL-HL-SBC01", "WC1-PL-HL", "plant", "high-lift", "single-board computer", "Unapproved single-board computer in the pump hall",
      st="unapproved", note=_notes().get("WC1-PL-HL-SBC01", ""))
    # electrical room
    u("WC1-PL-EL", "WC1-PL", "plant", "electrical room", "Electrical room")
    a("WC1-PL-EL-TRF01", "WC1-PL-EL", "plant", "electrical room", "transformer", "Transformer 1", "duty")
    a("WC1-PL-EL-TRF02", "WC1-PL-EL", "plant", "electrical room", "transformer", "Transformer 2", "standby")
    a("WC1-PL-EL-SWG01", "WC1-PL-EL", "plant", "electrical room", "switchgear", "Main switchgear")
    a("WC1-PL-EL-MCC01", "WC1-PL-EL", "plant", "electrical room", "motor control centre", "Motor control centre")
    a("WC1-PL-EL-GEN01", "WC1-PL-EL", "plant", "electrical room", "backup generator", "Backup generator", "n/a", True)
    a("WC1-PL-EL-FUE01", "WC1-PL-EL", "plant", "electrical room", "generator fuel system", "Generator fuel tank and system")
    a("WC1-PL-EL-CMP01", "WC1-PL-EL", "plant", "electrical room", "air compressor", "Actuator air compressor 1", "duty", True)
    a("WC1-PL-EL-CMP02", "WC1-PL-EL", "plant", "electrical room", "air compressor", "Actuator air compressor 2", "standby", True)
    # booster stations: pressure transmitter and heating at each, a spare in store
    for s in range(1, len(STATION_PUMPS) + 1):
        un = f"WC1-NW-BS{s}"; lab = f"booster station {s}"
        a(f"{un}-PT01", un, "network", lab, "pressure transmitter", f"Station {s} pressure transmitter")
        a(f"{un}-HTR01", un, "network", lab, "station heating", f"Station {s} heating")
    u("WC1-NW-STORE", "WC1-NW", "network", "store", "Spares store")
    a("WC1-NW-STORE-SP01", "WC1-NW-STORE", "network", "store", "spare pump", "Spare booster pump found in the store",
      st="spare in store", note="stored like an installed unit; not on the list")
    # network valves: groups per zone with a count, refined later
    for z, n in enumerate((38, 52, 44, 31), 1):
        u(f"WC1-NW-Z{z}", "WC1-NW", "network", f"zone {z}", f"Distribution zone {z}")
        a(f"WC1-NW-Z{z}-VLG01", f"WC1-NW-Z{z}", "network", f"zone {z}", "network valve group", f"Zone {z} network valves", cnt=str(n))
    return x


def true_plant():
    rows = [dict(r, count="", status="", note="") for r in build() if r["asset_id"] not in SCRAPPED]
    rng = random.Random(SEED + 1)  # own generator: the starting list's years never move
    for (i, parent, area, unit, atype, name, duty, rot, cnt, st, note) in _extras():
        level = "unit" if atype == "unit" else "asset"
        yr = "" if level != "asset" or i in UNKNOWN_YEAR else str(rng.randint(1994, 2022))
        rows.append({"asset_id": i, "parent_id": parent, "level": level, "site": "WC1", "area": area, "unit": unit,
                     "asset_type": atype, "name": name, "duty": duty, "criticality": "", "rotating": "yes" if rot else "no",
                     "installed": yr, "count": cnt, "status": st or ("found" if level == "asset" else ""), "note": note})
    classify(rows, CRITICALITY_FILE)
    return rows


def validate_true(rows):
    bad = []
    ids = [r["asset_id"] for r in rows]
    for i in sorted({x for x in ids if ids.count(x) > 1}):
        bad.append(f"duplicate id {i}")
    known = set(ids)
    for r in rows:
        if r["parent_id"] and r["parent_id"] not in known:
            bad.append(f"{r['asset_id']}: missing parent {r['parent_id']}")
        if r["asset_type"] == "network valve group" and not (r["count"].isdigit() and int(r["count"]) >= 2):
            bad.append(f"{r['asset_id']}: a valve group needs a count of at least 2")
        if r["asset_type"] != "network valve group" and r["count"]:
            bad.append(f"{r['asset_id']}: only valve groups carry a count")
    by_unit = {}
    for r in rows:
        if r["level"] == "asset" and r["duty"] in ("duty", "standby"):
            by_unit.setdefault((r["parent_id"], r["asset_type"]), []).append(r["duty"])
    for (u_, t), d in by_unit.items():
        if "standby" in d and "duty" not in d:
            bad.append(f"{u_} {t}: a standby without a duty")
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
