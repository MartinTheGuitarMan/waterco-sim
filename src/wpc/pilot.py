"""The level pilot's arms (docs/success-criteria-pilot-levels.md, section 3). Levels, tank areas and, for arm R, log rows in; alarms out.

Never imports a simulator and never reads truth; wpc.pilotscore does the comparing. Every constant is study 1b's, frozen.
"""
from wpc import attribute, frontend, kpi, reference

CHECK = "light"


def read_levels(reservoir, source, area_res: float, area_src: float) -> tuple[list[dict], list[int]]:
    runs = frontend.analyse(reservoir, source, area_res, area_src)
    return runs, attribute.attribute(runs)


def arm_l(runs: list[dict], labels: list[int]) -> dict:
    """Study 1b's b-light: one reference per pump, never updated."""
    ref = reference.build(runs, labels, CHECK)
    series = reference.deficits(runs, labels, ref)
    return {"segments": [{"from_min": 0, "to_min": None, "reference": ref}], "series": series, "episodes": reference.alarms(series)}


def restarts(log: list[dict]) -> list[int]:
    """Minutes at which arm R starts over: every entry that is not a routine PM, at the time it was logged."""
    return sorted({r["time_min"] for r in log if r["fix"] not in kpi.PM_FIX})


def arm_r(runs: list[dict], labels: list[int], log: list[dict]) -> dict:
    """Arm L started over at each corrective entry: both references are built again from that time, and there is no alarm meanwhile."""
    edges = [0, *restarts(log), None]
    out: dict = {"segments": [], "series": [], "episodes": []}
    for a, b in zip(edges, edges[1:]):
        picked = [(r, lab) for r, lab in zip(runs, labels) if r["start_min"] >= a and (b is None or r["stop_min"] < b)]
        shifted = [{**r, "start_min": r["start_min"] - a, "stop_min": r["stop_min"] - a} for r, _ in picked]
        part = arm_l(shifted, [lab for _, lab in picked])
        out["segments"].append({"from_min": a, "to_min": b, "reference": part["segments"][0]["reference"]})
        out["series"] += [(lab, m + a, d) for lab, m, d in part["series"]]
        out["episodes"] += [{**e, "start_min": e["start_min"] + a, "stop_min": e["stop_min"] + a} for e in part["episodes"]]
    return out
