import copy
import re
import time
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

from wpc import plant, world

HL1, HL2 = "WC1-PL-HL-HLP01", "WC1-PL-HL-HLP02"


def week(**kw):
    return world.run(seed=kw.pop("seed", 1), hours=168, **kw)


def test_demand_year():
    t0 = datetime(2027, 1, 1)
    vals = [(t0 + timedelta(minutes=30 * i)) for i in range(365 * 48)]
    d = np.array([world.demand(x, plant.load().works) for x in vals])
    assert abs(d.mean() - 1000) / 1000 < 0.03
    assert d.max() <= 1500
    months = np.array([x.month for x in vals])
    assert d[months == 7].mean() > d[months == 1].mean()
    hrs = np.array([x.hour for x in vals])
    top = hrs[d > np.percentile(d, 95)]
    assert all((6 <= h <= 10) or (17 <= h <= 21) for h in set(top))


def test_supply_without_faults():
    r = week(faults=False)
    assert 1 - r.kpis()["short_steps"] / r.kpis()["steps"] >= 0.999
    s = r.arrays()[("WC1", "storage_pct")]
    assert 15 <= s.min() and s.max() <= 98


def test_n_plus_one_and_honest_shortfall():
    one = week(faults=False, forced={HL1: (0, 168)})
    assert one.kpis()["short_steps"] == 0
    peak = datetime(2027, 7, 12)
    two = world.run(seed=1, start=peak, hours=168, faults=False, forced={HL1: (0, 168), HL2: (0, 168)})
    assert two.kpis()["short_steps"] > 0
    assert two.kpis()["delivered_fraction"] < 1


PUMP = "WC1-PL-HL-HLP01"


def _sick_and_twin(name):
    """First seed where the only faulty pump (a high-lift pump that runs all week) gets this fault type early."""
    for sd in range(1, 300):
        r = world.run(seed=sd, hours=24 * 80, step_min=60, reactive_repair=False, fault_assets={PUMP})
        e = r.truth[0] if r.truth else None
        if e and e["type"] == name and e["onset_h"] < 24 * 25:
            twin = world.run(seed=sd, hours=24 * 80, step_min=60, faults=False)
            return r, twin, e
    raise AssertionError("no seed found")


def test_wear_shows_in_features():
    for name, tag in (("bearing", "vib_rms_mm_s"), ("winding", "current_a"), ("seal", "temp_c")):
        r, twin, e = _sick_and_twin(name)
        t = np.array(r.t)
        a, b = r.arrays()[(PUMP, tag)], twin.arrays()[(PUMP, tag)]
        run = (r.arrays()[(PUMP, "running")] > 0) & (twin.arrays()[(PUMP, "running")] > 0)
        end = e["fail_h"] if e["fail_h"] else e["onset_h"] + 24 * 12
        m = run & (t >= e["onset_h"]) & (t <= end)
        assert m.sum() > 100, name
        # the ratio to the healthy twin removes the daily load swing and grows with severity
        assert spearmanr(t[m], (a / np.maximum(b, 1e-9))[m]).correlation > 0.9, name
        head = run & (t < e["onset_h"] - 1)
        if head.sum() > 10:
            assert abs(np.mean(a[head]) - np.mean(b[head])) / np.mean(b[head]) < 0.10, name
        late = run & (t > e["onset_h"] + 0.9 * (end - e["onset_h"])) & (t <= end)
        assert late.sum() > 0 and np.mean(a[late]) > 1.05 * np.mean(b[late]), name


def test_seeded_and_truth_order():
    a, b, c = week(seed=3), week(seed=3), week(seed=4)
    assert a.truth == b.truth
    assert all(np.array_equal(a.series[k], b.series[k]) for k in a.series)
    long_a = world.run(seed=3, hours=24 * 120, step_min=60, record_every=24)
    long_c = world.run(seed=4, hours=24 * 120, step_min=60, record_every=24)
    assert long_a.truth != long_c.truth
    for e in long_a.truth:
        assert e["fail_h"] is None or e["fail_h"] > e["onset_h"]
        assert e["repair_h"] is None or e["repair_h"] > (e["fail_h"] or e["onset_h"])


def test_fault_rate():
    weeks = 52
    r = world.run(seed=2, hours=168 * weeks, step_min=60, record_every=168)
    per_week = len(r.truth) / weeks
    assert 2 <= per_week <= 8, per_week


def test_night_run_is_fast():
    t0 = time.time()
    week()
    assert time.time() - t0 < 60


def test_standalone_source():
    src = Path(world.__file__).read_text().lower()
    for word in ("minion", "henchmen", "mcp", "anthropic", "openai"):
        assert word not in src.replace("see decisions", "")


def test_checker_catches_planted_bad_runs():
    good = week()
    assert world.check_run(good) == []
    gap = copy.deepcopy(good)
    del gap.t[10]
    for k in gap.series:
        del gap.series[k][10]
    assert any("gap" in p for p in world.check_run(gap))
    nan = copy.deepcopy(good)
    nan.series[("WC1", "demand_m3h")][5] = float("nan")
    assert any("NaN" in p for p in world.check_run(nan))
    neg = copy.deepcopy(good)
    neg.series[("WC1", "delivered_m3h")][5] = -1.0
    assert any("negative" in p for p in world.check_run(neg))
    lvl = copy.deepcopy(good)
    lvl.series[("WC1", "storage_pct")][5] = 130.0
    assert any("outside" in p for p in world.check_run(lvl))
