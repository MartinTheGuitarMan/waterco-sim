"""Which pump runs is WaterCo's choice (decisions/2026-12-23-pump-control-and-starts-acceptance.md)."""
import numpy as np
import pytest

from wpc import assets, company, world

from . import where

from .test_company import firm as files
from .test_core import firm


def ran(**kw):
    res = world.run(seed=11, step_min=30, faults=False, **kw)
    return {a: np.array(v).sum() for (a, tag), v in res.series.items() if tag == "running" and "-NW-BS" in a}


def test_p2_todays_rule_leaves_the_standby_pumps_still():
    standby = [a for a in ran() if next(r for r in assets.build() if r["asset_id"] == a)["duty"] == "standby"]
    got = ran()
    assert standby and all(got[a] == 0 for a in standby)


def test_p3_a_planned_swap_gives_all_a_turn():
    assert all(v > 0 for v in ran(hours=168 * 8, co=firm(("days between pump swaps", 7, 1))).values())


def test_the_rule_can_change_from_a_week():
    a, b = (ran(hours=168 * 4, co=c) for c in (firm(), firm(("days between pump swaps", 7, 3))))
    assert a != b
    a, b = (ran(hours=168 * 2, co=c) for c in (firm(), firm(("days between pump swaps", 7, 3))))
    assert a == b


def test_p4_an_unknown_rule_is_refused(tmp_path):
    root = files(tmp_path)
    p = root / where.FACTS
    p.write_text(p.read_text().replace("running first; fewest hours", "whoever shouts loudest"))
    with pytest.raises(company.CompanyError, match="which pump runs"):
        company.load(root)
