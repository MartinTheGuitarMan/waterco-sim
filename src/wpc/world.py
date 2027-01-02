"""WaterCo plant core v1: demand, pumps, storage, wear, seeded faults, a historian-shaped output.

Standalone: no model code, no network. Invented numbers. See decisions/2026-12-20-sim-core-acceptance.md.
Time is a parameter: run(start, hours, step_min). Pacing against the wall clock belongs to the launcher.
"""
import csv
import math
import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

from . import balance, checks, company, core, highlift, luck, pipes, plant, standing, transport, water

WATER = "water-1-stations"   # the dated change from which failures reach the water
CHLORINE = "water-2-chlorine"  # and from which the chlorine follows the dosing pumps
PIPES = "water-3-pipes"        # and from which pipes leak
LIFT = "water-4-high-lift"     # and from which the high-lift pumps work against the level in the store

AT_WORK = "log-1-at-work"   # from here log entries are written while their author is at work
PLANT_FILES = {WATER: (water.NODES, water.LINKS), CHLORINE: (water.DOSING, water.SUBSTANCES), PIPES: (pipes.PIPES, pipes.SETTINGS), LIFT: (highlift.FILE,), core.STEPS["standing"]: (standing.FILE,)}   # what a week has run with once the change is live

# per pump and year; trips = pump unavailable when the fault has fully developed
FAULTS = {
    "bearing": dict(rate=1.00, days=(10, 40), trips=True),
    "seal": dict(rate=1.50, days=(5, 20), trips=False),
    "winding": dict(rate=0.25, days=(20, 60), trips=True),
    "blockage": dict(rate=1.50, days=(2, 10), trips=False),
}


def demand(ts, works):
    """Deterministic demand curve, m3/h: two peaks a day times a swing over the year."""
    doy = ts.timetuple().tm_yday
    seasonal = 1 + works.season * math.cos(2 * math.pi * (doy - works.top_day) / 365)
    return works.mean * seasonal * works.day(ts.hour + ts.minute / 60) / works.day_mean


@dataclass
class Pump:
    asset_id: str
    kind: str
    duty: str
    rng: random.Random
    hours: float = 0.0
    running: bool = False
    starts: int = 0
    fault: dict = None
    next_onset: float = 0.0
    stood: float = 0.0       # days since it last ran, until the matrix core keeps the clock
    refused: bool = False    # asked to start and did not
    held: bool = False       # stopped by a dip, its protection or a drive, and not back yet
    defects: dict = field(default_factory=dict)  # filled by the matrix core from its start week

    def sev(self, t, name):
        f = self.fault if self.fault and self.fault["type"] == name else self.defects.get(name)
        if not f:
            return 0.0
        return min(1.0, max(0.0, (t - f["onset"]) / f["dur"]))

    def tripped(self, t):
        ongoing = [(self.fault["type"], self.fault)] if self.fault else []
        return any(FAULTS[m]["trips"] and t >= f["onset"] + f["dur"] for m, f in ongoing + list(self.defects.items()))

    def capmult(self, t):
        return 1 - 0.30 * self.sev(t, "blockage") - 0.08 * self.sev(t, "seal") - 0.10 * self.sev(t, "bearing")


class Zones:
    """Where the water really goes, from the start week of `water-1-stations`. Hidden truth: it never goes into `Result.series`,
    which the historian and the reports read."""

    def __init__(self, net, stored, process):
        self.process = process   # share of the raw water used in the plant
        self.net, self.engine, self.books = net, water.Water(net), balance.Books("water", stored)
        self.t, self.demand, self.supply, self.pressure = [], [], [], []   # one row per recorded step, one column per zone
        self.chlorine, self.dose, self.residual, self.in_store, self.pipes = None, None, [], [], None
        self.lost, self._lost = [], 0.0   # m3 out of leaking pipes, for each recorded step
        self.asked, self.missing = dict.fromkeys(net.zones, 0.0), dict.fromkeys(net.zones, 0.0)   # m3 so far

    def add_chlorine(self, dose, V, made):
        """From now on the water carries chlorine. It starts at the level a healthy plant settles at."""
        full = sum(share * mg for share, mg in dose.pumps.values())
        self.dose = dose
        self.chlorine = transport.Carried(self.net, "chlorine", dose.decay_per_day, V, full / (1 + dose.decay_per_day / 24 * V / made),
                                          {p: d["zone"] for p, d in self.pipes.what.items()} if self.pipes else None)

    def step(self, t, dt, V, made, demand, capacity, dosing=None):
        """One step. dosing = {pump: 0 to 1, how much of its dose it can still deliver}. Returns (flows of the engine, share of the step the store could keep up, new volume, overflow in m3)."""
        asks = {z: demand * s for z, s in self.net.zones.items()}
        holes = {}
        if self.pipes is not None:
            self.pipes.step(t, dt)
            holes = self.pipes.holes(t)
        f = self.engine.solve(V / self.net.volume, capacity, asks, holes)
        have, wanted = V + made * dt, f.out * dt
        dry = wanted > have                       # an empty store passes on only what comes in, everybody gets the same share
        keep_up = have / wanted if dry else 1.0
        V2 = 0.0 if dry else have - wanted
        over = max(0.0, V2 - self.net.volume)
        V2 -= over
        raw = made / (1 - self.process)
        gone = {z: q * keep_up * dt for z, q in f.supply.items()}
        for p, q in f.leak.items():
            name = "leak in " + self.pipes.what[p]["zone"]
            gone[name] = gone.get(name, 0.0) + q * keep_up * dt
            self._lost += q * keep_up * dt
        if self.pipes is not None:
            self.pipes.flowed(t, dt, {p: q * keep_up for p, q in f.leak.items()})
        self.books.step(t, {"raw water": raw * dt}, {**gone, "process water": raw * self.process * dt, "overflow": over}, V2)
        if self.chlorine is not None:
            added = sum(share * mg * dosing.get(p, 0.0) for p, (share, mg) in self.dose.pumps.items()) * made * dt
            self.chlorine.step(t, dt, V, made, added, f, keep_up, over, V2)
        for z in asks:
            self.asked[z] += asks[z] * dt
            self.missing[z] += max(0.0, asks[z] * dt - gone[z])
        self.now = (asks, {z: q * keep_up for z, q in f.supply.items()}, f.pressure)
        return f, keep_up, V2, over

    def record(self, t):
        self.t.append(t)
        self.lost.append(self._lost)
        self._lost = 0.0
        for rows, now in zip((self.demand, self.supply, self.pressure), self.now):
            rows.append([now[z] for z in self.net.zones])
        if self.chlorine is not None:
            self.residual.append([self.chlorine.at[z] for z in self.net.zones])
            self.in_store.append(self.chlorine.level)

    def close(self):
        self.books.close()
        if self.chlorine is not None:
            self.chlorine.books.close()
        self.engine.close()


class Result:
    def __init__(self, start, step_min, record_every):
        self.start, self.step_min, self.record_every = start, step_min, record_every
        self.t, self.series, self.truth = [], {}, []
        self.shortfall_m3 = 0.0
        self.demand_m3 = 0.0
        self.short_steps = 0
        self.steps = 0
        self.zones = None   # Zones, hidden truth, from its start week
        self.gone = {}   # {asset id: from which hour it is not there}, hidden truth
        self.stops = []   # stops that ended without a job: asset_id, hour, cause (hidden), how, back_h

    def put(self, key, value):
        self.series.setdefault(key, []).append(float(value))

    def arrays(self):
        return {k: np.array(v) for k, v in self.series.items()}

    def kpis(self):
        return {"delivered_fraction": 1 - self.shortfall_m3 / max(self.demand_m3, 1e-9),
                "short_steps": self.short_steps, "steps": self.steps}

    def rows(self):
        for i, t in enumerate(self.t):
            ts = self.start + timedelta(hours=t)
            for (asset, tag), vals in self.series.items():
                yield ts.isoformat(timespec="minutes"), asset, tag, f"{vals[i]:.4g}"

    def to_csv(self, path):
        with open(path, "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["ts", "asset_id", "tag", "value"])
            w.writerows(self.rows())


def _pumps(seed, machines):
    pumps = []
    for i, r in enumerate(machines):   # the row number decides the chance
        if r["level"] == "asset" and r["rotating"] == "yes":
            pumps.append(Pump(r["asset_id"], r["asset_type"], r["duty"], random.Random(seed * 10007 + i)))
    return pumps


def run(seed=1, start=None, hours=168, step_min=5, faults=True,
        reactive_repair=True, forced=None, record_every=1, fault_assets=None, repair_delay=None, co=None, dated=None, cast=None, net=None, dose=None, mains=None, people=None, stood=None, facts=None, goods=None, lift=None, power=None):
    """Simulate, from the company's first day unless `start` says another. forced = {asset_id: (from_hour, to_hour)} holds a pump tripped (for tests and drills).
    fault_assets = a set of asset ids: only these can get faults (a clean experiment on one pump).
    repair_delay = optional function(asset_id, fault_type, fail_hour, base_delay_h) -> delay in hours (an on-call decision).
    dated = the list of dated changes; the matrix core starts where it says. Without it the first, constant fault process runs throughout.
    net = the pipe network (default: the package's), used from the start week of `water-1-stations`.
    dose = who adds chlorine and how fast it fades (default: the package's), from `water-2-chlorine`.
    mains = what the pipes are and how fast they are mended (default: the package's), from `water-3-pipes`.
    people = what the techs are really like (default: the package's).
    stood = how long the standbys had stood on the first day (default: the package's), used from `core-6-standing`.
    facts = what nobody at the company has written down about the plant (default: the package's), for the checks it orders.
    goods = what suppliers can deliver and when they really do (default: the package's), for the jobs it has approved.
    lift = what the high-lift pumps work against (default: the package's), from `water-4-high-lift`.
    power = dips a year at each place (default: the package's), from `core-7-stops`."""
    forced, co = forced or {}, co or company.load()
    start = start or co.package.first_day
    dt, folder = step_min / 60.0, co.package.plant
    res = Result(start, step_min, record_every)
    res.company = co
    res.write_from = dated.start_h(AT_WORK) if dated is not None and AT_WORK in dated.weeks else math.inf
    res.luck_from = dated.start_h(luck.START) if dated is not None and luck.START in dated.weeks else math.inf
    res.core_from, res.pms, res.checks, res.core = core.start_h(dated, 1), [], [], None
    noise = np.random.default_rng(seed)
    real = co.plant
    facts = facts if facts is not None else checks.facts(co.package)
    res.gone = gone = checks.gone(facts)
    site, works, types = real.site, real.works, real.types
    res.site = site
    pumps = _pumps(seed, real.machines)
    by_type = {t: [p for p in pumps if p.kind == t] for t in (*plant.BY_NEED, *plant.BY_LOAD)}
    net = net or water.load(folder, plant={p.asset_id for p in pumps})
    volume = net.volume
    lift_from = dated.start_h(LIFT) if dated is not None and LIFT in dated.weeks else math.inf
    if lift is None and lift_from < hours:
        lift = highlift.load(folder, [p.asset_id for p in pumps if p.kind == "high-lift pump"], types["high-lift pump"]["nominal_m3h"])
    total_rate = sum(f["rate"] for f in FAULTS.values()) / 8760.0
    for p in pumps:
        can = faults and (fault_assets is None or p.asset_id in fault_assets)
        p.next_onset = p.rng.expovariate(total_rate) if can else math.inf
    if stood is None and core.start_h(dated, "standing") < hours:
        stood = standing.load(co.package)
    for p in pumps:
        p.stood = (stood or {}).get(p.asset_id, (None, 0.0))[1]
    stations = {}
    for p in by_type["booster pump"]:
        stations.setdefault(real.unit(p.asset_id), []).append(p)
    served = net.served({p.asset_id: real.unit(p.asset_id) for p in pumps})   # {station: the zone behind it}
    setpoint, week = co.fact("storage setpoint (share)"), 0
    keys = {"running first": lambda p: not p.running, "duty first": lambda p: p.duty != "duty", "fewest hours": lambda p: p.hours}

    def control(t):
        return (co.fact("which pump runs", t), co.fact("days between pump swaps", t), co.fact("backwash starts (hour)", t), co.fact("backwash length (hours)", t))
    rule, swap_days, wash_starts, wash_h = control(0.0)
    V = setpoint * volume
    n_steps = int(round(hours / dt))
    normal = {t: (d["current_a"], d["vibration_mm_s"], d["temperature_c"]) for t, d in types.items()}
    mc = None
    zones_from, chlorine_from, pipes_from = (dated.start_h(n) if dated is not None and n in dated.weeks else math.inf for n in (WATER, CHLORINE, PIPES))

    def there(p, t):
        return t < gone.get(p.asset_id, math.inf)

    def out(p, t):
        a, b = forced.get(p.asset_id, (None, None))
        return not there(p, t) or (a is not None and a <= t < b) or p.refused or p.held or p.tripped(t) or (mc is not None and mc.at_work(p, t))

    def refuses(p, t):
        """The control system asks a pump that stands to start."""
        return mc is not None and not p.running and mc.refuses(p, t)

    for k in range(n_steps):
        t = k * dt
        ts = start + timedelta(hours=t)
        if t // 168 != week:
            week = t // 168
            setpoint = co.fact("storage setpoint (share)", t)
            rule, swap_days, wash_starts, wash_h = control(t)
        if t >= res.core_from and faults:
            if mc is None:
                mc = core.Core(pumps, seed, res.truth, co=co, repair_delay=repair_delay, start=t, cast=cast, people=people, stood=stood, facts=facts, goods=goods, power=power, stop_list=res.stops,
                               starts={s: core.start_h(dated, s) for s in core.STEPS},
                               installed=real.installed)
                res.pms, res.checks, res.core = mc.pms, mc.checks, mc
                for i, p in enumerate(pumps):
                    if p.fault:
                        mc.adopt(i, p.fault, next(e for e in reversed(res.truth) if e["asset_id"] == p.asset_id))
                        p.fault = None
            mc.step(t, dt)
        for p in [p for p in pumps if there(p, t)] if mc is None else ():
            if p.fault and t >= p.fault["repair"]:
                p.fault = None
                p.next_onset = t + p.rng.expovariate(total_rate) if p.next_onset != math.inf else math.inf
            if p.fault is None and t >= p.next_onset:
                name = p.rng.choices(list(FAULTS), [f["rate"] for f in FAULTS.values()])[0]
                cfg = FAULTS[name]
                dur = p.rng.uniform(*cfg["days"]) * 24
                delay = p.rng.uniform(4, 48)
                if repair_delay is not None:
                    delay = repair_delay(p.asset_id, name, t + dur, delay)
                repair = t + dur + delay if reactive_repair else math.inf
                p.fault = {"type": name, "onset": t, "dur": dur, "repair": repair}
                res.truth.append({"asset_id": p.asset_id, "type": name, "onset_h": round(t, 2),
                                  "fail_h": round(t + dur, 2) if cfg["trips"] else None, "dur_h": round(dur, 2),
                                  "repair_h": None if repair == math.inf else round(repair, 2)})

        dem = demand(ts, works) * (1 + 0.02 * noise.standard_normal())
        zoned = t >= zones_from
        # production follows what leaves the reservoirs; nobody can measure what a dry zone would have used
        leaving = dem if not zoned or res.zones is None else left_h
        target = max(0.0, leaving + (setpoint * volume - V) / works.refill_h)

        swap = swap_days > 0 and k > 0 and int(t // (24 * swap_days)) != int((t - dt) // (24 * swap_days))
        order = [keys[r] for r in rule if not (swap and r == "running first")]

        def rank(p):
            """Whose turn it is, by the company's rule. At a planned swap the running pump gets no priority."""
            return tuple(f(p) for f in order)

        def dispatch(group, want, nominal):
            avail = [p for p in group if not out(p, t)]
            avail.sort(key=rank)
            flows, left = {}, want
            for p in avail:
                q = min(nominal * p.capmult(t), left) if left > 1 else 0.0
                if q > 0.02 * nominal and refuses(p, t):
                    continue
                flows[p.asset_id] = q
                left -= q
            return flows

        def lifted(group, want, surface):
            """As dispatch, but each pump's largest flow follows the head, and the head the flow."""
            up = sorted((p for p in group if not out(p, t)), key=rank)
            asked = set()
            while True:
                head = lift.solve(surface, want, {p.asset_id: p.capmult(t) for p in up})
                flows, left = {}, want
                for p in up:
                    q = min(lift.most(p.asset_id, p.capmult(t), head), left) if left > 1e-9 else 0.0   # all that is asked, or the head would be wrong
                    if p.asset_id not in asked and q > 0.02 * lift.nominal:
                        asked.add(p.asset_id)
                        if refuses(p, t):
                            up.remove(p)   # the others then have the pipe to themselves: solve again
                            break
                    flows[p.asset_id] = q
                    left -= q
                else:
                    return flows

        surface = net.nodes[net.store]["ground_m"] + net.depth * V / volume if t >= lift_from else None
        if surface is None:
            hl = dispatch(by_type["high-lift pump"], target, types["high-lift pump"]["nominal_m3h"])
        else:
            hl = lifted(by_type["high-lift pump"], target, surface)
        # there is no tank between the two pump halls: the intake takes what can be passed on, and nothing vanishes in between
        raw = dispatch(by_type["raw water pump"], (sum(hl.values()) if zoned else target) / (1 - works.process), types["raw water pump"]["nominal_m3h"])
        raw_total = sum(raw.values())
        hl_total = sum(hl.values())
        delivered = min(hl_total, raw_total * (1 - works.process))
        scale = delivered / hl_total if hl_total > 0 else 0.0
        turn = {sid: sorted([p for p in group if not out(p, t)], key=rank) for sid, group in stations.items()}
        n_duty = {sid: sum(1 for p in group if p.duty == "duty") for sid, group in stations.items()}
        for sid, group in turn.items():
            n = 0
            for p in list(group):
                if n < n_duty[sid]:
                    if refuses(p, t):
                        group.remove(p)   # the next one is asked at once
                    else:
                        n += 1
        washing = any(0 <= ts.hour + ts.minute / 60 - s < wash_h for s in wash_starts)
        for p in by_type["dosing pump"] + (by_type["backwash pump"] + by_type["blower"] if washing else []):
            if not out(p, t):
                refuses(p, t)
        if zoned:
            if res.zones is None:
                res.zones = Zones(net, V, works.process)
            on = {p.asset_id: p.capmult(t) for sid in turn for p in turn[sid][:n_duty[sid]]}
            if t >= pipes_from and res.zones.pipes is None:
                res.zones.pipes = pipes.Pipes(res.zones.net, *(mains or pipes.load(res.zones.net, folder, year=start.year)), seed, start=start, t0=t)
            if t >= chlorine_from and res.zones.chlorine is None:
                res.zones.add_chlorine(dose or water.dosing("chlorine", folder, plant={p.asset_id for p in pumps}), V, works.mean)
            doses = {p.asset_id: p.capmult(t) for p in by_type["dosing pump"] if not out(p, t)}
            f, keep_up, V, _ = res.zones.step(t, dt, V, delivered, dem, on, doses)
            if mc is not None and mc.approved is not None:
                mc.approved.listen(t, {place: f.pressure[z] for place, z in served.items()})
            # what the company can tell: how much leaves the reservoirs, and whether they ran dry. Not who got it.
            short = f.out * (1 - keep_up)
            dem = left_h = f.out
        else:
            V += (delivered - dem) * dt
            short = 0.0
            if V < 0:
                short = -V / dt
                V = 0.0
            V = min(V, volume)
        res.shortfall_m3 += short * dt
        res.demand_m3 += dem * dt
        res.short_steps += 1 if short > 1 else 0
        res.steps += 1

        loads = {}
        for p in by_type["raw water pump"]:
            loads[p.asset_id] = raw.get(p.asset_id, 0) / types["raw water pump"]["nominal_m3h"]
        head = lift.head(surface, delivered) if surface is not None else None   # the friction of the water that flows
        harder, turning = set(), {}   # pumps whose load is not flow alone, and whether they run
        for p in by_type["high-lift pump"]:
            q = hl.get(p.asset_id, 0) * scale
            if head is None:
                loads[p.asset_id] = q / types["high-lift pump"]["nominal_m3h"]
            else:
                loads[p.asset_id] = lift.load(p.asset_id, q, head)
                harder.add(p.asset_id)
                turning[p.asset_id] = q > 0.02 * lift.nominal
        for sid, avail in turn.items():
            for j, p in enumerate(avail):
                if zoned:
                    loads[p.asset_id] = f.pump[p.asset_id] * keep_up / res.zones.net.nominal[p.asset_id]
                else:
                    loads[p.asset_id] = types["booster pump"]["load"] * (dem * net.zones[served[sid]] / works.mean) if j < n_duty[sid] else 0.0
        h = ts.hour + ts.minute / 60
        backwash = any(0 <= h - s < wash_h for s in wash_starts)
        for p in pumps:
            if p.kind == "dosing pump":
                loads[p.asset_id] = types[p.kind]["load"] if not out(p, t) else 0.0
            elif p.kind in ("backwash pump", "blower"):
                loads[p.asset_id] = types[p.kind]["load"] if backwash and not out(p, t) else 0.0

        for p in pumps:
            load = min(math.inf if p.asset_id in harder else 1.0, max(0.0, loads.get(p.asset_id, 0.0)))
            on = turning.get(p.asset_id, load > 0.02)
            p.starts += on and not p.running
            p.running = on
            p.stood = 0.0 if p.running else p.stood + dt / 24
            if p.running:
                p.hours += dt
        if k % record_every == 0:
            if zoned:
                res.zones.record(t)
            res.t.append(t)
            for p in pumps:
                load = min(math.inf if p.asset_id in harder else 1.0, max(0.0, loads.get(p.asset_id, 0.0)))
                i0, v0, t0 = normal[p.kind]
                n = 1 + 0.03 * noise.standard_normal()
                if p.running:
                    cur = i0 * (0.55 + 0.45 * load) * (1 + 0.35 * p.sev(t, "winding")) * n
                    vib = v0 * (1 + 0.4 * load) * (1 + 4 * p.sev(t, "bearing") ** 2 + 0.8 * p.sev(t, "blockage")) * n
                    tmp = 20 + (t0 - 20) * (0.4 + 0.6 * load) + 30 * p.sev(t, "seal") + 2 * noise.standard_normal()
                else:
                    cur, vib, tmp = 0.0, 0.1 * abs(n), 22 + 2 * noise.standard_normal()
                if not there(p, t):   # drawn all the same, so that no other machine's readings move
                    cur, vib, tmp = 0.0, 0.0, 0.0
                res.put((p.asset_id, "current_a"), cur)
                res.put((p.asset_id, "vib_rms_mm_s"), vib)
                res.put((p.asset_id, "temp_c"), tmp)
                res.put((p.asset_id, "running"), 1.0 if p.running else 0.0)
                if p.kind in ("raw water pump", "high-lift pump"):
                    q = (raw if p.kind == "raw water pump" else hl).get(p.asset_id, 0.0)
                    res.put((p.asset_id, "flow_m3h"), q * (scale if p.kind == "high-lift pump" else 1.0))
            res.put((site, "demand_m3h"), dem)
            res.put((site, "delivered_m3h"), delivered)
            res.put((site, "storage_pct"), 100 * V / volume)
            res.put((site, "shortfall_m3h"), short)
    if res.zones is not None:
        res.zones.close()
    return res


def check_run(res):
    """Return problems found in a run; empty means the output is well formed."""
    bad = []
    t = np.array(res.t)
    if len(t) > 1:
        d = np.diff(t)
        if not np.allclose(d, d[0], atol=1e-6):
            bad.append("time gap or irregular step")
    for key, v in res.series.items():
        a = np.array(v)
        if len(a) != len(t):
            bad.append(f"{key}: length differs from time")
        if not np.all(np.isfinite(a)):
            bad.append(f"{key}: NaN or inf")
        if key[1] in ("flow_m3h", "delivered_m3h", "demand_m3h", "current_a") and np.any(a < 0):
            bad.append(f"{key}: negative value")
        if key[1] == "storage_pct" and (np.any(a < 0) or np.any(a > 100)):
            bad.append(f"{key}: outside 0 to 100 %")
    return bad
