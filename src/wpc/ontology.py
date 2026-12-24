"""Read ontology/sim.yaml: what can exist in the sim and how it connects. Sim layer; nothing the company makes reads it."""
import csv
import json
from pathlib import Path

from . import assets

FILE, PEOPLE = "ontology/sim.yaml", "ontology/people.csv"
ROOT = Path(__file__).resolve().parent.parent.parent


class OntologyError(ValueError):
    pass


def check(o):
    """Every missing or unknown link; empty means whole."""
    bad, modes, jobs = [], o.get("modes", {}), o.get("jobs", {})
    types = {r["asset_type"] for r in assets.build() if r["rotating"] == "yes"}
    bad += [f"pump type {t!r} is not in the ontology" for t in sorted(types - set(o.get("pump_types", {})))]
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
        bad += [f"job {j!r}: {k} is missing" for k in ("renews", "age_left", "hours") if k not in d]
        bad += [f"job {j!r}: unknown failure mode {m!r}" for m in d.get("renews", []) if m not in modes]
        if d.get("part") is not None and d["part"] not in o.get("parts", {}):
            bad.append(f"job {j!r}: unknown part {d['part']!r}")
        if set(d.get("age_left", {})) != {"good", "poor"}:
            bad.append(f"job {j!r}: age_left needs good and poor")
    bad += [f"part {p!r} has no {k}" for p, d in o.get("parts", {}).items() for k in ("lead_days", "promised_days") if k not in d]
    for c, d in o.get("causes", {}).items():
        bad += [f"cause {c!r}: unknown failure mode {m!r}" for m in d.get("wears", []) if m not in modes]
        bad += [f"cause {c!r}: unknown pump type {k!r}" for k in d.get("at_start", {}) if k not in o.get("pump_types", {})]
        bad += [f"cause {c!r}: unknown job {j!r}" for j in d.get("jobs", []) if j not in jobs]
        if not d.get("wears") or not 0 < d.get("life_left", 0) <= 1:
            bad.append(f"cause {c!r}: needs something it wears and life_left between 0 and 1")
    leak = o.get("leak")
    if leak is None or not o.get("pipe_materials"):
        bad.append("pipes: leak or pipe_materials is missing")
    else:
        bad += [f"leak: {k} is missing" for k in ("shape", "age_left", "develops_days", "full_cm2", "counts_from_mm2", "discharge", "shows_from_m3h", "shows_per_day") if k not in leak]
        bad += [f"pipe material {m!r}: life_years must be above 0" for m, d in o["pipe_materials"].items() if not d.get("life_years", 0) > 0]
    return bad


def people(root=ROOT):
    """What each tech is really like: {person: {trait: number}}. The company's own view of its people is org/crew.csv."""
    with open(Path(root) / PEOPLE, newline="") as f:
        rows = list(csv.DictReader(f))
    out = {r["person"]: {k: float(v) for k, v in r.items() if k not in ("person", "why")} for r in rows}
    for p, t in out.items():
        if not all(0 <= v <= 1 for k, v in t.items() if k != "pace") or not 0.2 <= t["pace"] <= 3:
            raise OntologyError(f"{PEOPLE}: {p} has a trait outside its range")
    return out


def load(root=ROOT):
    o = json.loads((Path(root) / FILE).read_text())
    if bad := check(o):
        raise OntologyError(f"{FILE}: " + "; ".join(bad))
    return o
