"""Something dissolved, on its way with the water: mixed in the store, in order through the pipes, fading as it goes. Knows no company.

The flows come from the engine (water.Flow); this only moves what the water carries, so that every step can be checked from outside.
First-order decay as in Rossman, Clark and Grayman (1994), bulk only. Checks: decisions/failures-reach-the-water-b-acceptance.md.
Amounts are in m3 times the concentration: with mg/L that is grams.
"""
import math
from collections import deque

from . import balance, water


class Carried:
    def __init__(self, net, what, decay_per_day, volume, at_first, zone_of=None):
        """at_first = the concentration everywhere when the run starts."""
        self.net, self.k, self.zone_of = net, decay_per_day / 24, zone_of or {}   # zone_of: where a pipe's leak is counted
        self.size = {n: math.pi * (r["diameter_mm"] / 2000) ** 2 * r["length_m"] for n, r in net.links.items() if r["kind"] == "pipe"}
        self.pipes = {n: deque([[v, v * at_first]]) for n, v in self.size.items()}   # parcels [m3, amount], upstream first out at the right
        self.store, self.level = volume * at_first, at_first
        self.books = balance.Books(what, self.total())
        self.at = dict.fromkeys(net.zones, at_first)   # what comes out of the tap; the last water that came, where none comes

    def total(self):
        return self.store + math.fsum(m for p in self.pipes.values() for _, m in p)

    @staticmethod
    def push(pipe, volume, amount):
        """New water in at the left; as much falls out at the right. Returns the amount that came out."""
        pipe.appendleft([volume, amount])
        out, left = 0.0, volume
        while left > 0 and pipe:
            v, m = pipe[-1]
            if v <= left:
                pipe.pop()
                out += m
                left -= v
            else:
                part = m * (left / v)
                pipe[-1] = [v - left, m - part]
                out += part
                break
        return out

    def cut(self, n):
        """A pipe that starts to leak half way: its water becomes two lots, each in its half."""
        whole, first, left = self.pipes.pop(n), deque(), self.size[n] / 2
        while left > 0 and whole:
            v, m = whole.popleft()
            if v > left:
                whole.appendleft([v - left, m - m * (left / v)])
                v, m = left, m * (left / v)
            first.append([v, m])
            left -= v
        self.pipes[n + water.HALVES[0]], self.pipes[n + water.HALVES[1]] = first, whole

    def join(self, n):
        a, b = (self.pipes.pop(n + h) for h in water.HALVES)
        a.extend(b)
        self.pipes[n] = a

    def step(self, t, dt, before, made, added, flow, share, over, after):
        """One step. The store held `before` m3, got `made` m3 with the amount `added`, gave flow.out for `share` of the step,
        lost `over` m3 at the brim and holds `after`."""
        net = flow.net or self.net
        for n in self.size:
            if n in net.links and n not in self.pipes:
                self.join(n)
            elif n not in net.links and n in self.pipes:
                self.cut(n)
        have = before + made * dt
        c = (self.store + added) / have if have > 0 else 0.0
        self.store = c * after
        waiting = {self.net.store: (flow.out * share * dt, c * flow.out * share * dt)}   # node -> [m3, amount] ready to go on
        # links in the order the water takes them: each when all that feeds its start has come
        moving = []
        for n, r in net.links.items():
            q = flow.pipe[n] if r["kind"] == "pipe" else sum(flow.pump[p] for p in r["pumps"])
            if q:
                moving.append((n, r["from"], r["to"], q) if q > 0 else (n, r["to"], r["from"], -q))
                if q < 0 and r["kind"] == "pipe":
                    self.pipes[n].reverse()
        turned = [n for n, _, _, _ in moving if flow.pipe.get(n, 0) < 0]
        todo = list(moving)
        while todo:
            ready = [x for x in todo if not any(y[2] == x[1] for y in todo)]
            if not ready:
                raise balance.ImbalanceError(f"{self.books.what} at hour {t:g}: the water runs in a ring")
            for n, a, b, q in ready:
                v, m = waiting.get(a, (0.0, 0.0))
                volume = q * share * dt
                amount = m / v * volume if v > 0 else 0.0
                if n in self.pipes:
                    amount = self.push(self.pipes[n], volume, amount)
                w, x = waiting.get(b, (0.0, 0.0))
                waiting[b] = (w + volume, x + amount)
            todo = [x for x in todo if x not in ready]
        for n in turned:
            self.pipes[n].reverse()
        gone = {}
        for z in self.net.zones:
            v, m = waiting.get(z, (0.0, 0.0))
            if v > 0:
                self.at[z] = m / v
            gone[z] = self.at[z] * flow.supply[z] * share * dt if v > 0 else 0.0
        for p in flow.leak or ():
            v, m = waiting.get(water.LEAK + p, (0.0, 0.0))
            name = "leak in " + self.zone_of[p]
            gone[name] = gone.get(name, 0.0) + (m / v * flow.leak[p] * share * dt if v > 0 else 0.0)
        # then it fades, everywhere at once
        keep = math.exp(-self.k * dt)
        held = self.total()
        self.store *= keep
        for p in self.pipes.values():
            for x in p:
                x[1] *= keep
        for z in self.net.zones:
            if not waiting.get(z, (0.0,))[0]:
                self.at[z] *= keep   # it stands still in the last pipe
        self.level = self.store / after if after > 0 else c
        self.books.step(t, {"added": added}, {**gone, "overflow": c * over, "decayed": -math.expm1(-self.k * dt) * held}, self.total())
