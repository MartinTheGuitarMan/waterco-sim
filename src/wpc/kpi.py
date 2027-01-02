"""MTTR, MTBF and maintenance cost, each from the log and from the truth. Invented prices and hours; the prices come with the plant.

Acceptance: decisions/2026-12-20-kpi-acceptance.md. The gap between the two columns is the cost of bad data.
"""
from datetime import datetime

from . import checks, company, ontology, report, worklog

LABOUR_H = {"bearing": 6.0, "seal": 4.0, "winding": 10.0, "blockage": 2.0, "pm": 1.5, "check": 1.0, "stuck": 3.0, "no load": 5.0, "trip": 0.5, checks.JOB: 1.0}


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
            listed = res.company.register(s["logged_h"])
            forced = ev is not None and ev["asset_id"] not in listed and r["asset_id"] in listed   # the machine is not on the register, so they named another
            if ev is None or (ev["asset_id"] != r["asset_id"] and not forced):
                bad.append(f"{r['entry_id']}: log entry for an asset with no such failure")
    return bad


def jobs(res, rows, sides, lo, hi):
    out = []
    for r, s in zip(rows, sides):
        if lo <= s["work_h"] < hi:
            out.append((r, s, res.truth[s["event_idx"]] if s["kind"] == "corrective" else None))
    return out


NO_MTTR = "not measurable from the log yet (one time field)"
NO_STOP = "no stop measured"
PM_FIX = {"PM done", worklog.KNOW["pm"]["fix"]}
NOTHING_FOUND = {"nothing found", worklog.KNOW["check"]["fix"]}


def asset_hours(co, lo, hours):
    """Rotating assets on the company's register times hours, each week with its own number."""
    n = lambda h: sum(1 for r in co.register(h).values() if r["level"] == "asset" and r["rotating"] == "yes")
    parts, h = [], lo
    while h < lo + hours:
        end = min(168.0 * (h // 168 + 1), lo + hours)
        parts.append((n(h), end - h))
        h = end
    counts = {k for k, _ in parts}
    return counts.pop() * hours if len(counts) == 1 else sum(k * x for k, x in parts)


def ordered(row):
    """Is the entry about a check the company ordered? Its own text says so."""
    return row["fix"].startswith(checks.JOB + ": ")


def _logged_h(row, start, field="time"):
    t = row[field]
    return float(t[:-1]) if t.endswith("h") else (datetime.fromisoformat(t) - start).total_seconds() / 3600


def match(rows, start, alarms):
    """Pair job entries with alarms by asset and time, the way a person with both lists would.
    Returns ([(row, alarm hour or None, running again or None)] in the order the entries are dated, alarms nobody has written about)."""
    minute = lambda h: float(f"{int(h * 60 + 1e-6) / 60:.9f}")   # an alarm list shows whole minutes
    free, out = [(a, minute(h)) for a, h in alarms], []
    for r in sorted(rows, key=lambda r: _logged_h(r, start)):
        if r["fix"] in PM_FIX | NOTHING_FOUND or ordered(r):
            continue
        back = _logged_h(r, start, company.RUNNING) if r.get(company.RUNNING) else None
        before = [x for x in free if x[0] == r["asset_id"] and x[1] <= (_logged_h(r, start) if back is None else back)]
        alarm = max(before, key=lambda x: x[1]) if before else None
        if alarm:
            free.remove(alarm)
        out.append((r, alarm and alarm[1], back))
    return out, free


def mttr(rows, start, lo, end, alarms):
    """The company's MTTR for entries dated in [lo, end): the log's text and the alarm list, nothing else."""
    pairs, free = match([r for r in rows if _logged_h(r, start) < end], start, [x for x in alarms if x[1] < end])
    mine = [(alarm, back) for r, alarm, back in pairs if lo <= _logged_h(r, start)]
    took = [back - alarm for alarm, back in mine if None not in (alarm, back)]
    return dict(mttr_log_h=sum(took) / len(took) if took else None, stops_measured=len(took),
                stops_written=sum(alarm is not None for alarm, _ in mine), stops_waiting=len(free),
                never_stopped=sum(alarm is None for alarm, _ in mine))


def from_log(rows, start, lo, hi, hours, co=None, alarms=()):
    """The company's own figures: log rows, the register and the alarms the shift report lists. It is never given the truth.
    A job belongs to the window its entry is dated in; hi=None takes every entry from lo on."""
    co = co or company.load()
    mine = [r for r in rows if lo <= _logged_h(r, start) and (hi is None or _logged_h(r, start) < hi)]
    failures = sum(1 for r in mine if r["fix"] not in PM_FIX and not ordered(r))
    labour = sum(co.fact("hours booked per job", h) * co.fact("labour rate (SEK per hour)", h) for h in (_logged_h(r, start) for r in mine))
    price = co.plant.prices
    spares = sum(price.get(r["spares"], 0.0) for r in mine)
    timed = company.RUNNING in co.fact("log fields", lo + hours - 1e-6)
    return dict(**(mttr(rows, start, lo, lo + hours if hi is None else hi, alarms) if timed else {}), jobs_log=len(mine), failures_log=failures, mtbf_log_h=(asset_hours(co, lo, hours) / failures) if failures else None,
                labour_log=labour, spares_log=spares, cost_log=labour + spares,
                spares_recorded=(sum(1 for r in mine if r["spares"]) / len(mine)) if mine else None)


def compute(res, rows, sides, lo=0.0, hi=None):
    """KPIs for the window [lo, hi) in sim hours, from the truth and from the log."""
    log_hi = hi
    lo, hi = _span(res, lo, hi)
    log = from_log(rows, res.start, lo, log_hi, hi - lo, res.company, report.alarms(res))
    js = jobs(res, rows, sides, lo, hi)
    n_assets = len({a for a, tag in res.series if a != res.site and tag == "running" and res.gone.get(a, hi) > lo})
    corr = [(r, s, e) for r, s, e in js if s["kind"] == "corrective"]
    failures = sum(1 for r, s, e in corr if not e.get("early"))
    share = lambda e: ontology.load()["work"]["early_share_of_hours"] if e and e.get("early") else 1.0
    mtbf = (n_assets * (hi - lo) / failures) if failures else None
    per = {}
    for r, s, e in corr:
        if e.get("early"):
            continue
        per.setdefault(e["asset_id"], []).append(s["work_h"])
    per_asset = {a: (hi - lo) / len(v) for a, v in per.items() if len(v) >= 2}
    trips = [(s, e) for r, s, e in corr if e["fail_h"] is not None]
    mttr_t = sum(e["repair_h"] - e["fail_h"] for s, e in trips) / len(trips) if trips else None
    lab_t = sum((s.get("hours") or LABOUR_H[s["true_cause"]] * share(e)) * res.company.fact("labour rate (SEK per hour)", s["work_h"]) for r, s, e in js)
    price = res.company.plant.prices
    sp_t = sum(price[worklog.KNOW[s["true_cause"]]["spares"]] for r, s, e in js)
    sp_missing = sum(price[worklog.KNOW[s["true_cause"]]["spares"]] for r, s, e in js if not r["spares"])
    sp_wrong = sum(price.get(r["spares"], 0.0) - price[worklog.KNOW[s["true_cause"]]["spares"]] for r, s, e in js if r["spares"])
    return dict(window=(lo, hi), jobs=len(js), failures=failures, assets=n_assets, mtbf_h=mtbf, mtbf_asset_h=per_asset,
                trips=len(trips), mttr_truth_h=mttr_t, labour_truth=lab_t, spares_truth=sp_t, spares_missing=sp_missing,
                spares_wrong=sp_wrong, cost_truth=lab_t + sp_t, **log)


def table(k):
    f = lambda v, u="": "n/a" if v is None else f"{v:,.1f}{u}"
    mttr_log, more = NO_MTTR, []
    if "mttr_log_h" in k:
        mttr_log = NO_STOP if k["mttr_log_h"] is None else f(k["mttr_log_h"])
        more = [f"| MTTR, stops measured | - | {k['stops_measured']} of {k['stops_written']} written about, {k['stops_waiting']} without an entry yet |",
                f"| MTTR, jobs on pumps that never stopped | - | {k['never_stopped']} |"]
    return "\n".join([
        "| KPI | From the truth | From the log |", "|---|---|---|",
        f"| MTBF, fleet (hours) | {f(k['mtbf_h'])} | {f(k['mtbf_log_h'])} |",
        f"| MTTR (hours) | {f(k['mttr_truth_h'])} | {mttr_log} |", *more,
        f"| Labour cost (SEK) | {f(k['labour_truth'])} | {f(k['labour_log'])} |",
        f"| Spares cost (SEK) | {f(k['spares_truth'])} | {f(k['spares_log'])} |",
        f"| of which spares missing / wrong (SEK) | {f(k['spares_missing'])} missing, {f(k['spares_wrong'])} wrong | - |",
        f"| Maintenance cost, total (SEK) | {f(k['cost_truth'])} | {f(k['cost_log'])} |",
        f"\n{k['jobs']} jobs, {k['failures']} failures, {k['trips']} trips; {k['jobs_log']} log entries, spares recorded on "
        f"{'n/a' if k['spares_recorded'] is None else format(100 * k['spares_recorded'], '.0f') + ' %'} of them."])
