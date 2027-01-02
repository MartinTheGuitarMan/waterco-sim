"""Read ontology/sim.yaml: what can exist in the sim and how it connects. Sim layer; nothing the company makes reads it."""
import csv
import json
from pathlib import Path

from . import package

FILE = "ontology/sim.yaml"
ROOT = package.MATRIX   # what can exist is the same at every company


class OntologyError(ValueError):
    pass


def check(o):
    """Every missing or unknown link; empty means whole."""
    bad, modes, jobs = [], o.get("modes", {}), o.get("jobs", {})
    for t, d in o.get("pump_types", {}).items():
        bad += [f"pump type {t!r}: unknown failure mode {m!r}" for m in d.get("modes", []) if m not in modes]
        if not d.get("modes"):
            bad.append(f"pump type {t!r} has no failure mode")
    for m, d in modes.items():
        bad += [f"mode {m!r}: {k} is missing" for k in ("shape", "life_days", "hours_per_start", "develops_days", "stops_the_pump", "repaired_by") if k not in d]
        j = d.get("repaired_by")
        if j is not None and (j not in jobs or m not in jobs[j].get("renews", [])):
            bad.append(f"mode {m!r}: no job {j!r} that renews it")
        sign = d.get("sign")
        if not sign or not sign.get("text") or not sign.get("per_visit"):
            bad.append(f"mode {m!r} has no sign")
        elif not set(sign.get("seen_by", [])) & {"operator", "mechanical", "electrical"}:
            bad.append(f"mode {m!r}: nobody can see its sign")
    for j, d in jobs.items():
        bad += [f"job {j!r}: {k} is missing" for k in ("skill", "renews", "age_left", "hours") if k not in d]
        if d.get("skill", "") not in ["", *o.get("skills", {})]:
            bad.append(f"job {j!r}: unknown skill {d['skill']!r}")
        bad += [f"job {j!r}: unknown failure mode {m!r}" for m in d.get("renews", []) if m not in modes]
        if d.get("part") is not None and d["part"] not in o.get("parts", []):
            bad.append(f"job {j!r}: unknown part {d['part']!r}")
        if set(d.get("age_left", {})) != {"good", "poor"}:
            bad.append(f"job {j!r}: age_left needs good and poor")
    for c, d in o.get("causes", {}).items():
        bad += [f"cause {c!r}: unknown failure mode {m!r}" for m in d.get("wears", []) if m not in modes]
        bad += [f"cause {c!r}: unknown pump type {k!r}" for k in d.get("at_start", {}) if k not in o.get("pump_types", {})]
        bad += [f"cause {c!r}: unknown job {j!r}" for j in d.get("jobs", []) if j not in jobs]
        if not d.get("wears") or not 0 < d.get("life_left", 0) <= 1:
            bad.append(f"cause {c!r}: needs something it wears and life_left between 0 and 1")
    bad += [f"pump type {t!r}: unknown skill {d['skill']!r}" for t, d in o.get("pump_types", {}).items() if "skill" in d and d["skill"] not in o.get("skills", {})]
    if o.get("work", {}).get("check_skill") not in o.get("skills", {}):
        bad.append("work: check_skill must be a skill in the catalogue")
    if any(not o.get("work", {}).get("ordered_check_hours", {}).get(k, 0) > 0 for k in ("start", "load test", "look", "fact")):
        bad.append("work: ordered_check_hours needs a time above 0 for each kind of check")
    if not o.get("skills") or any(k not in o.get("learning", {}) for k in ("per_hour", "beside", "fades_after_days", "fades_per_year")):
        bad.append("skills or learning is missing")
    if not o.get("traits") or any(len(d.get("range", [])) != 2 or not d.get("does") for d in o["traits"].values()):
        bad.append("traits: each needs a range and what it does")
    standing = o.get("standing", {})
    if not standing.get("machines") or not standing.get("faults"):
        bad.append("standing: machines or faults is missing")
    for f, d in standing.get("faults", {}).items():
        bad += [f"standing fault {f!r}: {k} is missing" for k in ("effect", "shape", "life_days", "hours", "age_left", "shows") if k not in d]
        if f in modes or f in jobs:
            bad.append(f"standing fault {f!r}: the name is taken")
    s = o.get("stops", {})
    if any(k not in s for k in ("dip_stops_a_pump", "protection", "drive_per_running_year", "comes_back", "wait_h", "visit_hours")):
        bad.append("stops: something is missing")
    bad += [f"stops: protection against an unknown failure mode {m!r}" for m in s.get("protection", {}) if m not in modes]
    bad += [f"stops: {c!r}: the shares of how it comes back must add up to 1" for c, d in s.get("comes_back", {}).items() if not abs(sum(d.values()) - 1) < 1e-9]
    leak = o.get("leak")
    if leak is None or not o.get("pipe_materials"):
        bad.append("pipes: leak or pipe_materials is missing")
    else:
        bad += [f"leak: {k} is missing" for k in ("shape", "age_left", "develops_days", "full_cm2", "counts_from_mm2", "discharge", "shows_from_m3h", "shows_per_day") if k not in leak]
        bad += [f"pipe material {m!r}: life_years must be above 0" for m, d in o["pipe_materials"].items() if not d.get("life_years", 0) > 0]
    return bad


def known(o):
    """Every number a person can have: the traits, and a level from 0 to 1 for each skill."""
    return {**{s: {"range": [0, 1]} for s in o["skills"]}, **o["traits"]}


def people(where=None, techs=(), traits=None):
    """What each tech is really like: {person: {skill or trait: number}}, checked against the skills and traits the Matrix knows.
    techs = who must be there. The company's own view of its people is its table `crew`."""
    traits, bad, out, pkg = traits or known(load()), [], {}, package.at(where)
    with open(pkg.people, newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        who = r.get("person")
        bad += [f"{who}: the Matrix knows no trait or skill {k!r}" for k in r if k not in ("person", "why", *traits)]
        out[who] = {}
        for k, d in traits.items():
            try:
                x = float(r.get(k) or "nan")
            except ValueError:
                x = float("nan")
            if not d["range"][0] <= x <= d["range"][1]:
                bad.append(f"{who}: {k} must be a number from {d['range'][0]} to {d['range'][1]}, not {r.get(k)!r}")
            out[who][k] = x
    bad += [f"{p}: no true traits" for p in techs if p not in out]
    if bad:
        raise OntologyError(f"{pkg.label(pkg.people)}: " + "; ".join(bad))
    return out


def load(root=ROOT):
    o = json.loads((Path(root) / FILE).read_text())
    if bad := check(o):
        raise OntologyError(f"{FILE}: " + "; ".join(bad))
    return o
