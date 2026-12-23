"""Wear from starts (decisions/2026-12-23-pump-control-and-starts-acceptance.md)."""
import numpy as np

from wpc import changes, core, ontology, world

from .test_core import YEAR

ALL = {2: 0.0, 3: 0.0, 4: 0.0, 5: 0.0, "starts": 0.0}


def begun(modes, seed, per_day):
    c = core.alone(seed, 3 * YEAR, starts={"starts": 0.0}, starts_per_day=per_day)
    return sum(e["type"] in modes for e in c.truth)


def test_s1_starts_wear_what_counts_them():
    often, never = ({m: np.array([begun((m,), s, n) for s in range(10)]) for m in ("seal", "winding", "blockage")} for n in (10, 0))
    both = lambda x: x["seal"] + x["winding"]
    assert (both(often) > both(never)).sum() >= 9
    assert often["seal"].sum() > never["seal"].sum() and often["winding"].sum() > never["winding"].sum()
    assert abs(often["blockage"].sum() / never["blockage"].sum() - 1) <= 0.10


def test_s2_weights_at_zero_equal_hours_alone():
    o = ontology.load()
    for d in o["modes"].values():
        d["hours_per_start"] = 0.0
    plain = {k: v for k, v in ALL.items() if k != "starts"}
    for s in range(3):
        a = core.alone(s, 2 * YEAR, step_h=1.0, starts=plain, starts_per_day=10)
        b = core.alone(s, 2 * YEAR, step_h=1.0, starts=ALL, onto=o, starts_per_day=10)
        assert [(e["asset_id"], e["type"], e["onset_h"], e["repair_h"]) for e in a.truth] == [(e["asset_id"], e["type"], e["onset_h"], e["repair_h"]) for e in b.truth]


def test_s3_the_core_counts_the_starts_that_were_made():
    dated = changes.load()
    res = world.run(seed=11, hours=168 * 6, step_min=30, dated=dated)
    first = int(core.start_h(dated, "starts") * 2)
    seen = 0
    for (_, tag), v in res.series.items():
        if tag == "running":
            v = np.array(v)
            seen += ((v[1:] > 0) & (v[:-1] == 0))[first - 1:-1].sum()   # the core sees a start one step later
    # starts made in the step before the core begins belong to the old weeks
    before = sum(((np.array(v)[1:] > 0) & (np.array(v)[:-1] == 0))[first - 2] for (_, tag), v in res.series.items() if tag == "running")
    assert res.core.starts_counted > 100
    assert abs(res.core.starts_counted - seen) <= before + 0


def test_s5_a_mode_without_a_start_weight_is_refused():
    o = ontology.load()
    del o["modes"]["seal"]["hours_per_start"]
    assert "mode 'seal': hours_per_start is missing" in ontology.check(o)
