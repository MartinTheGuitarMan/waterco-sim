"""What makes two runs of a finished week the same, and the comparison. Matrix; no company hears of it.

Checks: decisions/the-past-cannot-change-acceptance.md. The night replays every week from the start, so it keeps a fingerprint of
what happened in each finished week and the week's sums, and stops if they come out differently. The entries are hidden truth:
they stay in the night's state.
"""
import hashlib
import json
import platform
import subprocess
from importlib import metadata
from pathlib import Path

import numpy as np

from . import package

LIMIT = 1e-8       # sums: the largest difference that is still rounding, of the larger one (or of 1 when both are under 1)
LATE = 0.01        # hours: times are written with two decimals, so what lies this close to a week's end counts in the next
LIBRARIES = ("numpy", "scipy", "wntr")


class PastError(ValueError):
    pass


def short(data):
    return hashlib.sha256(data).hexdigest()[:16]


def _weight(name):
    """A fixed number from 1 to 2 for each name, so that two machines cannot swap without the sum noticing."""
    return 1 + int(short(name.encode())[:8], 16) / 2**32


# what happened
def events(res, rows, sides, decisions=()):
    """Every event as (hour, what it was). Nothing that is only planned: the caller cuts by the hour."""
    core, out = res.core, []

    def add(hour, *what):
        if hour is not None:
            out.append((hour, what))

    for e in res.truth:
        a, kind = e["asset_id"], e["type"]
        add(e["onset_h"], "fault began", a, kind, e.get("planted"), e.get("causes"), e.get("refused"))
        add(e.get("fail_h"), "fault failed", a, kind)
        add(e.get("found_h"), "fault found", a, kind, e.get("found_by"))
        add(e.get("repair_h"), "fault repaired", a, kind, e.get("early"), e.get("who"), e.get("quality"))
    for s in res.stops:
        add(s["hour"], "stop", s["asset_id"], s["cause"], s["how"])
        add(s["back_h"], "back", s["asset_id"])
    for d in decisions:
        add(d["hour"], "on call", d["engineer"], d["asset_id"], d["action"], d["escalated"], d["fyi"])
    for row, side in zip(rows, sides):
        add(side["logged_h"], "log entry", side["author"], {k: v for k, v in row.items() if not k.startswith("_")})
    if core is not None:
        for x in (*core.jobs, *core.finished, *core.dropped):
            for state, t, who, why in x["states"]:
                add(t, "job", x["asset_id"], x["kind"], state, who, why)
        for s in core.sights:
            add(s["t"], "sight", s["person"], s["asset_id"], s["type"], s["what"])
        for h, who in core.rounds:
            add(h, "round", who)
        for c in core.checks:
            if c["who"]:   # not the report itself: with people doing the jobs, a check is listed only once it is done
                add(c["work_h"], "checked", c["asset_id"], c["who"], c["by"], round(c["told_h"] * 60))
        for c in core.ordered:
            add(c["t"], "ordered check", c["check"], c["asset_id"], c["who"], c["said"])
        for p in core.pms:
            add(p["work_h"], "PM", p["asset_id"], p.get("who"), p.get("quality"))
        for o in (*core.orders, *core.delivered):
            add(o["ordered"], "part ordered", o["part"])
            add(o["arrives"], "part delivered", o["part"])
        for c in core.cause_log:
            add(c["t"], "cause", c["asset_id"], c["cause"], c["what"], c["by"])
        if core.approved is not None:
            for t, *what in core.approved.log:
                add(t, "approved", *what)
            for x in core.approved.alarms:
                add(x["start"], "alarm on", x["place"], x["goods"])
                add(x["end"], "alarm off", x["place"], x["goods"])
    if res.zones is not None and res.zones.pipes is not None:
        for d in res.zones.pipes.truth:
            add(d["onset_h"], "leak began", d["pipe"])
            add(d["called_h"], "leak called in", d["pipe"])
            add(d["mended_h"], "leak mended", d["pipe"])
    return out


# what flowed and was measured
def _weeks(t):
    """The week of each recorded time."""
    return ((np.fromiter(t, float, len(t)) + 1e-6) // 168).astype(int)


def _sums(total, name, week, values):
    """Add the sums by week of values, one for each of the last len(values) recorded times."""
    if not len(values):
        return
    week, weeks = week[-len(values):], len(total)
    got = np.bincount(week, weights=values, minlength=weeks)
    have = np.bincount(week, minlength=weeks)
    for w in range(weeks):
        if have[w]:
            total[w][name] = total[w].get(name, 0.0) + float(got[w])


def sums(res, weeks):
    out, week = [{} for _ in range(weeks)], _weeks(res.t)
    for (asset, tag), values in res.series.items():
        x = np.fromiter(values, float, len(values))
        _sums(out, tag, week, x if asset == res.site else x * _weight(asset))
    z = res.zones
    if z is not None:
        week, by_zone = _weeks(z.t), np.array([_weight(n) for n in z.net.zones])
        for name, rows in (("zone demand", z.demand), ("zone supply", z.supply), ("zone pressure", z.pressure), ("zone residual", z.residual)):
            _sums(out, name, week, np.array(rows) @ by_zone if rows else [])
        _sums(out, "store chlorine", week, z.in_store)
        _sums(out, "leaked", week, z.lost)
    return out


def look(res, rows, sides, weeks, decisions=()):
    """[{events, sums}] for the first `weeks` weeks of a run."""
    dt = res.step_min / 60
    happened = [[] for _ in range(weeks)]
    for hour, what in events(res, rows, sides, decisions):
        w = int((hour + dt + LATE - 1e-9) // 168)
        if 0 <= w < weeks:
            happened[w].append(json.dumps([round(hour * 60), *what], sort_keys=True, default=str))
    return [dict(events=short("\n".join(sorted(h)).encode()), sums=s) for h, s in zip(happened, sums(res, weeks))]


# what it was made of
def _git(*args):
    try:
        r = subprocess.run(["git", *args], cwd=package.MATRIX, capture_output=True, text=True)
    except OSError:
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def _files(pkg):
    """Every file the company's own file points to, and that file."""
    named = [pkg.file, pkg.people, *(pkg.company.path(k) for k in pkg.company.tables), *sorted(pkg.plant.rglob("*"))]
    if pkg.rules:
        named.append(pkg.root / pkg.rules)
    return [p for p in named if p.is_file() and not p.name.startswith(".")]


def ingredients(pkg, ontology_file):
    head, changed = _git("rev-parse", "HEAD"), _git("status", "--porcelain", "--untracked-files=no")
    libraries = [platform.python_version(), *(metadata.version(n) for n in LIBRARIES)]
    return {"the commit": head[:12] if head else "unknown", "unsaved changes": bool(changed),
            "the libraries": short(" ".join(libraries).encode()), "the ontology": short(Path(ontology_file).read_bytes()),
            "package": {pkg.label(p): short(p.read_bytes()) for p in _files(pkg)}}


def changed(before, now):
    """The names of the ingredients that differ. Never what is in them."""
    out = [k for k in now if k != "package" and before.get(k) != now[k]]
    a, b = before.get("package", {}), now["package"]
    return out + sorted(f for f in set(a) | set(b) if a.get(f) != b.get(f))


# the comparison
def same(a, b):
    return a["events"] == b["events"] and a["sums"].keys() == b["sums"].keys() and all(
        abs(x - b["sums"][k]) <= LIMIT * max(abs(x), abs(b["sums"][k]), 1.0) for k, x in a["sums"].items())


def guard(saved, weeks, made):
    """saved = what the night's state holds, or None. Raises on the first finished week that comes out differently."""
    for n, (old, new) in enumerate(zip((saved or {}).get("weeks", []), weeks), 1):
        if not same(old, new):
            names = changed(saved["made"][old["made"]], made)
            raise PastError(f"sim week {n} does not come out as it did. Changed since: {', '.join(names) or 'none of the saved ingredients'}")


def remember(saved, weeks, made):
    """The new saved entry: the old weeks as they were, and the ones not saved before as they came out now."""
    saved = saved or dict(weeks=[], made={})
    key = short(json.dumps(made, sort_keys=True).encode())
    new = [dict(w, made=key) for w in weeks[len(saved["weeks"]):]]
    return dict(weeks=saved["weeks"] + new, made=saved["made"] | ({key: made} if new else {}))
