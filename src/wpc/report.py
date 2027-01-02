"""WaterCo weekly shift report: what the plant did and what people logged. Standalone.

Acceptance: decisions/2026-12-20-shift-report-acceptance.md. It shows only what the staff could see:
supply, pump trips, log entries, reminders, doc lint. Never when a fault began, never untripped unlogged faults.
"""
import re
from datetime import timedelta
from pathlib import Path

import numpy as np

from . import approved, checks, company, walkdown

SIGNED = "log-2-signed"   # from its week, a log entry shows a name only if the writer chose to sign
T3 = ["Tier 3 due. Agenda in `inbox/`.",
      "Tier 3 is still due. {engineers[0]} has added two items to the agenda.",
      "Tier 3 is overdue. {all_engineers} ask for ten minutes this week.",
      "Tier 3 is overdue and {engineers[0]} has raised it three times. The plant runs on defaults meanwhile."]
T4 = ["Tier 4 due. Agenda in `inbox/`.",
      "Tier 4 is still due. {ceo} is asking again.",
      "Tier 4 is overdue. {ceo} has put the review in the board calendar.",
      "Tier 4 is overdue and the board has noticed. The plant runs on defaults meanwhile."]


def alarms(res):
    """Every stop with an alarm, as the company sees it: (asset, sim hour)."""
    return sorted(((e["asset_id"], e["fail_h"]) for e in res.truth if e["fail_h"] is not None), key=lambda x: (x[1], x[0]))


def facts(res, rows, sides, week):
    """Everything the report states, as numbers, for one sim week (0-based)."""
    lo, hi = 168.0 * week, 168.0 * (week + 1)
    t = np.array(res.t)
    m = (t >= lo) & (t < hi)
    a = res.arrays()
    dem, short = a[(res.site, "demand_m3h")][m], a[(res.site, "shortfall_m3h")][m]
    stor = a[(res.site, "storage_pct")][m]
    silent = {(e["asset_id"], e["fail_h"]) for e in res.truth if e.get("refused")}
    trips = [dict(asset_id=a, hour=h, what="did not start when asked" if (a, h) in silent else "tripped") for a, h in alarms(res) if lo <= h < hi]
    still = [dict(asset_id=e["asset_id"], since=e["fail_h"]) for e in res.truth
             if e["fail_h"] is not None and e["fail_h"] < lo and (e["repair_h"] is None or e["repair_h"] >= lo) and e.get("gone_h", hi) > lo]
    for x in res.stops:   # back without a job: the alarm says when, and how
        back = None if x["back_h"] is None or x["back_h"] >= hi else x["back_h"]
        if lo <= x["hour"] < hi:
            trips.append(dict(asset_id=x["asset_id"], hour=x["hour"], what="tripped", back=back, how=x["how"]))
        elif x["hour"] < lo and (x["back_h"] is None or x["back_h"] >= lo):
            still.append(dict(asset_id=x["asset_id"], since=x["hour"]))
    logged = [(r, s) for r, s in zip(rows, sides) if lo <= s["logged_h"] < hi]
    return dict(week=week, lo=lo, hi=hi, steps=int(m.sum()), short_steps=int((short > 1).sum()),
                delivered=float(1 - short.sum() / max(dem.sum(), 1e-9)), min_storage=float(stor.min()) if m.any() else 0.0,
                trips=sorted(trips, key=lambda x: x["hour"]), still=still, logged=logged,
                checks=dict(done=[c for c in res.core.ordered if lo <= c["t"] < hi], waiting=res.core.waiting_checks()) if res.core is not None and checks.begun(res.company.ordered, hi - 1) else None,
                approved=dict(rows=res.core.approved.rows(hi), alarms=[a for a in res.core.approved.alarms if a["start"] < hi and (a["end"] is None or a["end"] >= lo)])
                if res.core is not None and res.core.approved is not None and approved.begun(res.company.approved, hi - 1) else None,
                parts=res.core.waiting_for_parts() if res.core is not None and res.core.on(4, lo) else None)


def reminders(week, last_t3, last_t4, inbox_above, skipped3=0, skipped4=0, co=None):
    out, co, h = [], co or company.load(), 168.0 * week
    rota = co.fact("on-call rota", h)
    who = dict(engineers=rota, all_engineers=" and ".join(rota) + (" both" if len(rota) == 2 else ""), ceo=(co.names(h, "CEO") or ["The CEO"])[0])
    if inbox_above or week - last_t3 >= co.fact("weeks between tier 3 meetings", h):
        out.append(T3[min(skipped3, len(T3) - 1)].format(**who))
    if week - last_t4 >= co.fact("weeks between tier 4 meetings", h):
        out.append(T4[min(skipped4, len(T4) - 1)].format(**who))
    return out


def inbox_above_mandate(inbox_dir):
    d = Path(inbox_dir)
    return d.is_dir() and any(re.search(r"^Above mandate: yes\s*$", f.read_text(), re.M) for f in d.glob("*.md"))


def lint_docs(root, chapter):
    """Report drift; never edits a file."""
    root, bad = Path(root), []
    files = [root / "README.md"] + sorted((root / "docs").rglob("*.md")) + sorted((root / "org").rglob("*.md"))
    for f in files:
        if not f.is_file():
            continue
        text = f.read_text()
        for target in re.findall(r"\]\(([^)\s#]+)(?:#[^)]*)?\)", text):
            if re.match(r"^[a-z]+:", target):
                continue
            if not (f.parent / target).exists():
                bad.append(f"{f.relative_to(root)}: dead link {target}")
    readme = root / "README.md"
    if readme.is_file():
        m = re.search(r"<!-- status:start -->(.*?)<!-- status:end -->", readme.read_text(), re.S)
        c = re.search(r"chapter (\d+)", m.group(1)) if m else None
        if c and int(c.group(1)) != chapter:
            bad.append(f"README.md: status block says chapter {c.group(1)}, the sim is in chapter {chapter}")
    return bad


def render_decisions(decs, start):
    iso = lambda h: (start + timedelta(hours=h)).isoformat(timespec="minutes")
    if not decs:
        return "- none"
    return "\n".join(f"- {iso(d['hour'])}, {d['engineer']} on call, {d['asset_id']}: {d['action']}. {d['reason'][0].upper() + d['reason'][1:]}."
                     + (" Messaged the owner, just so you know." if d.get("fyi") else "") for d in decs)


def walkdown_note(week, root):
    """One line while the asset walkdown runs: from sim week 2 (week is 0-based) until its report is in the repo."""
    n = week + 1
    if n < 2 or walkdown.reported(root):
        return None
    return "Asset walkdown under way, report in week 3." if n <= 3 else "Asset walkdown under way, report outstanding."


def render(f, start, rem, lint, decisions=None, spend_line=None, note=None, signed=None):
    """signed = who puts their name on a log entry; None: every entry has the writer's name, as before the rule."""
    iso = lambda h: (start + timedelta(hours=h)).isoformat(timespec="minutes")
    L = [f"# Shift report, sim week {f['week'] + 1}", "",
         f"{iso(f['lo'])[:10]} to {iso(f['hi'] - 1)[:10]}", ""]
    if rem:
        L += [f"> {x}" for x in rem] + [""]
    if note:
        L += [note, ""]
    L += ["## Supply",
          f"- Delivered share of demand: {100 * f['delivered']:.2f} %",
          f"- Lowest storage level: {f['min_storage']:.1f} %",
          f"- Steps short of demand: {f['short_steps']} of {f['steps']}", "", "## Pumps out of service"]
    L += [f"- {x['asset_id']}: {x['what']} {iso(x['hour'])}" + (
        f", running again {iso(x['back'])[11:]} ({'started by itself' if x['how'] == 'by itself' else 'reset from the control room'})" if x.get("back") is not None else "") for x in f["trips"]]
    L += [f"- {x['asset_id']}: still out of service since {iso(x['since'])}" for x in f["still"]]
    if not f["trips"] and not f["still"]:
        L.append("- none")
    if f.get("parts") is not None:
        L += ["", "## Waiting for parts"]
        L += [f"- {a}: {part}, " + (f"the supplier promised {iso(due)[:10]}" if due else "not ordered") for a, part, due in f["parts"]] or ["- none"]
    if f.get("checks"):
        L += ["", "## Ordered checks"]
        L += [f"- {c['check']}, {c['asset_id']}: {iso(c['t'])}, {' and '.join(c['who'])}: {c['said']}" for c in f["checks"]["done"]]
        L += [f"- {name}, {a}: waiting since {iso(since)[:10]}" for name, a, since in f["checks"]["waiting"]]
        if not f["checks"]["done"] and not f["checks"]["waiting"]:
            L.append("- none this week")
    if f.get("approved"):
        L += ["", "## Approved jobs"]
        for job, steps in f["approved"]["rows"]:
            say = [f"{step}{' at ' + ', '.join(places) if places else ''}: {what} since {iso(since)[:10]}{', promised ' + iso(promised)[:10] if promised is not None else ''}"
                   for step, what, places, since, promised in steps]
            L.append(f"- {job}: {'; '.join(say) or 'not begun'}")
        for a in f["approved"]["alarms"]:
            L.append(f"- {a['goods']} at {a['place']}: sounded from {iso(a['start'])} to {iso(a['end']) if a['end'] is not None and a['end'] < f['hi'] else 'now'}")
    L += ["", f"## Maintenance log, entries written this week: {len(f['logged'])}"]
    for r, s in f["logged"]:
        parts = [r[k] for k in ("symptom", "cause", "fix", "spares") if r[k]]
        L.append(f"- {r['entry_id']} {r['asset_id']} ({s['author'] + ', ' if signed is None or s['author'] in signed else ''}{r['time']}): " + "; ".join(parts))
    if not f["logged"]:
        L.append("- none")
    L += ["", "## On-call decisions", render_decisions(decisions or [], start)]
    L += ["", "## Cloud spend", "- " + (spend_line or "none recorded")]
    L += ["", "## Doc lint"] + ([f"- {x}" for x in lint] or ["- no drift found"])
    return "\n".join(L) + "\n"


def parse(text):
    """Read the numbers back out of a report, to check them against the run."""
    g = lambda pat: re.search(pat, text).groups()
    d = float(g(r"Delivered share of demand: ([0-9.]+) %")[0]) / 100
    lo = float(g(r"Lowest storage level: ([0-9.]+) %")[0])
    sh, st = map(int, g(r"Steps short of demand: (\d+) of (\d+)"))
    n = int(g(r"entries written this week: (\d+)")[0])
    listed = len(re.findall(r"^- WO-\d+ ", text, re.M))
    return dict(delivered=d, min_storage=lo, short_steps=sh, steps=st, entries=n, listed=listed)


def verify(text, f):
    """Return problems where the text disagrees with the run."""
    p, bad = parse(text), []
    if abs(p["delivered"] - f["delivered"]) > 0.00006:
        bad.append("delivered share differs from the run")
    if abs(p["min_storage"] - f["min_storage"]) > 0.06:
        bad.append("lowest storage differs from the run")
    if (p["short_steps"], p["steps"]) != (f["short_steps"], f["steps"]):
        bad.append("step counts differ from the run")
    if p["entries"] != len(f["logged"]) or p["listed"] != len(f["logged"]):
        bad.append("log entry count differs from the log")
    return bad


def write_weekly(res, rows, sides, week, outdir, root, chapter=1, last_t3=0, last_t4=0, skipped3=0, skipped4=0,
                 decisions=None, extra_inbox=None, spend_line=None, notes=(), signed=None):
    f = facts(res, rows, sides, week)
    above = inbox_above_mandate(Path(root) / "inbox") or (extra_inbox is not None and inbox_above_mandate(extra_inbox))
    mine = [d for d in (decisions or []) if f["lo"] <= d["hour"] < f["hi"]]
    text = render(f, res.start, reminders(week, last_t3, last_t4, above, skipped3, skipped4, res.company), lint_docs(root, chapter), mine, spend_line,
                  "\n\n".join(x for x in (walkdown_note(week, root), *notes) if x), signed)
    start = res.start + timedelta(hours=f["lo"])
    iso = start.isocalendar()
    path = Path(outdir) / f"{iso[0]}-W{iso[1]:02d}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path, f
