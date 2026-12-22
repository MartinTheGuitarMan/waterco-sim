"""Matrix core (decisions/matrix-core-step-*-acceptance.md). Numbers follow the design's section 4."""
import copy
import json
import re
from pathlib import Path

import numpy as np
import pytest

from wpc import changes, company, core, nightrun, oncall, ontology, world

ROOT = Path(__file__).resolve().parent.parent
YEAR = 365
CO = company.load()


def firm(*changes_):
    """The company with some facts changed: (fact, value, from_week)."""
    facts = copy.deepcopy(CO.facts)
    for name, value, week in changes_:
        facts[name] = {w: v for w, v in facts[name].items() if w < week} | {week: str(value)}
    return company.Company(facts, CO.crew)


NO_PM = firm(("PM interval (days)", 0, 1))


def failures(c, lo=0, hi=1e9):
    return sum(1 for e in c.truth if lo <= (e["onset_h"] + e["dur_h"]) / 24 < hi)


def hours(c, lo, hi):
    return sum(h for t, h, _ in c.hours if lo <= t / 24 < hi)


def test_1_pm_matters():
    pairs = [(failures(core.alone(s, 5 * YEAR)), failures(core.alone(s, 5 * YEAR, co=NO_PM))) for s in range(10)]
    a, b = np.array(pairs).T
    assert b.mean() >= 1.2 * a.mean() and (b > a).sum() >= 9


def test_2_the_slow_slide():
    cut = firm(("PM interval (days)", 0, 105))   # after two years
    d0 = 104 * 7
    quarter, late = [], []
    for s in range(20):
        keep, less = core.alone(s, d0 + 5 * YEAR), core.alone(s, d0 + 5 * YEAR, co=cut)
        quarter.append(hours(keep, d0, d0 + 91) - hours(less, d0, d0 + 91))
        late.append((hours(keep, d0 + 3 * YEAR, d0 + 5 * YEAR) - hours(less, d0 + 3 * YEAR, d0 + 5 * YEAR)) / 2)
    q, se = np.mean(quarter), np.std(quarter, ddof=1) / 20 ** 0.5
    assert q > 2 * se
    assert np.mean(late) <= 4 * q / 5


def plain(**modes):
    """An ontology where no job has any effect and standing counts as running."""
    o = copy.deepcopy(ontology.load())
    o["work"] = {"standing_day_counts": 1.0, "done_badly": 0.0, "plants_a_defect": {"good": 0.0, "poor": 0.0}}
    for j in o["jobs"].values():
        j["age_left"] = {"good": 1.0, "poor": 1.0}
    for m, new in modes.items():
        o["modes"][m].update(new)
    return o


def test_7_the_limit_is_todays_constant_rate():
    o = plain(**{m: dict(shape=1.0, life_days=365 / f["rate"]) for m, f in world.FAULTS.items()})
    n = exposed = 0
    for s in range(20):
        c = core.alone(s, 5 * YEAR, onto=o)
        n, exposed = n + len(c.truth), exposed + c.exposed
    today = sum(f["rate"] for f in world.FAULTS.values())
    assert abs(n / exposed / today - 1) < 0.05


def test_8_agrees_with_an_independent_package():
    sv = pytest.importorskip("surpyval")   # comes with repyability; not a dependency
    o = plain(bearing=dict(develops_days=[0, 0]))
    o["jobs"]["bearing repair"]["age_left"] = {"good": 0.4, "poor": 0.4}
    for t in o["pump_types"].values():
        t["modes"] = ["bearing"]
    mine = np.mean([failures(core.alone(s, 1500, co=NO_PM, onto=o, step_h=6.0, fresh=True, repair_delay=lambda a, m, t, b: 0.0)) / 34 for s in range(40)])
    model = sv.GeneralizedRenewal.from_params([300.0, 2.5], 0.4, kijima="ii", dist=sv.Weibull)
    np.random.seed(1)
    theirs = float(np.ravel(model.mcf(np.array([1500.0]), items=4000))[0])
    assert abs(mine / theirs - 1) < 0.03, (mine, theirs)


def run(weeks, co=None, seed=11, **kw):
    dated = changes.load()
    return world.run(seed=seed, start=nightrun.START, hours=168 * weeks, repair_delay=oncall.OnCall(seed, dated=dated, co=co), co=co, dated=dated, **kw)


def test_9_the_past_does_not_depend_on_the_core():
    old = world.run(seed=11, start=nightrun.START, hours=168 * 3, repair_delay=oncall.OnCall(11))
    new, longer = run(3), run(6)
    assert old.truth == new.truth and all(old.series[k] == new.series[k] for k in old.series)
    assert all(longer.series[k][:len(v)] == v for k, v in old.series.items())
    assert world.check_run(longer) == []


def test_the_pm_interval_is_the_companys():
    a, b = run(26, step_min=60, record_every=24), run(26, co=firm(("PM interval (days)", 20, 5)), step_min=60, record_every=24)
    assert len(b.pms) > 2 * len(a.pms) and a.truth != b.truth
    first = 168 * 4
    assert [e for e in a.truth if e["onset_h"] < first][:3] == [e for e in b.truth if e["onset_h"] < first][:3]


@pytest.mark.parametrize("path,value,why", [
    (("modes", "seal", "repaired_by"), "magic", "no job 'magic'"), (("modes", "seal", "shape"), None, "shape is missing"),
    (("pump_types", "blower", "modes"), ["rust"], "unknown failure mode 'rust'"), (("jobs", "PM", "renews"), ["rust"], "unknown failure mode 'rust'"),
    (("jobs", "PM", "hours"), None, "hours is missing"), (("pump_types", "blower"), None, "'blower' is not in the ontology")])
def test_14_a_missing_link_is_refused(tmp_path, path, value, why):
    o = ontology.load()
    at = o
    for k in path[:-1]:
        at = at[k]
    if value is None:
        del at[path[-1]]
    else:
        at[path[-1]] = value
    (tmp_path / "ontology").mkdir()
    (tmp_path / ontology.FILE).write_text(json.dumps(o))
    with pytest.raises(ontology.OntologyError, match=re.escape(why)):
        ontology.load(tmp_path)


HIDDEN = re.compile(r"virtual|\bpoor\b|quality\W+(good|poor)|planted|root cause|hazard|ontology", re.I)


def test_16_no_leaks_and_one_line_about_the_figures(tmp_path):
    from wpc import reportspush
    said = []
    for n in range(6):
        nightrun.run_night(ROOT, tmp_path, f"n{n}", free=lambda: 0.9)
    for p in sorted((tmp_path / "reports").rglob("*.md")):
        text = p.read_text()
        assert not HIDDEN.search(text), p.name
        if p.parent.name == "weekly" and core.NOT_COMPARABLE in text:
            said.append(p.stem)
    starts = {w for n, w in changes.load().weeks.items() if n.startswith("core-")}
    assert said == [f"2027-W{w:02d}" for w in sorted(starts) if w <= 6]
    assert not HIDDEN.search(json.dumps(reportspush.sim_state(tmp_path, ROOT)))
