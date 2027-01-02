"""Why a pump stops, beyond a worn part: a dip in the power, its own protection, a drive or a sensor. Sim layer only.

Acceptance: decisions/more-reasons-to-stop-acceptance.md. The numbers are in ontology/sim.yaml under "stops", all invented; how good the
power is at each place is the plant's own, in power.csv. Without that file the power is perfect. A stop that comes back by itself or by a
reset is a line on the list of stops; one that somebody has to go to is a fault with a job, like a standby that refused.
"""
from pathlib import Path

from . import package, water

FILE, FIELDS = "power.csv", ["place", "dips_per_year", "note"]
KIND = "trip"   # a stop that somebody goes to
BY_ITSELF, RESET, SITE = "by itself", "reset", "site"
DIP, DRIVE = "dip", "drive or sensor"
EVERY = ("blockage", "seal")   # the faults a pump's protection reacts to


def load(folder=None, places=None):
    """{place: dips a year}, checked. No file: no dips. places = ids that exist, if they should be compared."""
    path, out, bad = Path(folder or package.at().plant) / FILE, {}, []
    if not path.is_file():
        return out
    for r in water._rows(path, FIELDS, FILE):
        place = r["place"]
        try:
            rate = float(r["dips_per_year"])
        except ValueError:
            rate = -1.0
        if not 0 <= rate < float("inf"):
            bad.append(f"{place}: dips_per_year must be a number from 0 up, not {r['dips_per_year']!r}")
        if place in out:
            bad.append(f"{place}: there twice")
        if places is not None and place not in places:
            bad.append(f"{place}: no such place")
        out[place] = rate
    if bad:
        raise water.NetworkError(f"{path.parent.name}/{FILE}: " + "; ".join(bad))
    return out


def risk(spec, severity):
    """The chance per running day that the protection stops a pump with a fault this bad."""
    return spec["per_day_full"] * (max(0.0, min(1.0, severity) - spec["from"]) / (1 - spec["from"])) ** 2


class Stops:
    def __init__(self, core, feeds, since, list_):
        self.core, self.spec, self.rates, self.list = core, core.o["stops"], feeds, list_
        self.since, self.held = since, []   # (pump, hour it comes back, its line on the list)
        self.feed = {}   # pump number -> the place whose power it hangs on
        rows = core.real.rows
        for i, p in enumerate(core.pumps):
            at = p.asset_id
            while at is not None and at not in feeds:
                at = rows[at]["parent_id"] if at in rows else None
            if at is not None:
                self.feed[i] = at
        self.dips = {f: self.next_dip(f, 1, since) for f, r in sorted(feeds.items()) if r > 0}   # place -> (number, hour)
        self.built, self.limit, self.count = {}, {}, {}   # hazard so far, where it trips and how often it has, for each (pump, kind)

    def next_dip(self, feed, n, after):
        return n, after + self.core.luck.draw("dip", feed, n).expovariate(self.rates[feed] / 8760)

    def can(self, i, t):
        """Only a pump that runs can stop, and one that already stands stopped cannot stop again."""
        p, c = self.core.pumps[i], self.core
        return p.running and not p.held and c.there(i, t) and not c.stopped(i, t) and not c.at_work(p, t)

    def step(self, t, dt):
        for x in [x for x in self.held if x[1] <= t + 1e-9]:
            self.held.remove(x)
            x[0].held = False
            x[2]["back_h"] = round(t, 2)
        for feed in self.dips:
            n, hour = self.dips[feed]
            while hour <= t:
                for i, p in enumerate(self.core.pumps):
                    if self.feed.get(i) == feed and self.can(i, t) and self.core.luck.draw("dip trips", feed, n, p.asset_id).random() < self.spec["dip_stops_a_pump"]:
                        self.stop(i, DIP, t)
                n, hour = self.next_dip(feed, n + 1, hour)
            self.dips[feed] = n, hour
        for i, p in enumerate(self.core.pumps):
            for kind, cause in ((DRIVE, DRIVE), *((m, m) for m in EVERY)):
                if not self.can(i, t):
                    break
                if kind == DRIVE:
                    more = self.spec["drive_per_running_year"] * dt / 8760
                else:
                    d = p.defects.get(kind)
                    more = risk(self.spec["protection"][kind], (t - d["onset"]) / d["dur"]) * dt / 24 if d else 0.0
                if not more:
                    continue
                key = i, kind
                self.built[key] = self.built.get(key, 0.0) + more
                if key not in self.limit:
                    self.limit[key] = self.core.luck.draw("trip limit", p.asset_id, kind, self.count.get(key, 0)).expovariate(1.0)
                if self.built[key] >= self.limit[key]:
                    self.built[key], self.count[key] = 0.0, self.count.get(key, 0) + 1
                    del self.limit[key]
                    self.stop(i, cause, t)

    def stop(self, i, cause, t):
        p = self.core.pumps[i]
        dice = self.core.luck.draw("stop", *self.core.event("stop", p.asset_id))
        shares = self.spec["comes_back"]["protection" if cause in EVERY else cause]
        how = dice.choices((BY_ITSELF, RESET, SITE), [shares[k] for k in (BY_ITSELF, RESET, SITE)])[0]
        if how == SITE and not self.core.on(3, t):
            how = RESET   # before people do the jobs there is nobody to send
        p.held = True
        if how == SITE:
            self.core.tripped(i, cause, t)
            return
        line = dict(asset_id=p.asset_id, hour=round(t, 2), cause=cause, how=how, back_h=None)
        self.list.append(line)
        self.held.append((p, t + dice.uniform(*self.spec["wait_h"][how]), line))
