"""What standing still does to a machine: it can stick, and nobody knows until it is asked to start. Hidden truth.

Acceptance: decisions/a-standby-can-fail-acceptance.md. Numbers are in ontology/sim.yaml under "standing", all invented.
Every standstill has its own draw from the machine's own stream, so nothing else in a run moves, and the step length does not matter.
"""
import random
from pathlib import Path

from . import package, water

FILE, FIELDS = "standing.csv", ["asset_id", "machine", "standing_days", "without_load_days", "note"]
STUCK, NO_LOAD = "stuck", "no load"


def load(root=package.ROOT, onto=None):
    """How long each machine had stood on the first day: {asset id: (kind of machine, days, days without load)}."""
    from . import ontology
    o, out, bad = onto or ontology.load(), {}, []
    for r in water._rows(Path(root) / water.FOLDER / FILE, FIELDS, FILE):
        a, kind, days = r["asset_id"], r["machine"], []
        if a in out:
            bad.append(f"{a}: there twice")
        if kind not in (*o["pump_types"], *o["standing"]["machines"]):
            bad.append(f"{a}: the Matrix knows no machine {kind!r}")
        for c in ("standing_days", "without_load_days"):
            try:
                days.append(float(r[c] or 0))
            except ValueError:
                days.append(-1.0)
            if not days[-1] >= 0:
                bad.append(f"{a}: {c} must be a number from 0 up, not {r[c]!r}")
        out[a] = (kind, *days)
    if bad:
        raise water.NetworkError(f"{water.FOLDER}/{FILE}: " + "; ".join(bad))
    return out


class Machine:
    """Something that is no pump: it stands by, or somebody is sent to look at it. It has what a job needs to know."""

    def __init__(self, asset_id, kind):
        self.asset_id, self.kind, self.duty, self.running, self.refused, self.defects, self.starts = asset_id, kind, "standby", False, False, {}, 0


class Standing:
    def __init__(self, spec, pumps, seed, first=None):
        self.spec, self.first = spec, first or {}
        self.machines = list(pumps) + [Machine(a, k) for a, (k, *_) in self.first.items() if k in spec["machines"]]
        self.rng = [random.Random(f"core standing {seed} {m.asset_id}") for m in self.machines]
        self.clock = {STUCK: [getattr(m, "stood", None) for m in self.machines], NO_LOAD: [0.0] * len(self.machines)}   # days
        for i, m in enumerate(self.machines):
            _, stood, unloaded = self.first.get(m.asset_id, (None, 0.0, 0.0))
            if self.clock[STUCK][i] is None:
                self.clock[STUCK][i] = stood
            self.clock[NO_LOAD][i] = unloaded
        self.limit = {f: [r.expovariate(1.0) for r in self.rng] for f in (STUCK, NO_LOAD)}

    def tick(self, days):
        """Time passes. What ran is free, what stood has stood longer."""
        for i, m in enumerate(self.machines):
            if m.running:
                if self.clock[STUCK][i]:
                    self.restart(i, STUCK)
            else:
                self.clock[STUCK][i] += days
            self.clock[NO_LOAD][i] += days

    def restart(self, i, fault, left=0.0):
        """The clock starts again, with a new draw. left = the share of the days that stays."""
        self.clock[fault][i] *= left
        self.limit[fault][i] = self.rng[i].expovariate(1.0)

    def has(self, i, fault):
        """The one rule, whoever asks."""
        d = self.spec["faults"][fault]
        return d["effect"] * (self.clock[fault][i] / d["life_days"]) ** d["shape"] >= self.limit[fault][i]
