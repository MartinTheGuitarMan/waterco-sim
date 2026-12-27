"""Chlorine (decisions/failures-reach-the-water-b-acceptance.md). Test numbers follow that list."""
import math
import shutil
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import pytest

from wpc import balance, changes, grapevine, kpi, nightrun, report, transport, water, world, worklog

from .test_water import files, other

ROOT = Path(__file__).resolve().parent.parent
WET, LIVE = changes.Changes({world.WATER: 1}), changes.Changes({world.WATER: 1, world.CHLORINE: 1})
JAN, JULY = datetime(2027, 1, 4), datetime(2027, 7, 12)
HYPO = "WC1-PL-L1-DOS02"
NET = water.load()
DAY = 24


def run(days, start=JAN, out=None, dated=LIVE, seed=1, **kw):
    return world.run(seed=seed, start=start, hours=DAY * days, faults=False, dated=dated, forced=out or {}, **kw)


def residual(res):
    return np.array(res.zones.residual)


@pytest.mark.parametrize("start", (JAN, JULY))
def test_1_the_healthy_band(start):
    res = run(28, start)
    store, taps = np.array(res.zones.in_store), residual(res)
    print(start.date(), "reservoirs", store.min().round(3), store.max().round(3), "taps", taps.min().round(3), taps.max().round(3))
    assert 0.55 <= store.min() and store.max() <= 0.70
    assert 0.45 <= taps.min() and taps.max() <= 0.70


def test_2_against_the_textbook():
    nodes = {"tank": dict(kind="store", ground_m=50, volume_m3=1000.0, depth_m=5), "town": dict(kind="zone", ground_m=0, demand_share=1.0)}
    net = water.Network(nodes, {"p": {"kind": "pipe", "from": "tank", "to": "town", "length_m": 5000.0, "diameter_mm": 500.0, "roughness": 120.0, "pumps": []}})
    c, q, dt, k = transport.Carried(net, "x", 2.0, 600.0, 0.0), 50.0, 5 / 60, 2.0 / 24
    f = water.Flow(q, {"town": q}, {}, {}, {"p": q})
    for n in range(12 * 24 * 14):
        c.step(n * dt, dt, 600.0, q, 1.0 * q * dt, f, 1.0, 0.0, 600.0)
    assert c.level == pytest.approx(1 / (1 + k * 600 / q), rel=0.01)
    assert c.at["town"] == pytest.approx(c.level * math.exp(-k * c.size["p"] / q), rel=0.01)


@pytest.fixture(scope="module")
def twins():
    """Half a dose on line 1 for ten days, then healthy for ten more."""
    cap = world.Pump.capmult

    def weak(self, t):
        return 0.5 if self.asset_id == HYPO and DAY * 2 <= t < DAY * 12 else cap(self, t)
    healthy = run(22)
    with pytest.MonkeyPatch.context() as m:
        m.setattr(world.Pump, "capmult", weak)
        sick = run(22)
    return np.array(healthy.t), 1 - residual(sick) / residual(healthy)


def test_3_half_a_dose_on_one_line(twins):
    t, lost = twins
    end = lost[t < DAY * 12][-1]
    print("lost after ten days", end.round(4))
    assert (0.23 <= end).all() and (end <= 0.27).all()


def test_4_not_at_once(twins):
    t, lost = twins
    assert np.allclose(lost[t < DAY * 2], 0)
    hour, half = lost[np.searchsorted(t, DAY * 2 + 1)], lost[np.searchsorted(t, DAY * 2 + 12)]
    final = lost[t < DAY * 12][-1]
    print("lost after 1 h", hour.round(4), "after 12 h, share of the final loss", (half / final).round(2))
    assert (hour <= 0.02).all() and (half >= final / 3).all() and (half <= 0.9 * final).all()


def test_5_it_comes_back(twins):
    assert (np.abs(twins[1][-1]) <= 0.01).all()


@pytest.mark.parametrize("seed", (1, 2, 3, 4, 5))
def test_6_it_adds_up_with_failures(seed):
    dated = changes.Changes({n: 1 for n in changes.load().weeks})
    res = world.run(seed=seed, hours=168 * 26, step_min=15, record_every=24, dated=dated)
    b = res.zones.chlorine.books
    assert b.steps == 168 * 26 * 4 and b.error() <= 1e-9 and {k for k in b.went if not k.startswith("leak in ")} == {*NET.zones, "overflow", "decayed"}
    low = residual(res).min(0)
    print(seed, "lowest residual in half a year", low.round(2))


def test_6_a_planted_error_stops_the_run(monkeypatch):
    push = transport.Carried.push
    monkeypatch.setattr(transport.Carried, "push", staticmethod(lambda p, v, m: push(p, v, m) * (1 + 1e-6)))
    with pytest.raises(balance.ImbalanceError, match="chlorine at hour 0: does not add up"):
        run(1)


def test_7_overflow_takes_its_chlorine(monkeypatch):
    z, on = world.Zones(NET, NET.volume - 10, 0.02), {p: 1.0 for p in NET.pumps}
    dose = water.dosing("chlorine")
    z.add_chlorine(dose, NET.volume - 10, 1000.0)
    _, _, _, over = z.step(0, 1.0, NET.volume - 10, 2000.0, 500.0, on, dict.fromkeys(dose.pumps, 1.0))
    assert over > 1000 and z.chlorine.books.went["overflow"] == pytest.approx(over * z.chlorine.level, rel=0.05)
    z.close()


@pytest.fixture(scope="module")
def one_dead():
    """(healthy, zone 3 dead from day 1) for eleven days."""
    return run(11), run(11, out={p: (DAY, DAY * 11) for p, s in NET.pumps.items() if s == "station 3"})


THREE = list(NET.zones).index("zone 3")
OTHERS = [j for j in range(len(NET.zones)) if j != THREE]


def test_8_a_dead_zone_goes_stale(one_dead):
    b = residual(one_dead[1])
    assert b[DAY * 6 * 12, THREE] < 0.12 * b[0, THREE] and (np.diff(b[13 * 24:, THREE]) < 0).all()   # exp(-0.5 * 5) is 0.08


@pytest.mark.xfail(strict=True, reason="check 8 as first written: it forgot that the reservoirs turn over more slowly (see the amendment)")
def test_8_the_others_do_not_change(one_dead):
    a, b = map(residual, one_dead)
    assert np.allclose(a[:, OTHERS], b[:, OTHERS], rtol=0.001)


def test_8b_the_others_fall_by_what_the_formula_says(one_dead):
    a, b = one_dead
    kv = water.dosing("chlorine").decay_per_day / 24 * 0.6 * NET.volume
    q = [r.arrays()[("WC1", "demand_m3h")][-DAY * 12 * 5:].mean() for r in (a, b)]
    said = 1 - (1 + kv / q[0]) / (1 + kv / q[1])
    store = 1 - np.mean(b.zones.in_store[-DAY * 12:]) / np.mean(a.zones.in_store[-DAY * 12:])
    taps = 1 - residual(b)[-DAY * 12:, OTHERS].mean(0) / residual(a)[-DAY * 12:, OTHERS].mean(0)
    print("formula", round(said, 4), "reservoirs", store.round(4), "taps", taps.round(4))
    assert abs(store - said) <= 0.005 and (taps >= store - 1e-4).all() and (taps <= store + 0.02).all()


def test_9_another_substance_and_network(tmp_path):
    net = water.load(files(tmp_path / "n", *other()))
    eng, c = water.Water(net), transport.Carried(net, "salt", 0.0, 500.0, 2.0)
    f = eng.solve(0.5, {"big": 1.0}, {"low town": 140.0, "hill": 60.0})
    for n in range(2000):
        c.step(n / 12, 1 / 12, 500.0, f.out, 5.0 * f.out / 12, f, 1.0, 0.0, 500.0)
    eng.close()
    assert c.books.went["decayed"] == 0 and c.at["hill"] == pytest.approx(5, rel=1e-3) and c.at["low town"] == pytest.approx(5, rel=1e-3)
    text = (ROOT / "src/wpc/transport.py").read_text()
    assert not any(w in text for w in ("WC1", "WaterCo", "zone 1", "station 1", "chlorine"))


def test_9_a_pipe_that_runs_backwards():
    net = water.Network({"s": dict(kind="store", ground_m=9, volume_m3=10.0, depth_m=1), "z": dict(kind="zone", ground_m=0, demand_share=1.0)},
                        {"p": {"kind": "pipe", "from": "z", "to": "s", "length_m": 100.0, "diameter_mm": 100.0, "roughness": 120.0, "pumps": []}})
    c = transport.Carried(net, "salt", 0.0, 10.0, 1.0)
    c.step(0, 1.0, 10.0, 0.5, 5.0, water.Flow(0.5, {"z": 0.5}, {}, {}, {"p": -0.5}), 1.0, 0.0, 10.0)
    assert c.at["z"] == pytest.approx(1.0) and list(c.pipes["p"])[-1][1] > 0.5   # the new, stronger water lies at the store's end


def test_10_the_water_is_the_same():
    dated = changes.load()
    first, both = dated.weeks[world.CHLORINE], dict(seed=11, start=nightrun.START, step_min=15)
    a, b = world.run(hours=168 * first, dated=dated, **both), world.run(hours=168 * (first - 1), dated=changes.Changes({n: w for n, w in dated.weeks.items() if n != world.CHLORINE}), **both)
    assert all(np.array_equal(v[:len(b.t)], b.arrays()[k]) for k, v in a.arrays().items())
    a, b = run(3), run(3, dated=WET)
    assert a.zones.supply == b.zones.supply and a.zones.pressure == b.zones.pressure and b.zones.chlorine is None


def test_11_the_company_does_not_see_it(tmp_path):
    out = {HYPO: (0, 168)}
    res, plain = run(7, out=out), run(7, out=out, dated=WET)
    assert set(res.series) == set(plain.series) and all(np.array_equal(v, plain.arrays()[k]) for k, v in res.arrays().items())
    cast = worklog.load_cast()
    said = []
    for r, d in ((res, "a"), (plain, "b")):
        rows, sides = worklog.build_log(r, cast, 1)
        path, _ = report.write_weekly(r, rows, sides, 0, tmp_path / d, ROOT)
        gv, _ = grapevine.write_week(r, sides, cast, 0, 1, tmp_path / d / "g")
        said.append(path.read_text() + kpi.table(kpi.compute(r, rows, sides, 0.0, 168.0)) + Path(gv).read_text())
    assert said[0] == said[1] and "residual" not in said[0].lower()


@pytest.mark.parametrize("name,old,new,why", [
    ("dosing.csv", "WC1-PL-L1-DOS02", "WC1-PL-L9-DOS02", "no such pump"), ("dosing.csv", "chlorine,0.5,0.8,line 1", "chlorine,0.4,0.8,line 1", "add up to 0.9"),
    ("dosing.csv", "0.5,0.8,line 1", "0.5,much,line 1", "set_mg_l must be a number"), ("substances.csv", "chlorine", "ozone", "no decay rate for chlorine"), ("substances.csv", None, None, "is missing")])
def test_12_a_broken_file_stops(tmp_path, name, old, new, why):
    d = shutil.copytree(ROOT / water.FOLDER, tmp_path / "plant")
    if old is None:
        (d / name).unlink()
    else:
        (d / name).write_text((d / name).read_text().replace(old, new))
    with pytest.raises(water.NetworkError, match=why):
        water.dosing("chlorine", d, plant=set(NET.pumps) | {HYPO, "WC1-PL-L2-DOS02"})


def test_13_fast_enough():
    run(1)
    took = []
    for dated in (WET, LIVE):
        t = time.time()
        run(7, dated=dated)
        took.append(time.time() - t)
    assert took[1] - took[0] <= 1
