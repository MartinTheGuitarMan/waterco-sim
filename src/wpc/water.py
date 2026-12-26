"""The engine for water: flows and pressures in a pipe network, from WNTR's EPANET 2.2. Knows no company.

One narrow interface: Water(network).solve(level, capacity, demand) -> Flow. The network comes from the package's files (load).
A steady solution per step; how much is stored is the caller's to keep. Stopped pumps and dead ends are left out of the
network, because EPANET lets a trickle through both. Checks: decisions/failures-reach-the-water-acceptance.md.
"""
import csv
import ctypes
import hashlib
import math
import tempfile
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path

from wntr.epanet.toolkit import ENepanet

from . import package

ROOT, FOLDER = package.ROOT, package.PLANT
NODES, LINKS = "nodes.csv", "links.csv"
DOSING, SUBSTANCES = "dosing.csv", "substances.csv"
DOSING_FIELDS, SUBSTANCE_FIELDS = ["pump", "substance", "share_of_flow", "set_mg_l", "note"], ["substance", "decay_per_day", "note"]
NODE_FIELDS = ["node", "kind", "ground_m", "demand_share", "volume_m3", "depth_m", "note"]
LINK_FIELDS = ["link", "kind", "from", "to", "length_m", "diameter_mm", "roughness", "pumps", "pump_m3h", "pump_head_m", "note"]
FULL_SUPPLY_M = 15.0      # pressure at which taps give all that is asked; below it the flow falls with the square root (Wagner). Invented
LEAK, HALVES = "leak in ", (", first half", ", second half")
KEEP = 48                 # networks kept ready, one for each set of running pumps and leaking pipes
BASEDEMAND, INFLOW, PRESSURE, HEAD, FLOW, EMITTER = 1, 9, 11, 0, 8, 3   # EPANET's codes


class NetworkError(ValueError):
    pass


class EngineError(RuntimeError):
    pass


@dataclass
class Flow:
    out: float        # m3/h that leaves the store
    supply: dict      # zone -> m3/h
    pressure: dict    # zone -> m
    pump: dict        # pump -> m3/h
    pipe: dict        # pipe -> m3/h, below zero against the way it is written; a leaking pipe is there as its two halves
    leak: dict = field(default_factory=dict)   # leaking pipe -> m3/h
    net: object = None   # the network these flows belong to, with its leaks


class Network:
    def __init__(self, nodes, links):
        self.nodes, self.links = nodes, links
        self.store = next(n for n, r in nodes.items() if r["kind"] == "store")
        self.volume, self.depth = nodes[self.store]["volume_m3"], nodes[self.store]["depth_m"]
        self.zones = {n: r["demand_share"] for n, r in nodes.items() if r["kind"] == "zone"}
        self.pipes = [k for k, r in links.items() if r["kind"] == "pipe"]
        self.pumps = {p: k for k, r in links.items() for p in r["pumps"]}   # pump -> its station
        self.nominal = {p: links[k]["pump_m3h"] for p, k in self.pumps.items()}

    def served(self, unit_of):
        """{unit: the zone its pumps push water to}. unit_of = {pump: the unit it stands in}."""
        out = {}
        for p, k in self.pumps.items():
            at = self.links[k]["to"]
            while at not in self.zones:
                at = next(r["to"] for r in self.links.values() if r["from"] == at)
            out[unit_of[p]] = at
        return out

    def with_leaks(self, pipes):
        """The same network with a hole half way along these pipes: each becomes two halves with a node between them."""
        if not pipes:
            return self
        nodes, links = dict(self.nodes), {}
        for k, r in self.links.items():
            if k not in pipes:
                links[k] = r
                continue
            mid, half = LEAK + k, dict(r, length_m=r["length_m"] / 2)
            nodes[mid] = dict(kind="leak", ground_m=(self.nodes[r["from"]]["ground_m"] + self.nodes[r["to"]]["ground_m"]) / 2)
            links[k + HALVES[0]], links[k + HALVES[1]] = dict(half, to=mid), dict(half, **{"from": mid})
        return Network(nodes, links)

    def reached(self, running):
        """Nodes with an open way from the store."""
        seen, todo = {self.store}, [self.store]
        ways = [(r["from"], r["to"], r["kind"] == "pipe") for r in self.links.values() if r["kind"] == "pipe" or running & set(r["pumps"])]
        while todo:
            at = todo.pop()
            for a, b, both in ways:
                for x, y in ((a, b), (b, a)) if both else ((a, b),):
                    if x == at and y not in seen:
                        seen.add(y)
                        todo.append(y)
        return seen

    def flowing(self, running):
        """(nodes, links) where water can move: reached, and on the way to a zone. Nothing flows into a dead end, but a leak is none."""
        on = self.reached(running)
        ways = {k: {r["from"], r["to"]} for k, r in self.links.items() if {r["from"], r["to"]} <= on and (r["kind"] == "pipe" or running & set(r["pumps"]))}
        while ends := [n for n in on if self.nodes[n]["kind"] == "junction" and sum(n in w for w in ways.values()) < 2]:
            on = on - set(ends)
            ways = {k: w for k, w in ways.items() if w <= on}
        return on, set(ways)


def _rows(path, fields, name):
    if not path.is_file():
        raise NetworkError(f"{FOLDER}/{name} is missing")
    with open(path, newline="") as f:
        r = csv.DictReader(f)
        if r.fieldnames != fields:
            raise NetworkError(f"{FOLDER}/{name}: the first line must be {','.join(fields)}")
        return [{k: (v or "").strip() for k, v in x.items()} for x in r]


def load(folder=ROOT / FOLDER, plant=None):
    """The network, checked; every problem is reported at once. plant = pump ids that exist, if they should be compared."""
    folder, bad, nodes, links = Path(folder), [], {}, {}

    def num(row, key, where, low=0.0):
        try:
            x = float(row[key])
        except ValueError:
            x = float("nan")
        if not x > low and not (low == 0.0 and x == 0.0 and key == "ground_m"):
            bad.append(f"{where}: {key} must be a number above {low:g}, not {row[key]!r}")
        return x

    for r in _rows(folder / NODES, NODE_FIELDS, NODES):
        n, k = r["node"], r["kind"]
        if n in nodes:
            bad.append(f"{n}: there twice")
        if k not in ("store", "junction", "zone"):
            bad.append(f"{n}: kind must be store, junction or zone, not {k!r}")
        need = {"store": ["ground_m", "volume_m3", "depth_m"], "zone": ["ground_m", "demand_share"]}.get(k, ["ground_m"])
        nodes[n] = dict(kind=k, **{x: num(r, x, n) for x in need})
    for r in _rows(folder / LINKS, LINK_FIELDS, LINKS):
        n, k = r["link"], r["kind"]
        if n in links:
            bad.append(f"{n}: there twice")
        if k not in ("pipe", "station"):
            bad.append(f"{n}: kind must be pipe or station, not {k!r}")
        for end in ("from", "to"):
            if r[end] not in nodes:
                bad.append(f"{n}: no node called {r[end]!r}")
        need = ["length_m", "diameter_mm", "roughness"] if k == "pipe" else ["pump_m3h", "pump_head_m"]
        pumps = [p.strip() for p in r["pumps"].split(";") if p.strip()]
        if k == "station" and not pumps:
            bad.append(f"{n}: a station without pumps")
        links[n] = dict(kind=k, pumps=pumps, **{e: r[e] for e in ("from", "to")}, **{x: num(r, x, n) for x in need})
    every = [p for r in links.values() for p in r["pumps"]]
    bad += [f"{p}: in two stations" for p in sorted({p for p in every if every.count(p) > 1})]
    if plant is not None:
        bad += [f"{p}: no such pump in the plant" for p in every if p not in plant]
    if sum(1 for r in nodes.values() if r["kind"] == "store") != 1:
        bad.append("needs exactly one store")
    shares = sum(r.get("demand_share", 0) for r in nodes.values())
    if not abs(shares - 1) < 1e-9:
        bad.append(f"the zones' shares of the demand add up to {shares:g}, not 1")
    if not bad:
        net = Network(nodes, links)
        bad += [f"{z}: cannot be reached with every pump running" for z in net.zones if z not in net.reached(set(every))]
    if bad:
        raise NetworkError(f"{FOLDER}/: " + "; ".join(bad))
    return net


@dataclass
class Dosing:
    decay_per_day: float
    pumps: dict       # pump -> (share of the water it treats, set dose in mg/L)


def dosing(substance, folder=ROOT / FOLDER, plant=None):
    """Who adds a substance and how fast it fades, checked like the network."""
    folder, bad, pumps, fades = Path(folder), [], {}, None

    def num(r, key, where):
        try:
            x = float(r[key])
        except ValueError:
            x = float("nan")
        if not 0 <= x < float("inf"):
            bad.append(f"{where}: {key} must be a number from 0 up, not {r[key]!r}")
        return x

    for r in _rows(folder / DOSING, DOSING_FIELDS, DOSING):
        if r["substance"] == substance:
            if r["pump"] in pumps:
                bad.append(f"{r['pump']}: there twice")
            if plant is not None and r["pump"] not in plant:
                bad.append(f"{r['pump']}: no such pump in the plant")
            pumps[r["pump"]] = (num(r, "share_of_flow", r["pump"]), num(r, "set_mg_l", r["pump"]))
    for r in _rows(folder / SUBSTANCES, SUBSTANCE_FIELDS, SUBSTANCES):
        if r["substance"] == substance:
            fades = num(r, "decay_per_day", substance)
    if fades is None:
        bad.append(f"no decay rate for {substance}")
    if not abs(sum(s for s, _ in pumps.values()) - 1) < 1e-9:
        bad.append(f"the shares of the water that get {substance} add up to {sum(s for s, _ in pumps.values()):g}, not 1")
    if bad:
        raise NetworkError(f"{FOLDER}/: " + "; ".join(bad))
    return Dosing(fades, pumps)


def short(data):
    return hashlib.sha256(data).hexdigest()[:16]


def fingerprint(root=ROOT, files=(NODES, LINKS), folder=FOLDER):
    """{file: short name for what is in it now}, for the package files that weeks have run with."""
    out = {}
    for name in files:
        path = Path(root) / folder / name
        if not path.is_file():
            raise NetworkError(f"{path.relative_to(root)} is missing")
        out[name] = short(path.read_bytes())
    return out


class _Solved:
    """One EPANET project: the network that is left when only these pumps run."""

    def __init__(self, net, running):
        self.net, (on, ways) = net, net.flowing(running)
        self.pumps, self.zones = [p for p in net.pumps if p in running and net.pumps[p] in ways], [z for z in net.zones if z in on]
        name = {n: f"N{i}" for i, n in enumerate(net.nodes)}
        L = ["[JUNCTIONS]"] + [f"{name[n]} {net.nodes[n]['ground_m']} 0" for n in net.nodes if n in on and n != net.store]
        L += ["[RESERVOIRS]", f"{name[net.store]} {net.nodes[net.store]['ground_m']}", "[PIPES]"]
        pipes = {k: f"L{i}" for i, k in enumerate(net.links) if net.links[k]["kind"] == "pipe" and k in ways}
        for k, i in pipes.items():
            r = net.links[k]
            L.append(f"{i} {name[r['from']]} {name[r['to']]} {r['length_m']} {r['diameter_mm']} {r['roughness']} 0 Open")
        curves = ["[CURVES]"]
        L.append("[PUMPS]")
        for i, p in enumerate(self.pumps):
            r = net.links[net.pumps[p]]
            L.append(f"P{i} {name[r['from']]} {name[r['to']]} HEAD C{i}")
            curves += [f"C{i} {q} {h}" for q, h in zip(*self.curve(p, 1.0))]
        L += curves + ["[OPTIONS]", "UNITS CMH", "HEADLOSS H-W", "ACCURACY 1e-5", "TRIALS 200", "DEMAND MODEL PDA", "MINIMUM PRESSURE 0",
                       f"REQUIRED PRESSURE {FULL_SUPPLY_M}", "PRESSURE EXPONENT 0.5", "[TIMES]", "DURATION 0", "[REPORT]", "STATUS NO", "SUMMARY NO", "[END]"]
        self.e = None
        if not ways:
            return
        self.tmp = tempfile.TemporaryDirectory(prefix="water-")
        f = Path(self.tmp.name)
        (f / "n.inp").write_text("\n".join(L) + "\n")
        self.e = ENepanet(str(f / "n.inp"), str(f / "n.rpt"), str(f / "n.bin"))
        self.e.ENopen()
        self.e.ENopenH()
        self.at = {n: self.e.ENgetnodeindex(name[n]) for n in on}
        self.link = {p: self.e.ENgetlinkindex(f"P{i}") for i, p in enumerate(self.pumps)}
        # the store's own border: every link that touches it, with the sign of "out"
        self.flows = {k: self.e.ENgetlinkindex(i) for k, i in pipes.items()}
        self.leaks = [n for n in on if net.nodes[n]["kind"] == "leak"]
        self.border = [(self.e.ENgetlinkindex(i), 1 if net.links[k]["from"] == net.store else -1) for k, i in pipes.items()
                       if net.store in (net.links[k]["from"], net.links[k]["to"])]
        self.border += [(self.link[p], 1) for p in self.pumps if net.links[net.pumps[p]]["from"] == net.store]
        self.worn = dict.fromkeys(self.pumps, 1.0)

    def curve(self, p, capacity):
        """A worn pump moves less water against the same head: its curve shrinks along the flow axis."""
        r = self.net.links[self.net.pumps[p]]
        return (0.0, r["pump_m3h"] * capacity, 2 * r["pump_m3h"] * capacity), (r["pump_head_m"] * 4 / 3, r["pump_head_m"], 0.0)

    def solve(self, head, capacity, demand, holes, discharge):
        e, three = self.e, ctypes.c_double * 3
        e.ENsetnodevalue(self.at[self.net.store], HEAD, head)
        for z in self.zones:
            e.ENsetnodevalue(self.at[z], BASEDEMAND, demand[z])
        for n in self.leaks:   # q = Cd A sqrt(2 g p), as m3/h for one metre of pressure
            e.ENsetnodevalue(self.at[n], EMITTER, 3600 * discharge * holes[n[len(LEAK):]] * math.sqrt(2 * 9.81))
        for p in self.pumps:
            if capacity[p] != self.worn[p]:
                index = ctypes.c_int()
                q, h = self.curve(p, capacity[p])
                if e.ENlib.EN_getheadcurveindex(e._project, self.link[p], ctypes.byref(index)) or e.ENlib.EN_setcurve(e._project, index, three(*q), three(*h), 3):
                    raise EngineError(f"the engine did not take the curve of {p}")
                self.worn[p] = capacity[p]
        e.ENinitH(10)   # start every step from the same guess, so a step does not depend on the one before
        clock = ctypes.c_long()
        code = e.ENlib.EN_runH(e._project, ctypes.byref(clock))
        if code >= 100 or code in (1, 2):   # not solved, or not settled; 3 to 6 are remarks about a network that is solved
            raise EngineError(f"the engine found no solution (code {code})")
        zero = lambda what: dict.fromkeys(what, 0.0)
        return Flow(sum(s * e.ENgetlinkvalue(i, FLOW) for i, s in self.border),
                    zero(self.net.zones) | {z: e.ENgetnodevalue(self.at[z], INFLOW) for z in self.zones},
                    zero(self.net.zones) | {z: max(0.0, e.ENgetnodevalue(self.at[z], PRESSURE)) for z in self.zones},
                    zero(self.net.pumps) | {p: e.ENgetlinkvalue(i, FLOW) for p, i in self.link.items()},
                    zero(self.net.pipes) | {k: e.ENgetlinkvalue(i, FLOW) for k, i in self.flows.items()},
                    dict.fromkeys(holes, 0.0) | {n[len(LEAK):]: e.ENgetnodevalue(self.at[n], INFLOW) for n in self.leaks}, self.net)

    def pressure(self, node):
        return self.e.ENgetnodevalue(self.at[node], PRESSURE)

    def close(self):
        if self.e is None:
            return
        self.e.ENcloseH()
        self.e.ENclose()
        self.tmp.cleanup()


class Water:
    def __init__(self, net, discharge=0.75):
        self.net, self.discharge, self.ready, self.last = net, discharge, OrderedDict(), None

    def solve(self, level, capacity, demand, holes=None):
        """level = how full the store is (0 to 1); capacity = {running pump: 0 to 1, how much of its flow is left}; demand = {zone: m3/h};
        holes = {leaking pipe: m2}."""
        holes = holes or {}
        key = frozenset(capacity), frozenset(holes)
        if key not in self.ready:
            if len(self.ready) >= KEEP:
                self.ready.popitem(last=False)[1].close()
            self.ready[key] = _Solved(self.net.with_leaks(set(holes)), key[0])
        self.ready.move_to_end(key)
        s = self.last = self.ready[key]
        if s.e is None:
            zero = lambda what: dict.fromkeys(what, 0.0)
            return Flow(0.0, zero(self.net.zones), zero(self.net.zones), zero(self.net.pumps), zero(s.net.pipes), zero(holes), s.net)
        return s.solve(self.net.nodes[self.net.store]["ground_m"] + self.net.depth * level, capacity, demand, holes, self.discharge)

    def close(self):
        while self.ready:
            self.ready.popitem()[1].close()
