"""Pipes that leak (decisions/failures-reach-the-water-c-acceptance.md). Test numbers follow that list."""
import math
import shutil
import time
from pathlib import Path

import numpy as np
import pytest

from wpc import changes, grapevine, kpi, nightrun, ontology, pipes, report, water, world, worklog

from .test_water import files, other

ROOT = Path(__file__).resolve().parent.parent
ALL = {n: 1 for n in changes.load().weeks}
LIVE, DRY = changes.Changes(ALL), changes.Changes({n: w for n, w in ALL.items() if n != world.PIPES})
NET = water.load()
WHAT, DAYS = pipes.load(NET)
ON, ASKS = {p: 1.0 for s in {k: r["pumps"] for k, r in NET.links.items() if r["kind"] == "station"}.values() for p in s[:max(1, len(s) - 1)]}, {z: 1100 * s for z, s in NET.zones.items()}
G = 9.81


@pytest.mark.parametrize("seed", (1, 2, 3, 4, 5))
def test_1_7_8_two_years(seed):
    res = world.run(seed=seed, hours=168 * 104, step_min=60, record_every=24, dated=LIVE)
    z, b = res.zones, res.zones.books
    assert b.error() <= 1e-9 and z.chlorine.books.error() <= 1e-9 and b.steps == 168 * 104
    lost = {k: v for k, v in b.went.items() if k.startswith("leak in ")}
    assert z.pipes.truth and set(lost) <= {"leak in " + d["zone"] for d in WHAT.values()} and set(lost) <= set(z.chlorine.books.went)
    for name, m3 in lost.items():
        assert m3 == pytest.approx(sum(d["m3"] for d in z.pipes.truth if "leak in " + d["zone"] == name), rel=1e-9)
    need = z.pipes.leak["shows_from_m3h"]
    assert all(d["most_m3h"] >= need for d in z.pipes.truth if d["called_h"] is not None)
    assert all(d["mended_h"] is None or d["mended_h"] > d["called_h"] for d in z.pipes.truth)
    print(seed, "leaks in two years:", len(z.pipes.truth), "called in:", sum(d["called_h"] is not None for d in z.pipes.truth), "share of the raw water: %.2f %%" % (100 * sum(lost.values()) / b.came["raw water"]))


def test_2_off_means_off(monkeypatch):
    b = world.run(seed=3, hours=168 * 8, step_min=30, dated=DRY)
    monkeypatch.setattr(pipes.Pipes, "holes", lambda self, t: {})
    a = world.run(seed=3, hours=168 * 8, step_min=30, dated=LIVE)
    assert all(np.array_equal(v, b.arrays()[k]) for k, v in a.arrays().items())
    told = lambda r: [(e["asset_id"], e["type"], e["onset_h"], e["fail_h"], e["repair_h"]) for e in r.truth]
    assert told(a) == told(b)
    assert a.zones.supply == b.zones.supply and a.zones.residual == b.zones.residual and a.zones.books.went == b.zones.books.went


@pytest.mark.parametrize("pipe", NET.pipes)
def test_3_4_9_the_equation(pipe):
    eng, hole = water.Water(NET), 2e-4
    whole = eng.solve(0.6, ON, ASKS)
    f = eng.solve(0.6, ON, ASKS, {pipe: hole})
    p = eng.last.pressure(water.LEAK + pipe)
    assert f.leak[pipe] == pytest.approx(3600 * 0.75 * hole * math.sqrt(2 * G * p), rel=0.001)
    assert 1.8 <= eng.solve(0.6, ON, ASKS, {pipe: 2 * hole}).leak[pipe] / f.leak[pipe] <= 2
    zone = WHAT[pipe]["zone"]
    assert all(f.pressure[z] <= whole.pressure[z] + 1e-4 for z in NET.zones) and (zone == "main" or f.pressure[zone] < whole.pressure[zone])
    assert f.out == pytest.approx(sum(f.supply.values()) + f.leak[pipe], rel=1e-9)
    high = {n: dict(r, ground_m=r["ground_m"] + 40) if r["kind"] == "store" else r for n, r in NET.nodes.items()}
    up = water.Water(water.Network(high, NET.links))
    g = up.solve(0.6, ON, ASKS, {pipe: hole})
    p2 = up.last.pressure(water.LEAK + pipe)
    assert p2 >= p * 4 / 3 and g.leak[pipe] / f.leak[pipe] == pytest.approx(math.sqrt(p2 / p), rel=0.001)
    eng.close(), up.close()


def count(what, net=NET, seeds=200, years=2):
    """Leaks when every one is mended the day it comes."""
    n = 0
    for seed in range(seeds):
        c = pipes.Pipes(net, what, DAYS, seed)
        for d in range(0, int(365 * years), 5):
            c.step(d * 24.0, 120.0)
            for x in c.open.values():
                x["mended_h"] = 0.0
        n += len(c.truth)
    return n


def test_5_old_pipes_leak_more():
    old, new = (count({p: dict(d, installed=y) for p, d in WHAT.items()}) for y in (1950, 2010))
    print("leaks, laid 1950 and 2010:", old, new)
    assert old >= 3 * new > 0


def test_6_longer_pipes_leak_more():
    long = water.Network(NET.nodes, {k: dict(r, length_m=4 * r["length_m"]) if r["kind"] == "pipe" else r for k, r in NET.links.items()})
    old = {p: dict(d, installed=1950) for p, d in WHAT.items()}
    a, b = count(old, seeds=300, years=3), count(old, long, seeds=300, years=3)
    print("leaks, one length and four:", a, b)
    assert a >= 1000 and 3.6 <= b / a <= 4.4


def test_7_it_grows_until_it_is_mended():
    c = pipes.Pipes(NET, {p: dict(d, installed=1900) for p, d in WHAT.items()}, DAYS, 1)
    t = 0.0
    while not c.open:
        c.step(t, 24.0)
        t += 24
    p = next(iter(c.open))
    sizes = [c.hole(p, t + 24 * k) for k in range(300)]
    assert all(b >= a for a, b in zip(sizes, sizes[1:])) and sizes[-1] == pytest.approx(c.open[p]["full_cm2"] * 1e-4)
    age = c.age[p]
    c.open[p]["mended_h"] = t
    c.step(t, 24.0)
    assert p not in c.holes(t) and c.age[p] == pytest.approx(age + 1)


def test_8_small_ones_stay_unknown():
    c = pipes.Pipes(NET, {p: dict(d, installed=1900) for p, d in WHAT.items()}, DAYS, 2)
    t = 0.0
    for _ in range(4000):
        c.step(t, 24.0)
        c.flowed(t, 24.0, dict.fromkeys(c.open, 2.9))
        t += 24
    assert len(c.open) >= 10 and all(d["called_h"] is None for d in c.truth)


def test_10_another_network(tmp_path):
    net = water.load(files(tmp_path / "n", *other()))
    what = {p: dict(material="steel", zone="hill" if p == "c" else "town", installed=1900) for p in net.pipes}
    c = pipes.Pipes(net, what, (1, 2), 1)
    for k in range(3000):
        c.step(k * 24.0, 24.0)
    f = water.Water(net).solve(0.5, {"big": 1.0}, {"low town": 100.0, "hill": 30.0}, c.holes(3000 * 24.0))
    assert set(f.leak) == set(net.pipes) and min(f.leak.values()) > 0
    text = (ROOT / "src/wpc/pipes.py").read_text()
    assert not any(w in text for w in ("WC1", "WaterCo", "zone 1", "feed 1", "trunk"))


def test_10_a_leak_before_a_dead_station_still_runs():
    dead = {p: c for p, c in ON.items() if NET.pumps[p] != "station 3"}
    f = water.Water(NET).solve(0.6, dead, ASKS, {"feed 3": 2e-4, "delivery 3": 2e-4})
    assert f.leak["feed 3"] > 5 and f.leak["delivery 3"] == 0 and f.supply["zone 3"] == 0
    assert f.out == pytest.approx(sum(f.supply.values()) + f.leak["feed 3"], rel=1e-9)


def test_11_finished_weeks_stay():
    dated = changes.load()
    first, kw = dated.weeks[world.PIPES], dict(seed=11, start=nightrun.START, step_min=15)
    a = world.run(hours=168 * (first + 1), dated=dated, **kw)
    b = world.run(hours=168 * (first - 1), dated=changes.Changes({n: w for n, w in dated.weeks.items() if not n.startswith("water-")}), **kw)
    assert all(np.array_equal(v[:len(b.t)], b.arrays()[k]) for k, v in a.arrays().items())
    begun = lambda r: [(e["asset_id"], e["type"], e["onset_h"]) for e in r.truth if e["onset_h"] < 168 * (first - 1)]
    assert begun(a) == begun(b)


def test_12_the_company_does_not_see_it(tmp_path, monkeypatch):
    monkeypatch.setattr(pipes.Pipes, "holes", lambda self, t: {p: 3e-4 for p in ("feed 3", "delivery 6")} if t > 0 else {})
    monkeypatch.setattr(pipes.Pipes, "flowed", lambda *a: None)
    a = world.run(seed=1, hours=168, faults=False, dated=LIVE)
    b = world.run(seed=1, hours=168, faults=False, dated=DRY)
    assert set(a.series) == set(b.series)
    assert a.arrays()[("WC1", "demand_m3h")].mean() > b.arrays()[("WC1", "demand_m3h")].mean() + 30   # more leaves the reservoirs
    cast = worklog.load_cast()
    rows, sides = worklog.build_log(a, cast, 1)
    path, _ = report.write_weekly(a, rows, sides, 0, tmp_path, ROOT)
    gv, _ = grapevine.write_week(a, sides, cast, 0, 1, tmp_path / "g")
    text = (path.read_text() + kpi.table(kpi.compute(a, rows, sides, 0.0, 168.0)) + Path(gv).read_text()).lower()
    assert not any(w in text for w in ("leak in", "feed 3", "delivery 6", "burst", "contractor"))


@pytest.mark.parametrize("name,old,new,why", [
    ("pipes.csv", "feed 3,", "feed 9,", "feed 9: no such pipe.*feed 3: no row"), ("pipes.csv", "cast iron,1958", "bamboo,1958", "unknown material 'bamboo'"),
    ("pipes.csv", "1958", "2958", "installed must be a year"), ("settings.csv", 'earliest (days)",3,', 'earliest (days)",30,', "the first not above the last")])
def test_13_a_broken_file_stops(tmp_path, name, old, new, why):
    d = shutil.copytree(ROOT / water.FOLDER, tmp_path / "plant")
    assert old in (d / name).read_text()
    (d / name).write_text((d / name).read_text().replace(old, new))
    with pytest.raises(water.NetworkError, match=why):
        pipes.load(NET, d)


def test_13_the_ontology_knows_pipes():
    o = ontology.load()
    del o["leak"]["shape"]
    o["pipe_materials"]["PE"]["life_years"] = 0
    assert ontology.check(o) == ["leak: shape is missing", "pipe material 'PE': life_years must be above 0"]


def test_14_fast_enough():
    kw = dict(seed=1, faults=False)
    world.run(hours=1, dated=LIVE, **kw)
    took = []
    for dated in (DRY, LIVE):
        t = time.time()
        world.run(hours=168, dated=dated, **kw)
        took.append(time.time() - t)
    assert took[1] - took[0] <= 1
