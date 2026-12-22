"""Matrix core v2: how pumps wear, and what maintenance does to them. Sim layer; the company never sees its state.

Design: docs/design/matrix-core-v2.md. Checks: decisions/matrix-core-step-1-acceptance.md. Every parameter is invented and
lives in ontology/sim.yaml. Random draws have their own streams, so nothing before a start week changes.
Ages follow Kijima's model II: a job multiplies the virtual age just before it. Defects come from the cumulative hazard,
so the result does not depend on the step length.
"""
import math
import random

import numpy as np

from . import company, ontology

STEPS = {1: "core-1-ageing"}
NOT_COMPARABLE = "Key figures from this week on are not comparable with earlier weeks."


def start_h(dated, step):
    """Start hour of a core step, or never if it is not on the list."""
    name = STEPS[step]
    return dated.start_h(name) if dated is not None and name in dated.weeks else math.inf


def note(dated, week):
    """The one line for the weekly report in a week (0-based) where the core changes."""
    return NOT_COMPARABLE if dated is not None and any(start_h(dated, s) == 168.0 * week for s in STEPS) else None


class Core:
    """pumps: objects with asset_id, kind, duty, defects (a dict this class fills: mode -> onset and duration)."""

    def __init__(self, pumps, seed, truth, co=None, repair_delay=None, onto=None, installed=None, start=0.0):
        self.o, self.co = onto or ontology.load(), co or company.load()
        self.pumps, self.truth, self.repair_delay, self.start = pumps, truth, repair_delay, start
        self.modes = list(self.o["modes"])
        m = [self.o["modes"][x] for x in self.modes]
        self.shape, self.life = np.array([x["shape"] for x in m], float), np.array([x["life_days"] for x in m], float)
        self.idle = self.o["work"]["standing_day_counts"]
        self.rng = [random.Random(f"core {seed} {p.asset_id}") for p in pumps]
        self.work_rng = random.Random(f"core work {seed}")
        n, k = len(pumps), len(self.modes)
        self.age, self.cum, self.free = np.zeros((n, k)), np.zeros((n, k)), np.ones((n, k), bool)
        self.limit = np.array([[r.expovariate(1.0) for _ in range(k)] for r in self.rng])
        for i, (p, r) in enumerate(zip(pumps, self.rng)):
            old = min(1.0, max(0.0, (2027 - (installed or {}).get(p.asset_id, 2010)) / 33))
            for j, mode in enumerate(self.modes):
                self.age[i, j] = self.life[j] * r.uniform(0.1, 0.5) * (0.7 + 0.6 * old)
                self.free[i, j] = mode in self.o["pump_types"][p.kind]["modes"]
        self.order = {p.asset_id: n for n, p in enumerate(sorted(pumps, key=lambda p: p.asset_id))}
        self.open, self.pms, self.hours, self.exposed = [], [], [], 0.0
        self.last_pm = {}
        self._pm_day = -1

    # what happens to a pump
    def plant(self, i, j, t, planted=False):
        """A defect begins. It is worse day by day until it has fully developed."""
        mode, p, r = self.modes[j], self.pumps[i], self.rng[i]
        dur = r.uniform(*self.o["modes"][mode]["develops_days"]) * 24
        d = dict(i=i, j=j, onset=t, dur=dur, repair=None, base=r.uniform(4, 48), rec=dict(
            asset_id=p.asset_id, type=mode, onset_h=round(t, 2), fail_h=None, dur_h=round(dur, 2), repair_h=None, planted=planted))
        self.free[i, j] = False
        p.defects[mode] = d
        self.open.append(d)
        self.truth.append(d["rec"])
        return d

    def adopt(self, i, fault, rec):
        """A fault from before the start week keeps its course and its planned repair."""
        j = self.modes.index(fault["type"])
        d = dict(i=i, j=j, onset=fault["onset"], dur=fault["dur"], repair=fault["repair"], base=0.0, rec=rec)
        self.free[i, j] = False
        self.pumps[i].defects[fault["type"]] = d
        self.open.append(d)

    def quality(self, job, t, person=None):
        """Was the job done well? The one place that decides it; step 3 lets the person matter."""
        return "poor" if self.work_rng.random() < self.o["work"]["done_badly"] else "good"

    def work(self, i, job, t, person=None):
        """What a finished job does to the pump: age off, and sometimes a new defect."""
        spec, q = self.o["jobs"][job], self.quality(job, t, person)
        for m in spec["renews"]:
            self.age[i, self.modes.index(m)] *= spec["age_left"][q]
        self.hours.append((t, spec["hours"], job))
        if self.work_rng.random() < self.o["work"]["plants_a_defect"][q]:
            j = self.work_rng.randrange(len(self.modes))
            if self.free[i, j]:
                self.plant(i, j, t, planted=True)
        return q

    def close(self, d, t):
        i, j = d["i"], d["j"]
        self.open.remove(d)
        self.pumps[i].defects.pop(self.modes[j])
        self.free[i, j], self.cum[i, j], self.limit[i, j] = True, 0.0, self.rng[i].expovariate(1.0)
        d["rec"]["repair_h"] = round(d["repair"], 2) if d["repair"] is not None else round(t, 2)
        d["rec"]["quality"] = self.work(i, self.o["modes"][self.modes[j]]["repaired_by"], t)

    def stopped(self, i, t):
        return any(self.o["modes"][m]["stops_the_pump"] and t >= d["onset"] + d["dur"] for m, d in self.pumps[i].defects.items())

    # one step of time
    def step(self, t, dt):
        for d in list(self.open):
            fail = d["onset"] + d["dur"]
            if d["repair"] is None and t >= fail:
                if self.o["modes"][self.modes[d["j"]]]["stops_the_pump"]:
                    d["rec"]["fail_h"] = round(fail, 2)
                delay = d["base"] if self.repair_delay is None else self.repair_delay(self.pumps[d["i"]].asset_id, self.modes[d["j"]], fail, d["base"])
                d["repair"] = fail + delay
            if d["repair"] is not None and t >= d["repair"]:
                self.close(d, t)
        self.preventive(t)
        run = np.array([1.0 if p.running else self.idle for p in self.pumps])
        for d in self.open:
            if d["repair"] is not None and self.stopped(d["i"], t):
                run[d["i"]] = 0.0
        grow = run[:, None] * self.free * dt / 24
        before = self.age
        self.age = before + grow
        self.cum += (self.age / self.life) ** self.shape - (before / self.life) ** self.shape
        self.exposed += float(grow.sum()) / 365 / len(self.modes)
        for i, j in zip(*np.where(self.free & (self.cum >= self.limit))):
            self.plant(int(i), int(j), t)

    def preventive(self, t):
        """PM on the company's calendar, one day at a time."""
        day = int((t - 10) // 24) if t >= 10 else -1
        while self._pm_day < day:
            self._pm_day += 1
            d = self._pm_day
            for i, p in enumerate(self.pumps):
                if company.pm_due(self.last_pm, self.order[p.asset_id], d, self.co) and d * 24 + 10 >= self.start:
                    self.pms.append(dict(asset_id=p.asset_id, due_h=d * 24 + 10, work_h=d * 24 + 10, quality=self.work(i, "PM", t)))


class _Pump:
    def __init__(self, asset_id, kind, duty):
        self.asset_id, self.kind, self.duty, self.running, self.defects = asset_id, kind, duty, duty != "standby", {}


def alone(seed, days, co=None, onto=None, step_h=24.0, n=None, fresh=False, **kw):
    """The core without the waterworks, for long runs: duty pumps run all the time unless they have stopped."""
    from . import assets
    rows = [r for r in assets.build() if r["level"] == "asset" and r["rotating"] == "yes"][:n]
    pumps, truth = [_Pump(r["asset_id"], r["asset_type"], r["duty"]) for r in rows], []
    c = Core(pumps, seed, truth, co=co, onto=onto, installed={r["asset_id"]: int(r["installed"]) for r in rows}, **kw)
    if fresh:
        c.age[:] = 0.0
    for k in range(int(days * 24 / step_h)):
        c.step(k * step_h, step_h)
    return c
