"""Matrix core step 4: parts and waiting (decisions/matrix-core-step-4-acceptance.md)."""
import json
from datetime import timedelta
from pathlib import Path

import numpy as np
import pytest

from wpc import company, core, nightrun, ontology, report, reportspush

from .test_company import firm as files
from .test_core import CO, YEAR, failures, run

ROOT = Path(__file__).resolve().parent.parent
FOUR = {2: 0.0, 3: 0.0, 4: 0.0}


def shelf(**keep):
    """The company with other levels: shelf(motor=0)."""
    levels = {p: dict(ws) for p, ws in CO.spares.items()}
    levels.update({k.replace("_", " "): {1: v} for k, v in keep.items()})
    return company.Company(CO.facts, CO.crew, levels)


def alone(seed, days, starts=FOUR, **kw):
    return core.alone(seed, days, step_h=1.0, starts=starts, **kw)


def pump_days_down(c, days):
    out = sum(min(x["end"], 24 * days) - x["start"] for x in c.down)
    still = sum(24 * days - d["rec"]["fail_h"] for d in c.open if d["rec"]["fail_h"] is not None)
    return (out + still) / 24


def test_6_a_missing_motor_costs_downtime_not_failures():
    one, none = ([alone(s, 5 * YEAR, co=shelf(motor=n)) for s in range(10)] for n in (1, 0))
    down = [np.mean([pump_days_down(c, 5 * YEAR) for c in cs]) for cs in (one, none)]
    fails = [np.mean([failures(c) for c in cs]) for cs in (one, none)]
    assert down[1] >= 1.5 * down[0]
    assert abs(fails[1] / fails[0] - 1) <= 0.05


def test_4a_a_full_store_equals_step_3():
    lots = shelf(bearing_set=99, seal_kit=99, motor=99)
    keep = ("asset_id", "type", "onset_h", "fail_h", "repair_h", "quality", "who")
    for s in range(3):
        a, b = alone(s, 2 * YEAR, starts={2: 0.0, 3: 0.0}), alone(s, 2 * YEAR, co=lots)
        assert [[e.get(k) for k in keep] for e in a.truth] == [[e.get(k) for k in keep] for e in b.truth]


def test_4b_parts_add_up_at_every_moment(monkeypatch):
    real, seen = core.Core.step, []

    def step(self, t, dt):
        real(self, t, dt)
        for part, n in self.shelf.items():
            short = sum(1 for x in self.jobs if x.get("part") == part and x["got_part"] is None)
            coming = sum(1 for o in self.orders if o["part"] == part)
            assert n >= 0 and n + coming - short == self.co.keep(part, t), (t, part)
            seen.append(short)
    monkeypatch.setattr(core.Core, "step", step)
    c = alone(2, 3 * YEAR)
    assert max(seen) > 0
    need = [x for x in c.finished if ontology.load()["jobs"].get({"bearing": "bearing repair", "seal": "seal repair", "winding": "motor swap"}.get(x["kind"]), {}).get("part")]
    assert need and all(x["got_part"] is not None and x["got_part"] <= x["stints"][0][1] for x in need)


def test_4c_the_company_sees_the_promise_only(tmp_path):
    c = alone(4, 3 * YEAR)
    late = np.mean([o["arrives"] > o["promised"] for o in c.delivered])
    assert 0 < late < 1
    co_files = files(tmp_path / "r")
    p = co_files / company.SPARES_FILE
    p.write_text(p.read_text().replace("bearing set,2", "bearing set,0").replace("seal kit,3", "seal kit,0").replace("motor,1", "motor,0"))
    shown = 0
    for n in range(16):
        nightrun.run_night(co_files, tmp_path / "o", f"n{n}", free=lambda: 0.9)
        text = sorted((tmp_path / "o/reports/weekly").glob("*.md"))[-1].read_text()
        assert ("## Waiting for parts" in text) == (n >= 3)
        shown += text.count("the supplier promised")
    assert shown
    res = run(16, co=company.load(co_files))
    iso = lambda h: (res.start + timedelta(hours=h)).isoformat(timespec="minutes")
    everything = "\n".join(q.read_text() for q in (tmp_path / "o/reports").rglob("*") if q.is_file()) + json.dumps(reportspush.sim_state(tmp_path / "o", ROOT))
    orders = res.core.orders + res.core.delivered
    assert orders and not any(iso(o["arrives"]) in everything for o in orders) and "arrives" not in everything
    f = report.facts(res, [], [], 15)
    assert all(due is None or due in {o["promised"] for o in orders} for _, _, due in f["parts"])


def test_4d_a_new_level_applies_from_its_week(tmp_path):
    more = company.load(files(tmp_path))
    levels = {**more.spares, "seal kit": {1: 3, 10: 8}}
    a, b = alone(5, 200), alone(5, 200, co=company.Company(more.facts, more.crew, levels, more.paired, more.entries))
    before = lambda c: [(o["part"], o["ordered"]) for o in sorted(c.orders + c.delivered, key=lambda o: o["ordered"]) if o["ordered"] < 168 * 9]
    assert before(a) == before(b)
    assert sum(o["part"] == "seal kit" and 168 * 9 <= o["ordered"] < 168 * 9 + 1 for o in b.orders + b.delivered) >= 5
    assert company.rewrites(more.table(), company.Company(more.facts, more.crew, levels, more.paired, more.entries).table(), 9) == []
    assert "spares seal kit would change in week 10" in company.rewrites(more.table(), company.Company(more.facts, more.crew, levels, more.paired, more.entries).table(), 10)[0]


def test_14_parts_need_their_links(tmp_path):
    o = ontology.load()
    o["jobs"]["seal repair"]["part"] = "chewing gum"
    del o["parts"]["motor"]["lead_days"]
    assert {"job 'seal repair': unknown part 'chewing gum'", "part 'motor' has no lead_days"} <= set(ontology.check(o))
    root = files(tmp_path)
    p = root / company.SPARES_FILE
    p.write_text(p.read_text().replace("motor,1,1,the workshop spare\n", ""))
    with pytest.raises(company.CompanyError, match="no level for motor"):
        core.alone(1, 1, co=company.load(root))
    p.write_text(p.read_text() + "motor,some,1,\n")
    with pytest.raises(company.CompanyError, match="must be a whole number"):
        company.load(root)
