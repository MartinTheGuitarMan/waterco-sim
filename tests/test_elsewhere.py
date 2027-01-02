"""WaterCo lies in its package, not in the code (decisions/waterco-out-of-the-code-acceptance.md). Test numbers follow that list.
The second waterworks, Kalla, is invented: other ids without dashes, other numbers of pumps and stations, other demand and distances."""
import csv
import json
import re
import shutil
from pathlib import Path

import pytest

from wpc import assets, changes, company, highlift, kpi, nightrun, oncall, package, plant, reportspush, stops, water, world, worklog

from . import where

from .test_company import firm

ROOT = Path(__file__).resolve().parent.parent
PLANT = ROOT / where.PLANT
CAST = worklog.load_cast()

UNITS = [("KIN", "KPLANT", "plant", "intake"), ("KTREAT", "KPLANT", "plant", "treatment"), ("KHALL", "KPLANT", "plant", "pump hall"),
         *((f"KSTN{s}", "KNET", "network", f"station {s}") for s in "ABC"), ("KTOWER", "KNET", "network", "tower")]
PUMPS = {"KIN": [("KRAW", "raw water pump", 2)], "KTREAT": [("KDOSE", "dosing pump", 1), ("KPH", "dosing pump", 1), ("KWASH", "backwash pump", 1), ("KAIR", "blower", 1)],
         "KHALL": [("KHIGH", "high-lift pump", 3)], "KSTNA": [("KA", "booster pump", 2)], "KSTNB": [("KB", "booster pump", 3)], "KSTNC": [("KC", "booster pump", 2)]}
PIPES = [("main", "store", "fork", 500, 500), *((f"to {s}", "fork", f"in {s}", 900 + 400 * i, 300) for i, s in enumerate("ABC")), *((f"from {s}", f"out {s}", f"town {s}", 700, 300) for s in "ABC")]


def table(path, header, rows):
    with open(path, "w", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows([header, *rows])


def kalla(tmp):
    """Kalla's package. How people work and who they are is borrowed from WaterCo; the plant is its own."""
    root = firm(tmp)
    for f in ("org/register.csv", "org/checks.csv", "org/approved-jobs.csv"):
        (root / f).unlink(missing_ok=True)
    rows = [("KALLA", "", "site", "KALLA", "", "", "site", "Kalla waterworks", "n/a", "no", ""), ("KPLANT", "KALLA", "area", "KALLA", "plant", "", "area", "The works", "n/a", "no", ""),
            ("KNET", "KALLA", "area", "KALLA", "network", "", "area", "The network", "n/a", "no", "")]
    for u, up, area, name in UNITS:
        rows.append((u, up, "unit", "KALLA", area, name, "unit", name.capitalize(), "n/a", "no", ""))
        for stem, kind, n in PUMPS.get(u, ()):
            rows += [(f"{stem}{i}", u, "asset", "KALLA", area, name, kind, f"{name} {kind} {i}", "standby" if i == n > 1 else "duty", "yes", 1990 + 7 * i) for i in range(1, n + 1)]
    h = root / where.PLANT
    (h / stops.FILE).unlink()   # Kalla's power is perfect: the file may be missing
    table(h / plant.MACHINES, plant.MACHINE_FIELDS, rows)
    table(h / plant.FOUND, plant.FOUND_FIELDS, [(*r, "", "", "") for r in rows] + [("KVALVE1", "KTREAT", "asset", "KALLA", "plant", "treatment", "filter valve", "A valve nobody listed", "n/a", "no", "", "", "found", "")])
    table(h / plant.NOTES, ["asset_id", "note"], [])
    table(root / where.ASSETS, assets.FIELDS, [(*r[:9], "", *r[9:]) for r in rows])
    table(root / where.CRITICALITY, ["scope", "class", "source"], [("dosing pump", "A", "invented"), ("booster pump@KSTNB", "B", "invented")])
    works = {r["what"]: r["value"] for r in csv.DictReader(open(h / plant.WORKS, newline=""))}
    works |= {"mean demand (m3/h)": 300, "morning peak (hour)": 6, "season's top (day of the year)": 20, "water used in the plant (share of raw water)": 0.05}
    table(h / plant.WORKS, ["what", "value", "note"], [(k, v, "") for k, v in works.items()])
    types = [dict(r, nominal_m3h={"raw water pump": 500, "high-lift pump": 260}.get(r["asset_type"], "")) for r in csv.DictReader(open(h / plant.TYPES, newline=""))]
    table(h / plant.TYPES, plant.TYPE_FIELDS, [[r[c] for c in plant.TYPE_FIELDS] for r in types])
    table(h / plant.TRAVEL, ["place", "hours", "note"], [("KALLA", 0.2, ""), ("KSTNC", 1.5, "")])
    table(h / water.NODES, water.NODE_FIELDS, [("store", "store", 60, "", 6000, 5, ""), ("fork", "junction", 20, "", "", "", ""),
          *((f"{w} {s}", "junction", 20, "", "", "", "") for s in "ABC" for w in ("in", "out")), *((f"town {s}", "zone", 40, d, "", "", "") for s, d in zip("ABC", (0.5, 0.3, 0.2)))])
    table(h / water.LINKS, water.LINK_FIELDS, [*((n, "pipe", a, b, m, mm, 120, "", "", "", "") for n, a, b, m, mm in PIPES),
          *((f"lift {s}", "station", f"in {s}", f"out {s}", "", "", "", ";".join(f"K{s}{i}" for i in range(1, n + 1)), q, 40, "") for s, n, q in (("A", 2, 150), ("B", 3, 60), ("C", 2, 80)))])
    table(h / highlift.FILE, highlift.FIELDS, [("pipe", "", 33, 900, 400, 130, ""), *((f"KHIGH{i}", 34, "", "", "", "", "") for i in (1, 2, 3))])
    table(h / water.DOSING, water.DOSING_FIELDS, [[{"substance": "chlorine", "pump": "KDOSE1", "share_of_flow": 1, "set_mg_l": 0.5}.get(c, "") for c in water.DOSING_FIELDS]])
    table(h / "pipes.csv", ["pipe", "zone", "material", "installed", "note"], [(n, f"town {n[-1]}" if n != "main" else "main", next(iter(json.loads((ROOT / "ontology/sim.yaml").read_text())["pipe_materials"])), 1960, "") for n, *_ in PIPES])
    table(h / "standing.csv", ["asset_id", "machine", "standing_days", "without_load_days", "note"], [("KRAW2", "raw water pump", 90, "", "")])
    table(h / "facts.csv", ["asset_id", "question", "answer", "note"], [("KVALVE1", "which way it goes when it fails", "open", "")])
    (h / "facts-dated.csv").unlink(missing_ok=True)   # WaterCo's, about its own machine
    listed = (root / where.RULES).read_text().splitlines()
    (root / where.RULES).write_text("\n".join([listed[0], *(",".join([n, "1", d]) for n, _, d in (l.split(",") for l in listed[1:]))]) + "\n")
    return root


def life(root, seed=4, weeks=8, step=30, dated=None):
    co = company.load(root)
    dated = dated or changes.load(root)
    oc = oncall.OnCall(seed, dated=dated, co=co)
    res = world.run(seed=seed, hours=168 * weeks, step_min=step, record_every=4, cast=CAST, dated=dated, co=co, repair_delay=oc)
    res.oncall = oc
    return res


def ids():
    out = set()
    for f in (ROOT / where.ASSETS, PLANT / plant.MACHINES, PLANT / plant.FOUND):
        out |= {r["asset_id"] for r in csv.DictReader(open(f, newline=""))}
    return out


ALLOWED = {"graphview.py": "the page about one pump's demo life: a view of WaterCo", "dashboard.py": "WaterCo's map: a view of WaterCo"}


def with_ids(folder):
    site = plant.load().site
    return {f.name for f in Path(folder).rglob("*") if f.suffix in (".py", ".yaml") and (re.search(rf"\b{site}\b", f.read_text()) or any(i in f.read_text() for i in ids()))}


def test_3_not_in_the_code(tmp_path):
    assert with_ids(ROOT / "src/wpc") <= set(ALLOWED) and with_ids(ROOT / "ontology") == set()
    (tmp_path / "x.py").write_text(f"pump = '{plant.load().site}-NW-BS2'\n")
    assert with_ids(tmp_path) == {"x.py"}
    own = [f.name for f in (ROOT / "src/wpc").glob("*.py") if "parent.parent.parent" in f.read_text()]
    assert own == ["package.py"]


def test_4_another_waterworks(tmp_path):
    root = kalla(tmp_path / "k")
    res = life(root)
    pumps = {p for p, tag in res.series if tag == "running"}
    assert len(pumps) == 16 and {p for p, _ in res.series} - pumps == {"KALLA"}
    assert world.check_run(res) == [] and res.zones.books.error() <= 1e-9 and res.zones.chlorine.books.error() <= 1e-9
    assert res.core.finished and res.truth and 200 < res.arrays()["KALLA", "demand_m3h"].mean() < 400
    rows, sides = worklog.build_log(res, CAST, 4)
    assert rows and kpi.check_inputs(res, rows, sides) == [] and worklog.validate_timing(sides) == [] and {r["asset_id"] for r in rows} <= set(company.load(root).register(0))
    for n in range(8):
        assert nightrun.run_night(root, tmp_path / "o", f"n{n}", free=lambda: 0.9, cast=CAST)["ran"]
    text = "\n".join(p.read_text() for p in (tmp_path / "o").rglob("*") if p.is_file())
    assert "WC1" not in text and not any(i in text for i in ids()) and len(list((tmp_path / "o/reports/weekly").glob("*.md"))) == 8


def swap(root, file, old, new):
    p = root / file
    t = p.read_text()
    assert old in t, (file, old)
    p.write_text(t.replace(old, new, 1))


CHANGES = [(plant.MACHINES, "KHIGH3,KHALL,asset,KALLA,plant,pump hall,high-lift pump,pump hall high-lift pump 3,standby,yes,2011", "KHIGH3,KHALL,asset,KALLA,plant,pump hall,high-lift pump,pump hall high-lift pump 3,duty,yes,1950"),
           (plant.TYPES, "raw water pump,500", "raw water pump,120"), (plant.WORKS, "mean demand (m3/h),300", "mean demand (m3/h),350"), (plant.WORKS, "setpoint,6", "setpoint,30"),
           (plant.TRAVEL, "KALLA,0.2", "KALLA,5"), (water.NODES, "town A,zone,40,0.5", "town A,zone,90,0.5"), (highlift.FILE, "KHIGH1,34", "KHIGH1,27")]


def shape(res):
    return [res.arrays()[k].round(9).tolist() for k in sorted(res.arrays())], [(e["asset_id"], e["type"], e["repair_h"]) for e in res.truth]


@pytest.fixture(scope="module")
def base(tmp_path_factory):
    return shape(life(kalla(tmp_path_factory.mktemp("base")), weeks=12))   # long enough for every pump to have run


@pytest.mark.parametrize("file,old,new", CHANGES)
def test_5_the_files_decide(tmp_path, base, file, old, new):
    root = kalla(tmp_path)
    swap(root, f"{where.PLANT}/{file}", old, new)
    assert shape(life(root, weeks=12)) != base


def test_5_prices_deliveries_and_what_is_found(tmp_path):
    a, b = kalla(tmp_path / "a"), kalla(tmp_path / "b")
    swap(b, f"{where.PLANT}/{plant.PARTS}", "seal kit,2800,14,3,20", "seal kit,9900,14,60,90")
    swap(b, f"{where.PLANT}/{plant.FOUND}", "A valve nobody listed", "A forgotten valve")
    x, y = (life(r, weeks=26, step=60) for r in (a, b))
    cost = [kpi.compute(r, *worklog.build_log(r, CAST, 4))["spares_truth"] for r in (x, y)]
    wait = [min(o["arrives"] - o["ordered"] for o in r.core.orders + r.core.delivered if o["part"] == "seal kit") for r in (x, y)]
    assert cost[0] != cost[1] and wait[0] < 24 * 21 and wait[1] >= 24 * 60
    assert [company.load(r).plant.names["KVALVE1"] for r in (a, b)] == ["A valve nobody listed", "A forgotten valve"]
    swap(b, where.ASSETS, "station B booster pump 1", "The old one")
    assert company.load(b).register(0)["KB1"]["name"] == "The old one" and company.load(a).register(0)["KB1"]["name"] != "The old one"


@pytest.mark.parametrize("file,old,new,why", [
    (plant.MACHINES, "raw water pump,intake", "steam engine,intake", "KRAW1.*no machine 'steam engine'"), (plant.MACHINES, "KRAW2,", "KRAW1,", "KRAW1.*duplicate id"), (plant.MACHINES, "KRAW1,KIN", "KRAW1,NOWHERE", "KRAW1.*missing parent 'NOWHERE'"),
    (plant.MACHINES, "KRAW1,", "K RAW1,", "one word"), (plant.FOUND, "KVALVE1,KTREAT", "KVALVE1,KGONE", "KVALVE1.*missing parent"), (plant.TYPES, "blower,", "blown,", "no row for blower"), (plant.TYPES, ",0.8,", ",8,", "backwash pump: load"),
    (plant.WORKS, "mean demand (m3/h),300", "mean demand (m3/h),lots", "mean demand.*above 0"), (plant.WORKS, "season's top (day of the year),20,\n", "", "season's top.*missing"), (plant.TRAVEL, "KALLA,0.2,\n", "", "no row for the site KALLA"),
    (plant.TRAVEL, "KSTNC", "KSTNQ", "KSTNQ: no such"), (plant.PARTS, "motor,", "engine,", "engine: the Matrix knows no such part"), (plant.PARTS, "motor,38000", "motor,free", "motor: price_sek"), (plant.PARTS, "price_sek", "price", "first line must be")])
def test_6_refused_with_the_file_and_the_row(tmp_path, file, old, new, why):
    root = kalla(tmp_path)
    swap(root, f"{where.PLANT}/{file}", old, new)
    with pytest.raises(water.NetworkError, match=f"{re.escape(file)}.*{why}"):
        plant.load(root)


@pytest.mark.parametrize("file", plant.FILES)
def test_6_a_missing_file_stops(tmp_path, file):
    root = kalla(tmp_path)
    (root / where.PLANT / file).unlink()
    with pytest.raises(water.NetworkError, match=re.escape(f"{file} is missing")):
        plant.load(root)


def test_6_everything_at_once(tmp_path):
    root = kalla(tmp_path)
    swap(root, f"{where.PLANT}/{plant.MACHINES}", "KRAW1,KIN", "KRAW1,NOWHERE")
    swap(root, f"{where.PLANT}/{plant.MACHINES}", "KHIGH2,", "KHIGH1,")
    swap(root, f"{where.PLANT}/{plant.PARTS}", "motor,38000", "motor,free")
    with pytest.raises(water.NetworkError) as e:
        plant.load(root)
    assert all(x in str(e.value) for x in ("NOWHERE", "duplicate id", "motor: price_sek"))
    swap(root, where.ASSETS, "KRAW1,KIN", "KRAW1,NOWHERE")
    with pytest.raises(assets.ListError, match=r"org/assets.csv: row \d+ \(KRAW1\): missing parent"):
        assets.build(where=root)


def test_2_and_7_the_night_goes_on_and_finished_weeks_stay(tmp_path):
    root, out = kalla(tmp_path / "k"), tmp_path / "o"
    go = lambda n: nightrun.run_night(root, out, n, free=lambda: 0.9, cast=CAST)
    assert go("n1")["ran"]
    st = json.loads((out / "state.json").read_text())   # as the code before this change left it
    assert set(plant.fingerprint(root)) <= set(st["plant"])
    st["plant"] = {k: v for k, v in st["plant"].items() if k not in plant.fingerprint(root)}
    (out / "state.json").write_text(json.dumps(st))
    assert go("n2")["ran"]
    files = lambda: {p: p.read_bytes() for p in out.rglob("*") if p.is_file()}
    swap(root, where.ASSETS, "booster pump 1,duty,,", "booster pump 1,duty,C,")   # the class comes from criticality.csv, this column is a copy
    assert go("n3")["ran"]
    before = files()
    for file in [*(f"{where.PLANT}/{f}" for f in plant.FILES), where.ASSETS]:
        was = (root / file).read_text()
        text = was.replace("Kalla waterworks", "Kalla water") if "Kalla waterworks" in was else was.replace("\n", "changed\n").replace("notechanged", "note", 1)
        (root / file).write_text(text)
        with pytest.raises(water.NetworkError, match=re.escape(Path(file).name) + " changed"):
            go("n4")
        (root / file).write_text(was)
        assert files() == before
    assert go("n4")["ran"]


def test_8_hidden_stays_hidden(tmp_path):
    root, out = kalla(tmp_path / "k"), tmp_path / "o"
    for n in range(3):
        nightrun.run_night(root, out, f"n{n}", free=lambda: 0.9, cast=CAST)
    text = "\n".join(p.read_text() for p in (out / "reports").rglob("*.md")) + json.dumps(reportspush.sim_state(out, root))
    assert "hidden" not in text and not any(f in text for f in plant.FILES) and "KVALVE1" not in text
    assert not re.search(r"travel|lead_|mean demand|works\.csv", text)
