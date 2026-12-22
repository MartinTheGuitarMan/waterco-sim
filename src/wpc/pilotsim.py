"""The pilot station (docs/success-criteria-pilot-levels.md, section 2): study 1's station with repairs, and with or without the company
around it. Owns event time and truth; the analysis (wpc.pilot) never imports it.

One scenario = one seed and wear condition, in four versions that share every draw: company or lab, worn or healthy.
"""
import math

import numpy as np

from wpc import sim, worklog

DAYS = 140
EXTRA = ("repair", "link", "weather", "events", "log")   # streams after the study's eight, so those stay the same draws
VERSIONS = tuple((where, kind) for where in ("company", "lab") for kind in ("worn", "healthy"))
COMPANY_FAULTS = dict(stuck_h=(1, 48), drift_days=(7, 21), drift_m_per_h=0.0005)
RESIDUAL_MAX = 0.03
WEAR_FIX = "replaced the worn impeller and wear ring"
NEVER_LOGGED = 0.10


def draw_streams(seed: int, condition: int, attempt: int) -> dict:
    per_condition = np.random.SeedSequence(seed).spawn(len(sim.CONDITIONS))[condition]
    names = sim.STREAMS + EXTRA
    children = per_condition.spawn(sim.MAX_ATTEMPTS)[attempt].spawn(len(names))
    return {name: np.random.default_rng(s) for name, s in zip(names, children)}


def spells(rng, days: float, every_days: float, hours: tuple, size: tuple) -> list[dict]:
    return [{"start_h": float(rng.uniform(0, days * 24)), "hours": float(rng.uniform(*hours)), "size": float(rng.uniform(*size))}
            for _ in range(rng.poisson(days / every_days))]


def demand_factor(streams: dict, days: int) -> tuple[np.ndarray, dict]:
    """Weather (a slow daily factor and hot spells) times events, per internal step."""
    t_h = np.arange(days * 86400 // sim.STEP_S) * sim.DT_H
    rng = streams["weather"]
    phi, e = math.exp(-1 / 4), rng.standard_normal(days + 1) * 0.06
    x = [e[0]]
    for v in e[1:]:
        x.append(phi * x[-1] + math.sqrt(1 - phi**2) * v)
    f = 1 + np.interp(t_h / 24, np.arange(days + 1), x)   # sliding between days: a jump at midnight would look like a pump
    hot = spells(rng, days, 60, (72, 168), (0.15, 0.25))
    events = spells(streams["events"], days, 14, (2, 4), (0.30, 0.50))
    for s in hot + events:
        f[(t_h >= s["start_h"]) & (t_h < s["start_h"] + s["hours"])] *= 1 + s["size"]
    return f, {"hot_spells": hot, "events": events}


def draw_wear(streams: dict, final: float, ramp: int) -> dict:
    """Study 1's first wear from the study's stream; the repair and the second wear from the pilot's own."""
    rng = streams["wear"]
    first = {"pump": int(rng.integers(2)), "onset_day": float(rng.uniform(22, 35))}
    rng = streams["repair"]
    repair = first["onset_day"] + float(rng.uniform(30, 40))
    residual = float(rng.uniform(0, RESIDUAL_MAX))
    second = {"pump": int(rng.integers(2)), "onset_day": repair + float(rng.uniform(24, 35))}
    return {"first": first, "repair_day": repair, "residual": residual, "second": second, "final": final, "ramp_days": ramp}


def wear_rows(w: dict, n: int, repair: bool = True) -> np.ndarray:
    """Flow loss at equal head, one row per pump."""
    t = np.arange(n) * sim.DT_H / 24
    d = np.zeros((2, n))
    a, b = w["first"], w["second"]
    d[a["pump"]] = sim.wear_curve(t, a["onset_day"], w["ramp_days"], w["final"])
    if repair:
        d[a["pump"], t >= w["repair_day"]] = w["residual"]
        base = w["residual"] if b["pump"] == a["pump"] else 0.0
        on = t >= b["onset_day"]
        d[b["pump"], on] = base + sim.wear_curve(t[on], b["onset_day"], w["ramp_days"], w["final"] - base)
    return d


def draw_link(rng, days: int) -> list[dict]:
    """Both levels missing: once per 10 days, 0.5 to 24 hours, log-uniform."""
    return sorted(({"start_min": int(rng.uniform(0, days * 1440)), "minutes": int(round(60 * math.exp(rng.uniform(math.log(0.5), math.log(24)))))}
                   for _ in range(rng.poisson(days / 10))), key=lambda o: o["start_min"])


def draw_log(rng, days: int, w: dict, cast: dict) -> dict:
    """Log rows as people write them, dated when they were written. The wear repair is kept apart: a healthy version has none."""
    def row(pump: int, work_day: float, fix: str) -> dict:
        who = worklog.MECH[int(rng.integers(len(worklog.MECH)))]
        delay_h = -math.log(max(rng.random(), 1e-9)) * cast[who]["log_delay"] * 60.0   # as worklog.write_entry
        return {"pump": pump, "fix": fix, "author": who, "time_min": int(round(work_day * 1440 + delay_h * 60))}
    rows = []
    for pump in (0, 1):
        for _ in range(rng.poisson(days / 60)):
            kind = ("seal", "bearing")[int(rng.integers(2))]
            rows.append(row(pump, float(rng.uniform(0, days)), worklog.KNOW[kind]["fix"]))
        rows.append(row(pump, 40.0 + 7 * pump, worklog.KNOW["pm"]["fix"]))
        rows.append(row(pump, 130.0 + 7 * pump, worklog.KNOW["pm"]["fix"]))
    repair = row(w["first"]["pump"], w["repair_day"], WEAR_FIX)
    return {"other": rows, "repair": None if rng.random() < NEVER_LOGGED else repair}


def log_rows(log: dict, worn: bool, days: int) -> list[dict]:
    rows = log["other"] + ([log["repair"]] if worn and log["repair"] else [])
    return sorted((r for r in rows if r["time_min"] < days * 1440), key=lambda r: (r["time_min"], r["pump"]))


def simulate(seed: int, condition: int, days: int = DAYS, repair: bool = True, cast: dict | None = None) -> dict:
    """{(where, kind): run}. One void version redraws all four, and the void is logged."""
    final, ramp = sim.CONDITIONS[condition]
    cast = cast or worklog.load_cast()
    voids = []
    for attempt in range(sim.MAX_ATTEMPTS):
        out = {}
        for where in ("company", "lab"):
            streams = draw_streams(seed, condition, attempt)   # drawn afresh for each, so company and lab share the study's draws
            company = where == "company"
            factor, weather = demand_factor(streams, days) if company else (None, {"hot_spells": [], "events": []})
            p = sim.draw_plant(streams["plant"])
            outflow, demand = sim.draw_demand(streams, days, factor)
            wear = draw_wear(streams, final, ramp)
            swaps = streams["swaps"].random(sim.MAX_STARTS)
            sensors = sim.draw_sensors(streams, days * 1440, days, **(COMPANY_FAULTS if company else {}))
            link = draw_link(streams["link"], days) if company else []
            log = draw_log(streams["log"], days, wear, cast)
            for kind in ("worn", "healthy"):
                d = wear_rows(wear, len(outflow), repair) if kind == "worn" else np.zeros((2, len(outflow)))
                r = sim.integrate(p, demand["mean"], outflow, d, None, swaps)
                r["reservoir_true"], r["source_true"] = r.pop("reservoir"), r.pop("source")
                for tank in ("reservoir", "source"):
                    y = sim.sensor_log(r[f"{tank}_true"], sensors[tank]["noise"], sensors[tank]["faults"])
                    for o in link:
                        y[o["start_min"]:o["start_min"] + o["minutes"]] = np.nan
                    r[tank] = y
                r.update(plant=p, demand=demand, weather=weather, wear=wear if kind == "worn" else None, link=link,
                         faults={k: sensors[k]["faults"] for k in ("reservoir", "source")}, forced_fault=sensors["forced_fault"],
                         log=log_rows(log, kind == "worn", days), levels_sha256=sim.levels_hash(r["reservoir"], r["source"]))
                out[where, kind] = r
        bad = [f"{w}/{k}: {why}" for (w, k), r in out.items() if (why := sim.void_reason(r))]
        if not bad:
            for r in out.values():
                r["voids"] = voids
            return out
        voids.append({"attempt": attempt, "reasons": bad})
    raise RuntimeError(f"seed {seed} condition {condition}: void {sim.MAX_ATTEMPTS} times")
