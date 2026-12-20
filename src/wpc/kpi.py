"""MTTR, MTBF and maintenance cost, each from the log and from the truth. Invented prices and hours.

Acceptance: decisions/2026-12-20-kpi-acceptance.md. The gap between the two columns is the cost of bad data.
"""
from . import worklog

RATE = 650.0  # SEK per labour hour
LABOUR_H = {"bearing": 6.0, "seal": 4.0, "winding": 10.0, "blockage": 2.0, "pm": 1.5}
LOG_LABOUR_H = 4.0  # the log has no labour time, so the company books a flat figure per job
SPARES = {"bearing set": 4500.0, "seal kit": 2800.0, "motor": 38000.0, "none": 0.0, "grease": 150.0}


def _span(res, lo, hi):
    hi = res.t[-1] if hi is None else hi
    return lo, hi


def check_inputs(res, rows, sides):
    bad = []
    for e in res.truth:
        if e["repair_h"] is not None and e["fail_h"] is not None and e["repair_h"] < e["fail_h"]:
            bad.append(f"{e['asset_id']}: repair before the trip")
    for r, s in zip(rows, sides):
        if s["kind"] == "corrective":
            ev = res.truth[s["event_idx"]] if 0 <= s["event_idx"] < len(res.truth) else None
            if ev is None or ev["asset_id"] != r["asset_id"]:
                bad.append(f"{r['entry_id']}: log entry for an asset with no such failure")
    return bad


def jobs(res, rows, sides, lo, hi):
    out = []
    for r, s in zip(rows, sides):
        if lo <= s["work_h"] < hi:
            out.append((r, s, res.truth[s["event_idx"]] if s["kind"] == "corrective" else None))
    return out


def compute(res, rows, sides, lo=0.0, hi=None):
    """KPIs for the window [lo, hi) in sim hours, from the truth and from the log."""
    lo, hi = _span(res, lo, hi)
    js = jobs(res, rows, sides, lo, hi)
    n_assets = len({a for a, tag in res.series if a != "WC1" and tag == "running"})
    corr = [(r, s, e) for r, s, e in js if s["kind"] == "corrective"]
    failures = len(corr)
    mtbf = (n_assets * (hi - lo) / failures) if failures else None
    per = {}
    for r, s, e in corr:
        per.setdefault(r["asset_id"], []).append(s["work_h"])
    per_asset = {a: (hi - lo) / len(v) for a, v in per.items() if len(v) >= 2}
    trips = [(s, e) for r, s, e in corr if e["fail_h"] is not None]
    mttr_t = sum(e["repair_h"] - e["fail_h"] for s, e in trips) / len(trips) if trips else None
    mttr_l = sum(s["logged_h"] - e["fail_h"] for s, e in trips) / len(trips) if trips else None
    lab_t = sum(LABOUR_H[s["true_cause"]] * RATE for r, s, e in js)
    lab_l = len(js) * LOG_LABOUR_H * RATE
    sp_t = sum(SPARES[worklog.KNOW[s["true_cause"]]["spares"]] for r, s, e in js)
    sp_l = sum(SPARES.get(r["spares"], 0.0) for r, s, e in js)
    sp_missing = sum(SPARES[worklog.KNOW[s["true_cause"]]["spares"]] for r, s, e in js if not r["spares"])
    sp_wrong = sum(SPARES.get(r["spares"], 0.0) - SPARES[worklog.KNOW[s["true_cause"]]["spares"]] for r, s, e in js if r["spares"])
    return dict(window=(lo, hi), jobs=len(js), failures=failures, assets=n_assets, mtbf_h=mtbf, mtbf_asset_h=per_asset,
                trips=len(trips), mttr_truth_h=mttr_t, mttr_log_h=mttr_l, labour_truth=lab_t, labour_log=lab_l, spares_truth=sp_t, spares_log=sp_l, spares_missing=sp_missing, spares_wrong=sp_wrong,
                cost_truth=lab_t + sp_t, cost_log=lab_l + sp_l,
                spares_recorded=(sum(1 for r, s, e in js if r["spares"]) / len(js)) if js else None)


def table(k):
    f = lambda v, u="": "n/a" if v is None else f"{v:,.1f}{u}"
    return "\n".join([
        "| KPI | From the truth | From the log |", "|---|---|---|",
        f"| MTBF, fleet (hours) | {f(k['mtbf_h'])} | {f(k['mtbf_h'])} |",
        f"| MTTR (hours) | {f(k['mttr_truth_h'])} | {f(k['mttr_log_h'])} |",
        f"| Labour cost (SEK) | {f(k['labour_truth'])} | {f(k['labour_log'])} |",
        f"| Spares cost (SEK) | {f(k['spares_truth'])} | {f(k['spares_log'])} |",
        f"| of which spares missing / wrong (SEK) | - | {f(k['spares_missing'])} missing, {f(k['spares_wrong'])} wrong |",
        f"| Maintenance cost, total (SEK) | {f(k['cost_truth'])} | {f(k['cost_log'])} |",
        f"\n{k['jobs']} jobs, {k['failures']} failures, {k['trips']} trips; spares recorded on "
        f"{'n/a' if k['spares_recorded'] is None else format(100 * k['spares_recorded'], '.0f') + ' %'} of jobs."])
