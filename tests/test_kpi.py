import copy
import random
import statistics

from wpc import kpi, report, reportspush, world, worklog

from .test_mttr import firm

CAST = worklog.load_cast()


def run(seed=2, hours=24 * 120, cast=CAST, copilot=None, accept_all=False, co=None):
    res = world.run(seed=seed, hours=hours, step_min=60, record_every=24, co=co)
    rows, sides = worklog.build_log(res, cast, seed, copilot, accept_all)
    return res, rows, sides


def test_truth_matches_hand_calculation():
    res, rows, sides = run()
    k = kpi.compute(res, rows, sides)
    done = [e for e in res.truth if e["repair_h"] is not None and e["repair_h"] <= res.t[-1]]
    trips = [e for e in done if e["fail_h"] is not None]
    assert k["failures"] == len(done) and k["trips"] == len(trips) > 0
    assert abs(k["mttr_truth_h"] - statistics.mean(e["repair_h"] - e["fail_h"] for e in trips)) < 1e-9
    assert abs(k["mtbf_h"] - k["assets"] * res.t[-1] / len(done)) < 1e-6


LOG_KEYS = ("jobs_log", "failures_log", "mtbf_log_h", "labour_log", "spares_log", "cost_log", "spares_recorded")


def published(k):
    return reportspush.public_text("reports/kpi/x.md", "# KPIs\n\n" + kpi.table(k))


def test_log_figures_never_read_the_truth():  # 8
    res, rows, sides = run()
    k = kpi.compute(res, rows, sides, 0, 24 * 60)
    res2, rows2, sides2 = copy.deepcopy((res, rows, sides))
    for e in res2.truth:
        e["type"] = "winding"
        for f in ("onset_h", "repair_h", "dur_h"):   # not fail_h: the company sees its alarms (amendment 4)
            e[f] = e[f] * 0.9 + 3 if e[f] is not None else None
    for r, s in zip(rows2, sides2):
        r["_onset_h"] = -1.0
        s.update(work_h=s["work_h"] * 0.9, onset_h=0.0, logged_h=0.0, invented=True, cause_true=None,
                 true_cause="winding" if s["kind"] == "corrective" else "pm")
    k2 = kpi.compute(res2, rows2, sides2, 0, 24 * 60)
    assert k["failures_log"] > 0 and all(k[x] == k2[x] for x in LOG_KEYS)
    assert published(k) == published(k2)
    assert k["mttr_truth_h"] != k2["mttr_truth_h"] and k["cost_truth"] != k2["cost_truth"]


def test_log_figures_count_the_entries_the_shift_report_lists():  # 9
    res, rows, sides = run()
    for week in range(12):
        lo, hi = 168.0 * week, 168.0 * (week + 1)
        assert kpi.compute(res, rows, sides, lo, hi)["jobs_log"] == len(report.facts(res, rows, sides, week)["logged"])


def test_log_mttr_is_not_measurable_without_the_column(tmp_path):  # 10
    res, rows, sides = run(co=firm(tmp_path))
    k = kpi.compute(res, rows, sides)
    assert k["trips"] > 0 and "mttr_log_h" not in k
    assert f"| MTTR (hours) | {kpi.NO_MTTR} |" in published(k)


def test_none_not_errors():
    res = world.run(seed=1, hours=24 * 10, step_min=60, record_every=24, faults=False)
    rows, sides = worklog.build_log(res, CAST, 1)
    k = kpi.compute(res, rows, sides)
    assert k["mtbf_h"] is None and k["mttr_truth_h"] is None and k["mtbf_log_h"] is None
    res, rows, sides = run()
    k = kpi.compute(res, rows, sides)
    assert all(v is not None for v in k["mtbf_asset_h"].values())
    counts = {}
    for s in sides:
        if s["kind"] == "corrective":
            counts[s["asset_id"]] = counts.get(s["asset_id"], 0) + 1
    assert set(k["mtbf_asset_h"]) == {a for a, n in counts.items() if n >= 2}


def test_cost_gap_and_copilot_narrows_it():
    res, rows, sides = run(hours=24 * 240)
    base = kpi.compute(res, rows, sides)
    assert base["spares_missing"] > 0
    assert abs(base["spares_log"] - (base["spares_truth"] - base["spares_missing"] + base["spares_wrong"])) < 1e-6
    assert base["cost_log"] == base["labour_log"] + base["spares_log"]
    res2, rows2, sides2 = run(hours=24 * 240, copilot=worklog.Copilot(0.0, 3), accept_all=True)
    helped = kpi.compute(res2, rows2, sides2)
    assert helped["spares_recorded"] > base["spares_recorded"]
    assert helped["spares_missing"] == 0 < base["spares_missing"]
    perfect = copy.deepcopy(CAST)
    for p in perfect.values():
        p["log_quality"] = 1.0
    res3, rows3, sides3 = run(hours=24 * 240, cast=perfect)
    k3 = kpi.compute(res3, rows3, sides3)
    assert k3["spares_recorded"] == 1.0


def test_window_and_determinism():
    res, rows, sides = run()
    a = kpi.compute(res, rows, sides, 0, 24 * 60)
    b = kpi.compute(res, rows, sides, 0, 24 * 60)
    assert a == b
    c = kpi.compute(res, rows, sides, 24 * 60, 24 * 119)
    full = kpi.compute(res, rows, sides, 0, 24 * 119)
    assert a["jobs"] + c["jobs"] == full["jobs"]
    assert a["jobs"] != full["jobs"]


def test_planted_bad_inputs_are_caught():
    res, rows, sides = run()
    assert kpi.check_inputs(res, rows, sides) == []
    bad = copy.deepcopy(res)
    e = next(e for e in bad.truth if e["fail_h"] is not None and e["repair_h"] is not None)
    e["repair_h"] = e["fail_h"] - 5
    assert any("before the trip" in p for p in kpi.check_inputs(bad, rows, sides))
    rows2 = copy.deepcopy(rows)
    i = next(i for i, s in enumerate(sides) if s["kind"] == "corrective" and s["asset_id"] == rows[i]["asset_id"])
    rows2[i]["asset_id"] = "WC1-PL-IN-RWP03" if rows2[i]["asset_id"] != "WC1-PL-IN-RWP03" else "WC1-PL-IN-RWP02"
    assert any("no such failure" in p for p in kpi.check_inputs(res, rows2, sides))
