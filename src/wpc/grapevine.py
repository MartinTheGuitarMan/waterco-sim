"""The coffee machine: what each character noticed, heard or did not log this week, grounded in the sim.

Acceptance: decisions/2026-12-20-grapevine-acceptance.md. THESE FILES HOLD GROUND TRUTH. Detection arms, agents and
analyses must not read them unless a pre-registered arm says so; read_grapevine enforces that.
"""
import json
import random
from datetime import timedelta
from pathlib import Path

from . import worklog

MECH_TYPES = {"bearing", "seal", "blockage"}


def attentiveness(p):
    return p.get("observation_quality", p.get("log_quality", 0.5))


def active(res, week):
    lo, hi = 168.0 * week, 168.0 * (week + 1)
    return [e for e in res.truth if e["onset_h"] < hi and (e["repair_h"] is None or e["repair_h"] > lo) and e.get("gone_h", hi) > lo], lo, hi


def severity(e, hi):
    return min(1.0, max(0.0, (hi - e["onset_h"]) / e["dur_h"]))


def in_domain(person, e, co, hour=0.0):
    p = co.person(person, hour)
    return p["role"] == "operator" or (p["mechanical"] == "yes" and e["type"] in MECH_TYPES) or (p["electrical"] == "yes" and e["type"] == "winding")


def week_lines(res, sides, cast, week, seed, false_rate=0.2, rumour_rate=0.5):
    rng = random.Random(seed * 104729 + week)
    names = res.company.plant.names
    faults, lo, hi = active(res, week)
    assets = sorted({a for a, tag in res.series if a != res.site and tag == "running" and res.gone.get(a, hi) > lo})
    quiet = [a for a in assets if not any(e["asset_id"] == a for e in faults)]
    out = []
    for person in sorted(set(cast) & set(res.company.names(lo))):
        attn = attentiveness(cast[person])
        there = res.core is not None and res.core.on(2, lo)
        if there:   # from core step 2 people only notice what they were at
            seen = {}
            for x in res.core.sights:
                if x["person"] == person and lo <= x["t"] < hi and x["what"] in ("reported", "kept quiet"):
                    seen[x["asset_id"], x["type"]] = x
            out += [dict(person=person, week=week, asset_id=a, label="ahead" if x["severity"] < 0.3 else "true",
                         text=f"{person} noticed {names[a].lower()} is {worklog.KNOW[m]['tsym']}") for (a, m), x in seen.items()]
        for e in faults if not there else ():
            if in_domain(person, e, res.company, lo) and rng.random() < 0.15 + 0.6 * attn:
                sev = severity(e, hi)
                out.append(dict(person=person, week=week, asset_id=e["asset_id"], label="ahead" if sev < 0.3 else "true",
                                text=f"{person} noticed {names[e['asset_id']].lower()} is {worklog.KNOW[e['type']]['tsym']}"))
        for s in sides:
            if s["author"] == person and lo <= s["work_h"] < hi and s["logged_h"] >= hi:
                out.append(dict(person=person, week=week, asset_id=None, label="true",
                                text=f"{person} did a {s['kind']} job this week and has not logged it yet"))
        if rng.random() < rumour_rate:
            if rng.random() < false_rate:
                a = rng.choice(quiet) if quiet else rng.choice(assets)
                sym = worklog.KNOW[rng.choice(worklog.TYPES)]["tsym"]
                out.append(dict(person=person, week=week, asset_id=a, label="false",
                                text=f"{person} heard that {names[a].lower()} is {sym}"))
            elif faults:
                e = rng.choice(faults)
                out.append(dict(person=person, week=week, asset_id=e["asset_id"],
                                label="ahead" if severity(e, hi) < 0.3 else "true",
                                text=f"{person} heard that {names[e['asset_id']].lower()} is {worklog.KNOW[e['type']]['tsym']}"))
    return out


def write_week(res, sides, cast, week, seed, outdir, false_rate=0.2):
    lines = week_lines(res, sides, cast, week, seed, false_rate)
    day = res.start + timedelta(hours=168.0 * week)
    iso = day.isocalendar()
    base = Path(outdir) / f"{iso[0]}-W{iso[1]:02d}"
    base.parent.mkdir(parents=True, exist_ok=True)
    md = [f"# Grapevine, sim week {week + 1}", "", "Ground truth is behind this. Not for detection arms or agents.", ""]
    for person in sorted({l["person"] for l in lines}):
        md.append(f"## {person}")
        md += [f"- {l['text']}" for l in lines if l["person"] == person]
        md.append("")
    Path(str(base) + ".md").write_text("\n".join(md))
    Path(str(base) + ".truth.json").write_text(json.dumps(lines, indent=1))
    return Path(str(base) + ".md"), lines


def read_grapevine(path, preregistered_arm=None):
    """Reading these files needs a named, pre-registered arm. Everything else is refused."""
    if not preregistered_arm:
        raise PermissionError("the grapevine holds ground truth; reading it needs a pre-registered arm")
    return Path(path).read_text()
