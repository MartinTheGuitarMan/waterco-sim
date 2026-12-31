"""The engine for the lift from the plant up to the store: pumps beside each other into one shared pipe. Knows no company.

The head is the height up to the water in the store plus the friction of the water that really flows, so flow and head are
solved together. The curve is the one `water.py` gives a booster pump. The numbers come from the package's file (load).
Checks: decisions/high-lift-pumps-feel-the-level-acceptance.md.
"""
import math
from pathlib import Path

from . import package, water

FILE = "high-lift.csv"
FIELDS = ["what", "head_m", "from_m", "length_m", "diameter_mm", "roughness", "note"]
PIPE = "pipe"
PIPE_NEEDS = ["from_m", "length_m", "diameter_mm", "roughness"]


class HighLift:
    def __init__(self, heads, nominal, from_m, length_m, diameter_mm, roughness):
        self.heads, self.nominal, self.from_m = heads, nominal, from_m   # heads = {pump: m it is built for}; nominal = m3/h at that head
        self.k = 10.667 * length_m / (roughness ** 1.852 * (diameter_mm / 1000) ** 4.871)   # Hazen-Williams, flow in m3/s

    def friction(self, q):
        return self.k * (q / 3600) ** 1.852

    def head(self, surface, q):
        """What the pumps work against when q m3/h flows and the water in the store stands at this height."""
        return surface - self.from_m + self.friction(q)

    def most(self, pump, capacity, head):
        """The largest flow of one pump against this head. A worn pump's curve shrinks along the flow."""
        return capacity * self.nominal * math.sqrt(max(0.0, 4 - 3 * head / self.heads[pump]))

    def load(self, pump, q, head):
        """Flow times head, over the same at the point the pump is built for."""
        return q * head / (self.nominal * self.heads[pump])

    def solve(self, surface, want, pumps):
        """The head when these pumps ({pump: capacity}) are asked for `want` together. Asked for less than they can give,
        the drives give what is asked; otherwise all run flat out and the head is where flow and friction agree."""
        asked = self.head(surface, want)
        if sum(self.most(p, c, asked) for p, c in pumps.items()) >= want:
            return asked
        low, high = self.head(surface, 0.0), asked
        while high - low > 1e-6:
            mid = (low + high) / 2
            if self.head(surface, sum(self.most(p, c, mid) for p, c in pumps.items())) > mid:
                low = mid
            else:
                high = mid
        return high


def load(folder=None, pumps=(), nominal=None):
    """The lift, checked; every problem is reported at once. pumps = the ids of the pumps that lift, each needs a row."""
    folder, bad, heads, pipe = Path(folder or package.at().plant), [], {}, None

    def num(r, key):
        try:
            x = float(r[key])
        except ValueError:
            x = float("nan")
        if not 0 < x < float("inf"):
            bad.append(f"{r['what']}: {key} must be a number above 0, not {r[key]!r}")
        return x

    for r in water._rows(folder / FILE, FIELDS, FILE):
        name = r["what"]
        if name in heads or (name == PIPE and pipe is not None):
            bad.append(f"{name}: there twice")
        elif name == PIPE:
            pipe = {k: num(r, k) for k in PIPE_NEEDS}
        elif name not in pumps:
            bad.append(f"{name}: no such pump among those that lift")
        else:
            heads[name] = num(r, "head_m")
    bad += [f"no row for {p}" for p in pumps if p not in heads]
    if pipe is None:
        bad.append(f"no row for the {PIPE}")
    if bad:
        raise water.NetworkError(f"{folder.name}/{FILE}: " + "; ".join(bad))
    return HighLift(heads, nominal, **pipe)
