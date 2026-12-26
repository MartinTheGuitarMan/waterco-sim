"""Stations and zones (decisions/failures-reach-the-water-acceptance.md). Test numbers follow that list."""
import csv
import random
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import pytest

from wpc import assets, balance, changes, grapevine, kpi, nightrun, plant, report, water, world, worklog

from . import where

ROOT = Path(__file__).resolve().parent.parent
LIVE = changes.Changes({world.WATER: 1})
JULY = datetime(2027, 7, 12)
NET = water.load()
STATIONS = {k: r["pumps"] for k, r in NET.links.items() if r["kind"] == "station"}
ZONE = {k: k.replace("station", "zone") for k in STATIONS}


def week(out=(), hours=168, start=JULY, seed=1, **kw):
    return world.run(seed=seed, start=start, hours=hours, faults=kw.pop("faults", False), dated=kw.pop("dated", LIVE), forced={p: (0, hours) for p in out}, **kw)


@pytest.fixture(scope="module")
def healthy():
    return week(hours=48)


def supplied(res):
    return {z: 1 - res.zones.missing[z] / res.zones.asked[z] for z in res.zones.asked}


@pytest.mark.parametrize("station", STATIONS)
def test_1_a_dead_station_empties_its_own_zone_only(station, healthy):
    res = week(STATIONS[station], hours=48)
    now, before = np.array(res.zones.supply).sum(0), np.array(healthy.zones.supply).sum(0)
    for i, z in enumerate(NET.zones):
        if z == ZONE[station]:
            assert supplied(res)[z] < 0.001
        else:
            assert abs(now[i] / before[i] - 1) < 0.001, z


@pytest.mark.parametrize("pump", NET.pumps)
def test_2_a_standby_that_takes_over_gives_no_loss(pump):
    res = week([pump])
    assert min(supplied(res).values()) >= 0.9999
    assert not any(res.arrays()[(pump, "running")])


@pytest.mark.parametrize("seed", (1, 2, 3))
def test_3_no_failures_no_change(seed):
    for start in (datetime(2027, 1, 4), JULY):
        new, old = week(seed=seed, start=start), week(seed=seed, start=start, dated=None)
        assert abs(new.kpis()["delivered_fraction"] - old.kpis()["delivered_fraction"]) <= 0.0001
        assert min(supplied(new).values()) >= 0.9999


@pytest.mark.parametrize("station", [k for k, p in STATIONS.items() if len(p) == 3])
def test_4_one_pump_where_two_are_needed(station, healthy):
    res, i = week(STATIONS[station][:2], hours=48), list(NET.zones).index(ZONE[station])
    top = int(np.array(healthy.zones.demand)[:, i].argmax())
    one, two = np.array(res.zones.pressure)[:, i], np.array(healthy.zones.pressure)[:, i]
    print(station, "pressure at the peak:", one[top].round(1), "m with one,", two[top].round(1), "with two; supplied", round(supplied(res)[ZONE[station]], 4))
    assert one[top] <= two[top] - 5 and (one <= two + 1e-6).all()
    assert (np.array(res.zones.supply)[:, i] <= np.array(healthy.zones.supply)[:, i] * (1 + 1e-5)).all()


def test_5_a_worn_pump_gives_less():
    eng, asks = water.Water(NET), {z: 1400 * s for z, s in NET.zones.items()}
    for station, pumps in STATIONS.items():
        if len(pumps) == 2:
            p = [eng.solve(0.6, {q: (c if q == pumps[0] else 1.0) for ps in STATIONS.values() for q in ps[:max(1, len(ps) - 1)]}, asks).pressure[ZONE[station]]
                 for c in (1, .9, .8, .7, .6, .5)]
            assert all(b < a for a, b in zip(p, p[1:])), (station, p)
    eng.close()


@pytest.mark.parametrize("seed", (1, 2, 3, 4, 5))
def test_6_it_adds_up_with_failures(seed):
    dated = changes.Changes({**changes.load().weeks, **{n: 1 for n in changes.load().weeks}})
    res = world.run(seed=seed, hours=168 * 26, step_min=15, record_every=24, dated=dated)
    assert res.truth and res.zones.books.steps == 168 * 26 * 4
    assert res.zones.books.error() <= 1e-9
    print(seed, "missing m3 in half a year:", {z: round(x) for z, x in res.zones.missing.items()})


def test_6_random_states():
    r, eng = random.Random(6), water.Water(NET)
    for _ in range(200):
        often = r.random()
        on = [p for p in NET.pumps if r.random() < often]
        for _ in range(10):
            f = eng.solve(r.random(), {p: r.uniform(0.5, 1) for p in on}, {z: r.uniform(400, 1650) * s for z, s in NET.zones.items()})
            assert abs(f.out - sum(f.supply.values())) <= 1e-9 * max(f.out, 1e-12)
            assert abs(f.out - sum(f.pump.values())) <= 1e-9 * max(f.out, 1e-12)
    assert len(eng.ready) <= water.KEEP
    eng.close()


def test_6_a_planted_error_stops_the_run(monkeypatch):
    solve = water.Water.solve

    def leaky(self, *a):
        f = solve(self, *a)
        f.supply["zone 3"] += f.out * 1e-6
        return f
    monkeypatch.setattr(water.Water, "solve", leaky)
    with pytest.raises(balance.ImbalanceError, match="water at hour 0: does not add up"):
        week(hours=1)


def test_6_the_law_by_itself():
    b = balance.Books("sand", 10.0)
    b.step(1, {"cart": 5.0}, {"spill": 1.0}, 14.0)
    b.close()
    for came, went, left in (({"cart": 5.0}, {}, 14.0), ({}, {"spill": -1.0}, 15.0), ({}, {"spill": float("nan")}, 14.0)):
        with pytest.raises(balance.ImbalanceError):
            b.step(2, came, went, left)


def test_7_losses_have_names(healthy):
    raw = healthy.zones.books.came["raw water"]
    assert healthy.zones.books.went["process water"] == pytest.approx(plant.load().works.process * raw)
    z, on = world.Zones(NET, NET.volume - 10, 0.02), {p: 1.0 for p in NET.pumps}
    _, _, V, over = z.step(0, 1.0, NET.volume - 10, 2000.0, 500.0, on)
    assert V == NET.volume and over == pytest.approx(1490, abs=0.1) and z.books.went["overflow"] == over
    z.close()
    # high-lift pumps that cannot take what the intake gives: before, the rest vanished between the halls
    halls = [r["asset_id"] for r in assets.build() if r["asset_type"] == "high-lift pump"]
    res = week(halls[:3], hours=24)
    a = res.arrays()
    intake = sum(v for (x, tag), v in a.items() if tag == "flow_m3h" and "RWP" in x)
    assert np.allclose(intake * (1 - plant.load().works.process), a[("WC1", "delivered_m3h")])


def test_8_an_empty_store_passes_on_only_what_comes_in():
    z, on = world.Zones(NET, 20.0, 0.02), {p: 1.0 for p in NET.pumps}
    f, keep_up, V, _ = z.step(0, 1.0, 20.0, 300.0, 1000.0, on)
    assert V == 0.0 and keep_up == pytest.approx(0.32, abs=1e-4)
    assert sum(z.missing.values()) == pytest.approx(680, abs=0.1) and "missing" not in str(z.books.went)
    z.close()


def test_9_finished_weeks_stay():
    dated = changes.load()
    first = dated.weeks[world.WATER]
    before = changes.Changes({n: w for n, w in dated.weeks.items() if n != world.WATER})
    a, b = (world.run(seed=11, hours=168 * n, dated=d) for n, d in ((first, dated), (first - 1, before)))
    n = len(b.t)
    assert a.zones is not None and b.zones is None
    assert all(np.array_equal(v[:n], b.arrays()[k]) for k, v in a.arrays().items())


def test_10_the_company_does_not_see_it(tmp_path):
    dead = STATIONS["station 3"]
    res, plain = week(dead), week(dead, dated=None)
    assert set(res.series) == set(plain.series)
    cast = worklog.load_cast()
    rows, sides = worklog.build_log(res, cast, 1)
    path, facts = report.write_weekly(res, rows, sides, 0, tmp_path, ROOT)
    gv, _ = grapevine.write_week(res, sides, cast, 0, 1, tmp_path / "g")
    text = path.read_text() + kpi.table(kpi.compute(res, rows, sides, 0.0, 168.0)) + Path(gv).read_text()
    assert "Delivered share of demand: 100.00 %" in text and supplied(res)["zone 3"] < 0.001   # nobody can tell from this
    assert not any(w in text.lower() for w in ("zone 3", "pressure in", "unmet", "missing supply"))
    # what can be told: less leaves the reservoirs
    whole = week().arrays()[("WC1", "demand_m3h")].mean()
    assert res.arrays()[("WC1", "demand_m3h")].mean() == pytest.approx(0.9 * whole, rel=0.01)


def files(folder, nodes, links):
    folder.mkdir()
    for name, head, rows in ((water.NODES, water.NODE_FIELDS, nodes), (water.LINKS, water.LINK_FIELDS, links)):
        with open(folder / name, "w", newline="") as f:
            w = csv.DictWriter(f, head)
            w.writeheader()
            w.writerows(rows)
    return folder


def pipe(n, a, b, d=300):
    return dict(zip(water.LINK_FIELDS, [n, "pipe", a, b, 1000, d, 120]))


def other():
    nodes = [dict(node="pond", kind="store", ground_m=80, volume_m3=900, depth_m=3), dict(node="fork", kind="junction", ground_m=10),
             dict(node="low town", kind="zone", ground_m=20, demand_share=0.7), dict(node="lifted", kind="junction", ground_m=10), dict(node="hill", kind="zone", ground_m=90, demand_share=0.3)]
    links = [pipe("a", "pond", "fork"), pipe("b", "fork", "low town"), pipe("c", "lifted", "hill"),
             {**dict.fromkeys(water.LINK_FIELDS, ""), **dict(link="hoist", kind="station", pumps="big; small", pump_m3h=60, pump_head_m=45, **{"from": "fork", "to": "lifted"})}]
    return nodes, links


def test_11_another_network_same_code(tmp_path):
    net = water.load(files(tmp_path / "n", *other()))
    eng, asks = water.Water(net), {"low town": 140.0, "hill": 60.0}
    on, off = eng.solve(0.5, {"big": 1.0}, asks), eng.solve(0.5, {}, asks)
    assert on.supply["hill"] == pytest.approx(60, rel=1e-4) and off.supply["hill"] == 0 and off.pump == {"big": 0, "small": 0}
    assert off.supply["low town"] == pytest.approx(140, rel=1e-4)   # this zone needs no pump
    eng.close()
    for name in ("balance.py", "water.py"):
        text = (ROOT / "src/wpc" / name).read_text()
        assert not any(w in text for w in ("WC1", "WaterCo", "BS1", "zone 1", "station 1", "trunk"))


def test_11_nothing_flows_into_a_dead_end():
    on, ways = NET.flowing({p for k, ps in STATIONS.items() if k != "station 3" for p in ps})
    assert "zone 3" not in on and "station 3 in" not in on and "feed 3" not in ways and "zone 4" in on
    assert NET.flowing(set())[1] == set()


@pytest.mark.parametrize("change,why", [
    (lambda n, l: l[1].update(to="nowhere"), "no node called 'nowhere'"), (lambda n, l: l[3].update(pumps=""), "a station without pumps"),
    (lambda n, l: n[2].update(demand_share=0.6), "add up to 0.9"), (lambda n, l: l.pop(2), "hill: cannot be reached"),
    (lambda n, l: n[0].update(kind="junction"), "exactly one store"), (lambda n, l: l[0].update(diameter_mm="wide"), "diameter_mm must be a number")])
def test_12_a_broken_file_stops(tmp_path, change, why):
    nodes, links = other()
    change(nodes, links)
    with pytest.raises(water.NetworkError, match=why):
        water.load(files(tmp_path / "n", nodes, links))
    with pytest.raises(water.NetworkError, match="no such pump in the plant"):
        water.load(files(tmp_path / "m", *other()), plant={"big"})


def test_13_fast_enough():
    week(hours=1)
    t = time.time()
    week(dated=None)
    old = time.time() - t
    t = time.time()
    week()
    assert time.time() - t - old <= 2


def test_14_without_the_engine_nothing_imports(tmp_path):
    (tmp_path / "wntr").mkdir()
    (tmp_path / "wntr/__init__.py").write_text("raise ImportError('not installed')\n")
    r = subprocess.run([sys.executable, "-c", f"import sys; sys.path[:0] = [{str(tmp_path)!r}, {str(ROOT / 'src')!r}]; import wpc.nightrun"], capture_output=True, text=True)
    assert r.returncode != 0 and "not installed" in r.stderr


def test_14_a_changed_network_is_refused(tmp_path):
    root, out = tmp_path / "root", tmp_path / "out"
    for d in ("org", "decisions", "hidden", "docs", "inbox"):
        shutil.copytree(ROOT / d, root / d)
    shutil.copy(ROOT / "README.md", root)
    shutil.copy(where.HERE.file, root)
    listed = root / "decisions/dated-changes.csv"
    listed.write_text(listed.read_text().replace(f"{world.WATER},6,", f"{world.WATER},1,"))
    assert nightrun.run_night(root, out, "a", free=lambda: 1.0)["ran"]
    f = root / where.PLANT / "links.csv"
    f.write_text(f.read_text().replace(",3400,350,", ",3400,300,"))
    before = {p: p.read_bytes() for p in out.rglob("*") if p.is_file()}
    with pytest.raises(water.NetworkError, match="sim week 1 ran with it"):
        nightrun.run_night(root, out, "b", free=lambda: 1.0)
    assert {p: p.read_bytes() for p in out.rglob("*") if p.is_file()} == before
