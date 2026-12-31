"""The high-lift pumps work against the level in the store (decisions/high-lift-pumps-feel-the-level-acceptance.md). Test numbers
follow that list. 1 and 13 are run by script; 7 is test_water's test_6, which runs with every rule on."""
import ctypes
import math
import random
import time
from datetime import datetime

import numpy as np
import pytest
from wntr.epanet.toolkit import ENepanet

from wpc import changes, highlift, plant, water, world

from . import where

NET, PLANT = water.load(), plant.load()
HALL = [r["asset_id"] for r in PLANT.rotating if r["asset_type"] == "high-lift pump"]
RAW = [r["asset_id"] for r in PLANT.rotating if r["asset_type"] == "raw water pump"]
NOMINAL = PLANT.types["high-lift pump"]["nominal_m3h"]
LIFT = highlift.load(pumps=HALL, nominal=NOMINAL)
ON = changes.Changes({world.WATER: 1, world.LIFT: 1})
OFF = changes.Changes({world.WATER: 1})
JULY, JANUARY = datetime(2027, 7, 12), datetime(2027, 1, 4)
GROUND, DEPTH = NET.nodes[NET.store]["ground_m"], NET.depth
LEVELS = (0, .2, .4, .6, .8, 1)


def surface(level):
    return GROUND + DEPTH * level


def flat_out(level, caps, lift=LIFT):
    pumps = dict(zip(HALL, caps))
    h = lift.solve(surface(level), 1e6, pumps)
    return h, sum(lift.most(p, c, h) for p, c in pumps.items())


def run(out=(), hours=168, start=JULY, seed=1, dated=ON, step=5, **kw):
    return world.run(seed=seed, start=start, hours=hours, step_min=step, faults=False, dated=dated, forced={p: (0, hours) for p in out}, **kw)


def flows(res, pumps):
    return sum(res.arrays()[(p, "flow_m3h")] for p in pumps)


def test_the_design_rule():
    """Nominal flow each when the three duty pumps run and the store stands at 60 %."""
    assert flat_out(0.6, [1, 1, 1])[1] == pytest.approx(3 * NOMINAL, rel=0.002)


@pytest.mark.parametrize("n", (1, 2, 3))
def test_2_fuller_means_less(n):
    q = [flat_out(level, [1] * n)[1] for level in LEVELS]
    print(n, "pumps:", [round(x) for x in q])
    assert all(b < a for a, b in zip(q, q[1:]))


def epanet(tmp, level, caps):
    """The same lift as EPANET solves it: a source, the pumps beside each other, the pipe, the store."""
    pipe = {r["what"]: r for r in water._rows(plant.package.at().plant / highlift.FILE, highlift.FIELDS, highlift.FILE)}["pipe"]
    L = ["[JUNCTIONS]", "J 0 0", "[RESERVOIRS]", f"S {pipe['from_m']}", f"T {surface(level)}", "[PIPES]",
         f"P J T {pipe['length_m']} {pipe['diameter_mm']} {pipe['roughness']} 0 Open", "[PUMPS]"]
    curves = ["[CURVES]"]
    for i, c in enumerate(caps):
        head = LIFT.heads[HALL[i]]
        L.append(f"U{i} S J HEAD C{i}")
        curves += [f"C{i} {q} {h}" for q, h in ((0, head * 4 / 3), (NOMINAL * c, head), (2 * NOMINAL * c, 0))]
    (tmp / "n.inp").write_text("\n".join(L + curves + ["[OPTIONS]", "UNITS CMH", "HEADLOSS H-W", "ACCURACY 1e-6", "[TIMES]", "DURATION 0", "[END]"]) + "\n")
    e = ENepanet(str(tmp / "n.inp"), str(tmp / "n.rpt"), str(tmp / "n.bin"))
    e.ENopen()
    e.ENopenH()
    e.ENinitH(10)
    e.ENlib.EN_runH(e._project, ctypes.byref(ctypes.c_long()))
    total = e.ENgetlinkvalue(e.ENgetlinkindex("P"), water.FLOW)
    e.ENcloseH()
    e.ENclose()
    return total


@pytest.mark.parametrize("caps", [[c] * n for n in (1, 2, 3) for c in (1, .8, .6)] + [[1, .8, .6]])
def test_3_it_agrees_with_epanet(tmp_path, caps):
    for level in LEVELS:
        assert flat_out(level, caps)[1] == pytest.approx(epanet(tmp_path, level, caps), rel=0.005), level


@pytest.mark.parametrize("seed", (1, 2, 3))
def test_4_a_quiet_week_stays_quiet(seed):
    for start in (JANUARY, JULY):
        new, old = (run(seed=seed, start=start, dated=d).kpis()["delivered_fraction"] for d in (ON, OFF))
        assert abs(new - old) <= 0.0001, (start, new, old)


def test_5_harder_work_shows():
    for q in (50, 250, 500):
        load = [LIFT.load(HALL[0], q, LIFT.head(surface(level), 3 * q)) for level in LEVELS]
        assert all(b > a for a, b in zip(load, load[1:])), (q, load)
    most = max(LIFT.load(HALL[0], LIFT.most(HALL[0], 1, h), h) for h in np.linspace(0, 4 / 3 * LIFT.heads[HALL[0]], 2000))
    assert 1 < most < 1.03


def test_6_raw_water_pumps_do_not_notice():
    res = run(RAW[:2], hours=72)
    level = res.arrays()[(PLANT.site, "storage_pct")]
    assert level.max() - level.min() > 20
    assert np.allclose(flows(res, RAW[2:]), PLANT.types["raw water pump"]["nominal_m3h"])


def test_8_dry_and_full_are_safe():
    for level in (0, 1):
        h = LIFT.solve(surface(level), 0.0, {})
        assert h == pytest.approx(LIFT.head(surface(level), 0.0)) == LIFT.solve(surface(level), 1000.0, {})
    res = run(HALL, hours=72)
    a = res.arrays()
    assert flows(res, HALL).max() == 0 and a[(PLANT.site, "storage_pct")].min() == 0 and world.check_run(res) == []
    high = highlift.HighLift(dict(LIFT.heads), NOMINAL, -100, 1800, 600, 120)
    res = run(hours=48, lift=high)
    assert flows(res, HALL).max() == 0 and not any(res.arrays()[(p, "running")].any() for p in HALL) and world.check_run(res) == []


def test_9_step_length_does_not_matter():
    low = [run(HALL[:2], hours=336, step=s).arrays()[(PLANT.site, "storage_pct")].min() for s in (5, 15, 60)]
    print("lowest level, %:", [round(float(x), 2) for x in low])
    assert max(low) - min(low) <= 1


def rows():
    return (plant.package.at().plant / highlift.FILE).read_text()


@pytest.mark.parametrize("old,new,why", [
    (None, None, "is missing"), (f"{HALL[1]},40,,,,,invented\n", "", f"no row for {HALL[1]}"), (f"{HALL[1]},40", "NOBODY,40", "NOBODY: no such pump"),
    (f"{HALL[1]},40", f"{HALL[1]},0", f"{HALL[1]}: head_m"), ("pipe,,25,1800", "pipe,,25,-1", "pipe: length_m"), ("600,120", "600,rough", "pipe: roughness"),
    ("pipe,,25", "pipe,,", "pipe: from_m"), (f"{HALL[1]},40", f"{HALL[0]},40", "there twice")])
def test_10_a_bad_file_stops_the_run(tmp_path, old, new, why):
    if old is not None:
        assert old in rows()
        (tmp_path / highlift.FILE).write_text(rows().replace(old, new, 1))
    with pytest.raises(water.NetworkError, match=f"{highlift.FILE}.*{why}"):
        highlift.load(tmp_path, HALL, NOMINAL)


def test_11_fast_enough():
    def fastest(dated):
        took = []
        for _ in range(7):
            began = time.perf_counter()
            run(dated=dated)
            took.append(time.perf_counter() - began)
        return min(took)
    fastest(OFF)
    old, new = fastest(OFF), fastest(ON)
    print(f"a week: {old:.3f} s without, {new:.3f} s with")
    assert new <= 1.10 * old


@pytest.mark.parametrize("out", ((), HALL[:1], HALL[:2], HALL[:3]))
def test_12_flow_and_head_belong_together(monkeypatch, out):
    used, solve = [], highlift.HighLift.solve

    def kept(self, at, want, pumps):
        h = solve(self, at, want, pumps)
        used.append((at, h))
        return h
    monkeypatch.setattr(highlift.HighLift, "solve", kept)
    res = run(out, hours=168)
    total = flows(res, HALL)
    assert len(used) == len(total)
    off = max(abs(LIFT.head(at, q) - h) for (at, h), q in zip(used, total))
    print(len(out), "out: furthest apart", off * 1000, "mm")
    assert off <= 0.001
