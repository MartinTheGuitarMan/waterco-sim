"""Pipes that age, leak and are mended. Knows no company: the pipes come from the package, the rest from the ontology.

The ageing is the core's (ageing.wear). A leak is a hole: the engine finds its flow and pressure. Checks: decisions/failures-reach-the-water-c-acceptance.md.
"""
import csv
import math
import random
from datetime import datetime
from pathlib import Path

from . import ageing, ontology, package, water

PIPES, SETTINGS = "pipes.csv", "settings.csv"
PIPE_FIELDS, SETTING_FIELDS = ["pipe", "zone", "material", "installed", "note"], ["setting", "value", "note"]
FIRST, LAST = "leak mended after a call, at the earliest (days)", "leak mended after a call, at the latest (days)"
YEAR = 365.25


def load(net, folder=None, onto=None, year=None):
    """({pipe: material, installed, zone}, (shortest, longest) days to a repair), checked against the network and the ontology."""
    o, bad, out = onto or ontology.load(), [], {}
    folder, year = Path(folder or package.at().plant), year or package.at().first_day.year
    for r in water._rows(folder / PIPES, PIPE_FIELDS, PIPES):
        p = r["pipe"]
        if p in out:
            bad.append(f"{p}: there twice")
        if p not in net.pipes:
            bad.append(f"{p}: no such pipe in the network")
        if r["material"] not in o["pipe_materials"]:
            bad.append(f"{p}: unknown material {r['material']!r}")
        if not r["zone"]:
            bad.append(f"{p}: no zone")
        if not (r["installed"].isdigit() and 1800 <= int(r["installed"]) <= year):
            bad.append(f"{p}: installed must be a year up to {year}, not {r['installed']!r}")
        out[p] = dict(material=r["material"], zone=r["zone"], installed=int(r["installed"]) if r["installed"].isdigit() else 0)
    bad += [f"{p}: no row" for p in net.pipes if p not in out]
    said = {r["setting"]: r["value"] for r in water._rows(folder / SETTINGS, SETTING_FIELDS, SETTINGS)}
    try:
        days = (float(said[FIRST]), float(said[LAST]))
        if not 0 <= days[0] <= days[1]:
            raise ValueError
    except (KeyError, ValueError):
        bad.append(f"{SETTINGS}: needs {FIRST!r} and {LAST!r}, the first not above the last")
    if bad:
        raise water.NetworkError(f"{folder.name}/: " + "; ".join(bad))
    return out, days


class Pipes:
    def __init__(self, net, pipes, days, seed, onto=None, start=None, t0=0.0):
        start = start or package.at().first_day
        self.o = onto or ontology.load()
        self.leak, self.net, self.what, self.days = self.o["leak"], net, pipes, days
        self.rng = {p: random.Random(f"pipe {seed} {p}") for p in pipes}
        km = {p: net.links[p]["length_m"] / 1000 for p in pipes}
        self.life = {p: self.o["pipe_materials"][d["material"]]["life_years"] * YEAR * km[p] ** (-1 / self.leak["shape"]) for p, d in pipes.items()}
        born = lambda d: (start - datetime(d["installed"], 7, 1)).days + t0 / 24
        self.age = {p: max(0.0, born(d)) for p, d in pipes.items()}
        self.hazard = dict.fromkeys(pipes, 0.0)
        self.limit = {p: r.expovariate(1.0) for p, r in self.rng.items()}
        self.open, self.truth = {}, []   # pipe -> the leak it has now; every leak there was
        self._day = None

    def hole(self, p, t):
        """m2, growing in a straight line to its full size."""
        d = self.open[p]
        return d["full_cm2"] * 1e-4 * min(1.0, (t - d["onset_h"]) / d["grows_h"])

    def holes(self, t):
        """{pipe: m2} of what is large enough to count."""
        return {p: a for p in self.open if (a := self.hole(p, t)) >= self.leak["counts_from_mm2"] * 1e-6}

    def step(self, t, dt):
        for p, d in list(self.open.items()):
            if d["mended_h"] is not None and t >= d["mended_h"]:
                del self.open[p]
                self.age[p] *= self.leak["age_left"]
                self.hazard[p], self.limit[p] = 0.0, self.rng[p].expovariate(1.0)
        for p in self.what:
            self.age[p], more = ageing.wear(self.age[p], dt / 24, self.life[p], self.leak["shape"])
            if p in self.open:
                continue
            self.hazard[p] += more
            if self.hazard[p] >= self.limit[p]:
                r = self.rng[p]
                lo, hi = self.leak["full_cm2"]
                self.open[p] = dict(pipe=p, zone=self.what[p]["zone"], onset_h=t, grows_h=24 * r.uniform(*self.leak["develops_days"]),
                                    full_cm2=math.exp(r.uniform(math.log(lo), math.log(hi))), called_h=None, mended_h=None, m3=0.0, most_m3h=0.0)
                self.truth.append(self.open[p])

    def flowed(self, t, dt, flows):
        """What the engine found: {pipe: m3/h}. Once a day a large leak may reach the street, and then somebody calls."""
        for p, q in flows.items():
            self.open[p]["m3"] += q * dt
            self.open[p]["most_m3h"] = max(self.open[p]["most_m3h"], q)
        day = t // 24
        if day != self._day:
            for p, q in flows.items():
                d, r = self.open[p], self.rng[p]
                if d["called_h"] is None and q >= self.leak["shows_from_m3h"] and r.random() < self.leak["shows_per_day"]:
                    d["called_h"], d["mended_h"] = t, t + 24 * r.uniform(*self.days)
            self._day = day
