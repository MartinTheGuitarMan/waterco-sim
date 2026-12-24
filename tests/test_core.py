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
    return company.Company(facts, CO.crew, CO.spares)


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
    starts = {w for n, w in changes.load().weeks.items() if n.startswith(("core-", "water-"))}
    assert said == [f"2027-W{w:02d}" for w in sorted(starts) if w <= 6]
    assert not HIDDEN.search(json.dumps(reportspush.sim_state(tmp_path, ROOT)))


# step 2: noticing
CAST = core.worklog.load_cast()
TWO = {2: 0.0}


def everyone(observation, reports=1.0):
    """A cast where all see equally well."""
    return {p: dict(CAST.get(p, {}), observation_quality=observation, reports_early=reports) for p in [*CO.crew, "relief operator"]}


def quiet_rounds():
    o = copy.deepcopy(ontology.load())
    o["noticing"]["false_report_per_round"] = 0.0
    return o


def one_defect(mode, seed, found):
    """The same defect with the same seed, found halfway or run to failure. Returns (crew hours, hours out of service)."""
    c = core.alone(seed, 0, starts=TWO, cast=everyone(0.0), onto=quiet_rounds(), co=NO_PM)
    c.limit[:] = 1e9   # no other defect begins
    d = c.plant(seed % len(c.pumps), c.modes.index(mode), 0.0)
    if found:
        t = d["dur"] / 2
        d["rec"]["found_h"], d["repair"] = t, t + 20
    for k in range(int((d["dur"] + 120) * 2)):
        c.step(k / 2, 0.5)
    own = [x for x in c.down if x["defect"] is d["rec"]]
    assert len(own) == 1 and d["rec"]["repair_h"]
    return next(h for _, h, _ in c.hours), own[0]["end"] - own[0]["start"]


@pytest.mark.parametrize("mode", world.FAULTS)
def test_4_early_beats_late(mode):
    early, late = (np.array([one_defect(mode, s, f) for s in range(50)]) for f in (True, False))
    assert (early[:, 0] < late[:, 0]).all() and early[:, 1].mean() < late[:, 1].mean()


def test_2a_nobody_noticing_equals_step_1():
    for s in range(5):
        a, b = core.alone(s, 3 * YEAR), core.alone(s, 3 * YEAR, starts=TWO, cast=everyone(0.0), onto=quiet_rounds())
        keep = ("asset_id", "type", "onset_h", "fail_h", "repair_h", "quality")
        assert [[e.get(k) for k in keep] for e in a.truth] == [[e.get(k) for k in keep] for e in b.truth]
        assert a.hours == b.hours


def test_2b_better_observers_find_more_and_earlier():
    share, sev = {}, {}
    for o in (0.4, 0.9):
        runs = [core.alone(s, 3 * YEAR, starts=TWO, cast=everyone(o)) for s in range(10)]
        found = [x["severity"] for c in runs for x in c.sights if x["what"] == "reported"]
        share[o], sev[o] = len(found) / sum(len(c.truth) for c in runs), np.mean(found)
    assert share[0.9] > share[0.4] and sev[0.9] < sev[0.4]
    c = core.alone(1, 0, starts=TWO)
    for m in c.modes:
        p = [c.chance(m, x / 20, 0.7) for x in range(21)]
        assert p == sorted(p) and p[0] == 0 and p[-1] > 0


def test_2c_false_missed_and_quiet_are_all_on_record():
    runs = [core.alone(s, 3 * YEAR, starts=TWO) for s in range(5)]
    n = sum(len(c.rounds) for c in runs)
    tries = 0.02 * n
    false = sum(x["what"] == "false" for c in runs for x in c.sights)
    busy = 0.25   # a false report about a pump that really has a defect is not false; that share is taken off the lower bound
    assert tries * (1 - busy) - 3 * tries ** 0.5 <= false <= tries + 3 * tries ** 0.5
    for what in ("missed", "kept quiet", "reported", "false"):
        some = [x for c in runs for x in c.sights if x["what"] == what]
        assert some and all(x["person"] and x["asset_id"] and x["t"] >= 0 for x in some)
    c = runs[0]
    assert all(k["who"] in CO.names(0, "tech") for k in c.checks if k["who"])


def test_2d_only_what_is_there_to_see():
    c = core.alone(3, 5 * YEAR, starts=TWO)
    ops = set(CO.names(0, "operator")) | {"relief operator"}
    jobs = {}
    for p in c.pms:
        jobs.setdefault((p["who"], p["asset_id"].rsplit("-", 1)[0]), []).append(p["work_h"])
    for e in c.truth:
        if e.get("who"):
            jobs.setdefault((e["who"], e["asset_id"].rsplit("-", 1)[0]), []).append(e["repair_h"])
    for k in c.checks:
        jobs.setdefault((k["who"], k["asset_id"].rsplit("-", 1)[0]), []).append(k["work_h"])
    seen_station = 0
    for x in c.sights:
        if x["person"] in ops:
            assert x["asset_id"].startswith("WC1-PL-") and x["type"] != "winding"
        else:
            assert any(0 <= x["t"] - h <= 24 for h in jobs[x["person"], x["asset_id"].rsplit("-", 1)[0]])
            seen_station += x["asset_id"].startswith("WC1-NW-")
    assert seen_station


def test_14_a_sign_nobody_can_see_is_refused():
    for sign, why in ((None, "has no sign"), ({"text": "x", "per_visit": 0.1, "seen_by": ["cat"]}, "nobody can see")):
        o = ontology.load()
        o["modes"]["seal"]["sign"] = sign
        assert any(why in b for b in ontology.check(o))


def test_16_the_log_holds_only_what_somebody_did():
    res = run(30, step_min=60, record_every=24)
    rows, sides = core.worklog.build_log(res, CAST, 11)
    assert core.worklog.validate_timing(sides) == []
    ends = {(e["asset_id"], e["repair_h"]) for e in res.truth} | {(p["asset_id"], p["work_h"]) for p in res.pms} | {(c["asset_id"], c["work_h"]) for c in res.checks}
    first = res.core_from
    assert all((r["asset_id"], s["work_h"]) in ends for r, s in zip(rows, sides) if s["work_h"] >= first)
    assert any(s["kind"] == "check" for s in sides) or not res.checks
