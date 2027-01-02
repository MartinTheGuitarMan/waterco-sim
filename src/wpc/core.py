"""Matrix core v2: how pumps wear, and what maintenance does to them. Sim layer; the company never sees its state.

Design: docs/design/matrix-core-v2.md. Checks: decisions/matrix-core-step-1-acceptance.md. Every parameter is invented and
lives in ontology/sim.yaml. Random draws have their own streams, so nothing before a start week changes. From `luck-1-own` every draw but the
pump's own is named after its event (luck.py); before it, the shared dice are thrown in the old order.
Ages follow Kijima's model II: a job multiplies the virtual age just before it. Defects come from the cumulative hazard,
so the result does not depend on the step length.
"""
import math
import random
from collections import Counter

import numpy as np

from . import ageing, approved, checks, company, luck, ontology, skills, standing, stops, worklog

STEPS = {1: "core-1-ageing", 2: "core-2-noticing", 3: "core-3-people", 4: "core-4-parts", 5: "core-5-causes", "starts": "core-1-starts", "learning": "skills-1-learning", "standing": "core-6-standing", "stops": "core-7-stops", "luck": luck.START}
NOT_COMPARABLE = "Key figures from this week on are not comparable with earlier weeks."


def start_h(dated, step):
    """Start hour of a core step, or never if it is not on the list."""
    name = STEPS[step]
    return dated.start_h(name) if dated is not None and name in dated.weeks else math.inf


def note(dated, week):
    """The one line for the weekly report in a week (0-based) where the core changes."""
    physics = [n for n in dated.weeks if n.startswith(("core-", "water-"))] if dated is not None else []
    return NOT_COMPARABLE if any(dated.start_h(n) == 168.0 * week for n in physics) else None


class Core:
    """pumps: objects with asset_id, kind, duty, defects (a dict this class fills: mode -> onset and duration)."""

    def __init__(self, pumps, seed, truth, co=None, repair_delay=None, onto=None, installed=None, start=0.0,
                 starts=None, cast=None, people=None, stood=None, facts=None, goods=None, power=None, stop_list=None):
        self.starts, self.cast = starts or {}, cast if cast is not None else worklog.load_cast()
        self.o, self.co = onto or ontology.load(), co or company.load()
        self.real = self.co.plant
        self.pumps, self.truth, self.repair_delay, self.start = pumps, truth, repair_delay, start
        self.modes = list(self.o["modes"])
        m = [self.o["modes"][x] for x in self.modes]
        self.shape, self.life = np.array([x["shape"] for x in m], float), np.array([x["life_days"] for x in m], float)
        self.per_start = np.array([x["hours_per_start"] for x in m], float) / 24   # a start wears like this many days of running
        self.starts_seen, self.starts_counted = np.array([p.starts for p in pumps], float), 0.0
        self.idle = self.o["work"]["standing_day_counts"]
        self.rng = [random.Random(f"core {seed} {p.asset_id}") for p in pumps]
        self.work_rng = random.Random(f"core work {seed}")
        self.luck, self.nth = luck.Luck(seed), Counter()   # how many of each kind each machine has had
        n, k = len(pumps), len(self.modes)
        self.age, self.cum, self.free = np.zeros((n, k)), np.zeros((n, k)), np.ones((n, k), bool)
        self.limit = np.array([[r.expovariate(1.0) for _ in range(k)] for r in self.rng])
        for i, (p, r) in enumerate(zip(pumps, self.rng)):
            old = min(1.0, max(0.0, (self.co.package.first_day.year - (installed or {}).get(p.asset_id, 2010)) / 33))
            for j, mode in enumerate(self.modes):
                self.age[i, j] = self.life[j] * r.uniform(0.1, 0.5) * (0.7 + 0.6 * old)
                self.free[i, j] = mode in self.o["pump_types"][p.kind]["modes"]
        if stood is None and self.co.ordered:   # this run ends before the rule starts, but an order may already name what only stands by
            stood = standing.load(self.co.package)
        self.standing = standing.Standing(self.o["standing"], pumps, seed, stood)
        self.machines = list(self.standing.machines)   # the pumps first, then what only stands by, then what somebody is sent to look at
        self.facts = facts if facts is not None else checks.facts(self.co.package) if self.co.ordered else {}
        self.gone, self._taken = checks.gone(self.facts), set()   # {asset id: from which hour it is not there}
        if no := checks.refused(self.co.ordered, [p.asset_id for p in pumps], [m.asset_id for m in self.machines if m.kind in self.o["standing"]["machines"]], self.facts, self.co.side.label("checks")):
            raise company.CompanyError("; ".join(no))
        for a in sorted({a for ws in self.co.ordered.values() for r in ws.values() for a in checks.split(r["assets"])} - {m.asset_id for m in self.machines}):
            self.machines.append(standing.Machine(a, self.real.kind(a) or ""))
        self.approved = None
        if self.co.approved:
            known, rows = goods if goods is not None else approved.goods(self.co.package), self.real.machines
            pumps_at = {r["parent_id"] for r in rows if r["asset_id"] in self.order_of(pumps)}
            if no := approved.refused(self.co.approved, known, {r["asset_id"]: r["asset_id"] in pumps_at and r["area"] == "network" for r in rows if r["level"] != "asset"}, self.co.side.label("approved jobs")):
                raise company.CompanyError("; ".join(no))
            self.approved = approved.Approved(self, self.co.approved, known)
        self.ordered, self._order_day = [], int(start // 24) - 1   # what was found, and the last day looked at
        self.dropped = []   # ordered jobs withdrawn before anybody began: they were there, so they stay in the history
        self.order = {p.asset_id: n for n, p in enumerate(sorted(pumps, key=lambda p: p.asset_id))}
        self.open, self.pms, self.hours, self.exposed = [], [], [], 0.0
        self.last_pm = {}
        self.eye_rng, self.who_rng = random.Random(f"core eyes {seed}"), random.Random(f"core who {seed}")
        self.sights, self.rounds, self.checks, self.down, self._round_h = [], [], [], [], None
        self.people = people or ontology.people(self.co.package, traits=ontology.known(self.o))
        if strangers := [p for p, rows in self.co.crew.items() if any(r["role"] == "tech" for r in rows.values()) and p not in self.people]:
            raise ontology.OntologyError(f"no true traits for {', '.join(strangers)}")
        self.skills = skills.Skills(self.o, self.people)
        self.crew_rng, self.jobs, self.finished, self.backlog = random.Random(f"core crew {seed}"), [], [], []
        self.seed, self._busy, self._away = seed, {}, {}
        self.part_rng, self.shelf, self.orders, self.delivered = random.Random(f"core parts {seed}"), None, [], []
        if missing := set(self.o["parts"]) - set(self.co.spares):
            raise company.CompanyError(f"{self.co.side.label('spares')}: no level for {', '.join(sorted(missing))}")
        self._pm_day = -1
        # step 5: what each pump carries, {cause: hour it came}; the past tense is in cause_log
        self.cause_rng, self.causes, self.cause_log = random.Random(f"core causes {seed}"), [{} for _ in pumps], []
        self.life_of = np.tile(self.life, (n, 1))
        for i, p in enumerate(pumps):
            for c, d in self.o.get("causes", {}).items():
                if self.dice(self.cause_rng, "carries", p.asset_id, c).random() < d["at_start"].get(p.kind, 0):
                    self.causes[i][c] = None
        self.stops = None
        if self.starts.get("stops", math.inf) < math.inf:
            feeds = power if power is not None else stops.load(self.co.package.plant, {r["asset_id"] for r in self.real.machines})
            self.stops = stops.Stops(self, feeds, max(self.starts["stops"], start), stop_list if stop_list is not None else [])

    def on(self, step, t):
        return t >= self.starts.get(step, math.inf)

    # what is no longer there (decisions/is-the-dosing-pump-there-acceptance.md)
    def there(self, i, t):
        return t < self.gone.get(self.machines[i].asset_id, math.inf)

    def take_away(self, t):
        """From its hour a machine that is not there has no wear, no defect and no work. It keeps its number, so no other machine moves."""
        for asset, hour in self.gone.items():
            i = next((i for i, m in enumerate(self.machines) if m.asset_id == asset), None)
            if i is None or asset in self._taken or t < hour:
                continue
            self._taken.add(asset)
            if i < len(self.pumps):
                self.free[i] = False
                for d in [d for d in self.open if d["i"] == i]:
                    self.open.remove(d)
                    d["rec"]["gone_h"] = hour
                self.pumps[i].defects.clear()
            self.checks[:] = [c for c in self.checks if c["who"] or c["i"] != i]
            for x in [x for x in self.jobs if x["i"] == i and "order" not in x and x["kind"] != approved.JOB]:
                self.jobs.remove(x)
                self.dropped.append(x)
                if x["kind"] == stops.KIND:
                    x["defect"]["rec"]["gone_h"] = hour
                if x["person"]:
                    x["stints"][-1][2] = t
                if x.get("part") and x.get("got_part") is not None:
                    self.shelf[x["part"]] += 1

    # chance
    def named(self):
        return self.on("luck", self.start if self.now is None else self.now)

    def dice(self, shared, *name):
        """The dice for one event: its own, or before the start week the shared ones."""
        return self.luck.draw(*name) if self.named() else shared

    def choose(self, shared, people, *name):
        return self.luck.pick(people, *name) if self.named() else shared.choice(people)

    def event(self, kind, asset_id):
        """The name of the next event of this kind on this machine."""
        self.nth[kind, asset_id] += 1
        return kind, asset_id, self.nth[kind, asset_id]

    # step 5: causes that come back
    def set_life(self, i):
        """Each cause shortens the life of what it wears. The hazard built up so far is kept."""
        self.life_of[i] = self.life
        for c in self.causes[i]:
            d = self.o["causes"][c]
            for m in d["wears"]:
                self.life_of[i, self.modes.index(m)] *= d["life_left"]

    def add_cause(self, i, cause, t, by=None):
        if cause not in self.causes[i]:
            self.causes[i][cause] = t
            self.cause_log.append(dict(t=t, asset_id=self.pumps[i].asset_id, cause=cause, what="came", by=by))
            self.set_life(i)

    def remove_cause(self, i, cause, t, by=None):
        """Somebody takes the cause away. Nobody at WaterCo does this on purpose yet: that is the company's to start."""
        if cause in self.causes[i]:
            del self.causes[i][cause]
            self.cause_log.append(dict(t=t, asset_id=self.pumps[i].asset_id, cause=cause, what="went", by=by))
            self.set_life(i)

    def job_and_causes(self, i, job, quality, t, event):
        """A bad job can leave a cause behind, a good one can happen to put it right."""
        for c, d in self.o.get("causes", {}).items():
            if job in d.get("jobs", []):
                dice = self.dice(self.cause_rng, "cause", c, event)
                if quality == "poor" and dice.random() < d["left_by_poor"]:
                    self.add_cause(i, c, t, job)
                elif quality == "good" and dice.random() < d["removed_by_good"]:
                    self.remove_cause(i, c, t, job)

    # what happens to a pump
    def plant(self, i, j, t, planted=False):
        """A defect begins. It is worse day by day until it has fully developed."""
        mode, p, r = self.modes[j], self.pumps[i], self.rng[i]
        dur = r.uniform(*self.o["modes"][mode]["develops_days"]) * 24
        d = dict(i=i, j=j, event=self.event(mode, p.asset_id), onset=t, dur=dur, repair=None, base=r.uniform(4, 48), rec=dict(
            asset_id=p.asset_id, type=mode, onset_h=round(t, 2), fail_h=None, dur_h=round(dur, 2), repair_h=None, planted=planted))
        if self.on(5, t) and not planted:
            d["rec"]["causes"] = [c for c in self.causes[i] if mode in self.o["causes"][c]["wears"]]
        self.free[i, j] = False
        p.defects[mode] = d
        self.open.append(d)
        self.truth.append(d["rec"])
        return d

    def adopt(self, i, fault, rec):
        """A fault from before the start week keeps its course and its planned repair."""
        j = self.modes.index(fault["type"])
        d = dict(i=i, j=j, event=self.event(fault["type"], self.pumps[i].asset_id), onset=fault["onset"], dur=fault["dur"], repair=fault["repair"], base=0.0, rec=rec)
        self.free[i, j] = False
        self.pumps[i].defects[fault["type"]] = d
        self.open.append(d)

    def quality(self, event, t, person=None):
        """Was the job for this event done well? The one place that decides it."""
        chance = self.dice(self.work_rng, "done well", event).random()
        if person is not None:
            b, (name, skill) = self.o["people"]["badly"], person
            h = t % 24
            night = h >= self.co.fact("night starts (hour)", t) or h < self.co.fact("night ends (hour)", t)
            return "poor" if chance < b["skill"] * (1 - self.skills.level[name][skill]) + b["care"] * (1 - self.people[name]["care"]) + b["night"] * night else "good"
        return "poor" if chance < self.o["work"]["done_badly"] else "good"

    def work(self, i, job, t, event, person=None, share=1.0, took=None):
        """What a finished job does to the pump: age off, and sometimes a new defect."""
        spec, q = self.o["jobs"][job], self.quality(event, t, person)
        for m in spec["renews"]:
            self.age[i, self.modes.index(m)] *= spec["age_left"][q]
        self.hours.append((t, spec["hours"] * share if took is None else took, job))
        if self.on(5, t):
            self.job_and_causes(i, job, q, t, event)
        dice = self.dice(self.work_rng, "plants a defect", event)
        if dice.random() < self.o["work"]["plants_a_defect"][q]:
            j = dice.randrange(len(self.modes))
            if self.free[i, j]:
                self.plant(i, j, t, planted=True)
        return q

    def close(self, d, t):
        i, j = d["i"], d["j"]
        self.open.remove(d)
        self.pumps[i].defects.pop(self.modes[j])
        self.free[i, j], self.cum[i, j], self.limit[i, j] = True, 0.0, self.rng[i].expovariate(1.0)
        d["rec"]["repair_h"] = round(d["repair"], 2) if d["repair"] is not None else round(t, 2)
        job, end = self.o["modes"][self.modes[j]]["repaired_by"], d["repair"]
        early = end < d["onset"] + d["dur"]
        share = self.o["work"]["early_share_of_hours"] if early else 1.0
        if self.on(2, t):
            d["rec"].update(early=early, who=self.tech(i, self.modes[j], t, d["event"]))
        d["rec"]["quality"] = self.work(i, job, t, d["event"], share=share)
        begin = d["onset"] + d["dur"] if d["rec"]["fail_h"] is not None else end - self.o["jobs"][job]["hours"] * share
        self.down.append(dict(asset_id=self.pumps[i].asset_id, start=begin, end=end, defect=d["rec"]))
        if self.on(2, t):
            self.look_around(i, d["rec"]["who"], t, d["event"])

    def at_work(self, pump, t):
        """From step 2 a pump is out while it is being worked on, also when it had not stopped."""
        if any(x["person"] and x["there"] and "sent" not in x and self.machines[x["i"]] is pump for x in self.jobs):
            return True
        return self.on(2, t) and any(d["repair"] is not None and t >= d["repair"] - self.o["jobs"][self.o["modes"][m]["repaired_by"]]["hours"] * (
            self.o["work"]["early_share_of_hours"] if d["repair"] < d["onset"] + d["dur"] else 1.0) for m, d in pump.defects.items())

    def stopped(self, i, t):
        return any(self.o["modes"][m]["stops_the_pump"] and t >= d["onset"] + d["dur"] for m, d in self.pumps[i].defects.items())

    # who sees what
    def tech(self, i, kind, t, event):
        """Who does a job, by the company's rule for trades."""
        p = self.pumps[i]
        electrical = {kind, p.kind} & set(self.co.fact("jobs for electrical techs", t))
        return self.choose(self.who_rng, self.co.names(t, "tech", "electrical" if electrical else "mechanical"), "who", event)

    def eyes(self, person):
        """(observation, reports) of a person."""
        n, s = self.o["noticing"], self.cast.get(person)
        if s is None:
            return n["relief_operator"]["observation"], n["relief_operator"]["reports"]
        if self.now is not None and self.on(3, self.now) and person in self.people:
            return self.people[person]["observation"], self.people[person]["reports"]
        d = n["without_a_sheet"]
        return s.get("observation_quality", d["observation"]), s.get("reports_early", d["reports"])

    def chance(self, mode, severity, observation, hands_on=False):
        """The chance that one visit reveals a defect."""
        n = self.o["noticing"]["hands_on"] if hands_on else 1
        return min(1.0, observation * self.o["modes"][mode]["sign"]["per_visit"] * n * min(1.0, max(0.0, severity)) ** 2)

    def visit(self, person, where, t, trades, event, hands_on=False):
        """A person is at the pumps `where` (indexes), on a round or at a job (`event`). Every growing defect there is seen or missed, told or not."""
        observation, reports = self.eyes(person)
        for d in [d for d in self.open if d["i"] in where and d["repair"] is None and "job" not in d and t < d["onset"] + d["dur"]]:
            mode = self.modes[d["j"]]
            if not trades & set(self.o["modes"][mode]["sign"]["seen_by"]):
                continue
            sev = (t - d["onset"]) / d["dur"]
            what, dice = "missed", self.dice(self.eye_rng, "sees", event, person, d["event"])
            if dice.random() < self.chance(mode, sev, observation, hands_on):
                what = "reported" if dice.random() < reports else "kept quiet"
            self.sights.append(dict(t=t, person=person, asset_id=self.pumps[d["i"]].asset_id, type=mode, what=what, severity=sev, defect=d["rec"]))
            if what == "reported":
                d["rec"]["found_h"], d["rec"]["found_by"] = round(t, 2), person
                if self.on(3, t):
                    self.order_repair(d, t, person, early=True)
                else:
                    d["repair"] = t + self.decide(d, t, early=True)

    def look_around(self, i, person, t, event, but=None):
        """A tech at a job sees the other pumps in the same unit. `but` = one that has already had its look."""
        unit = self.real.unit(self.machines[i].asset_id)
        row = self.co.person(person, t)
        self.visit(person, {k for k, p in enumerate(self.pumps) if self.real.unit(p.asset_id) == unit and k != but}, t,
                   {x for x in ("mechanical", "electrical") if row and row[x] == "yes"}, event, hands_on=True)

    def operators(self, t):
        """The rounds of the day, each at its hour."""
        first = int(self.starts[2]) if self._round_h is None else self._round_h + 1
        for h in range(first, int(t) + 1):
            for hour, who in self.co.fact("operator rounds (hour and who)", h):
                if h % 24 != hour:
                    continue
                person = who if (h // 24) % 7 < 5 else "relief operator"
                where = [k for k, p in enumerate(self.pumps) if self.real.area(p.asset_id) == "plant"]
                self.rounds.append((h, person))
                event = ("round", h, who)
                self.visit(person, set(where), t, {"operator"}, event)
                dice = self.dice(self.eye_rng, "false report", event)
                if dice.random() < self.o["noticing"]["false_report_per_round"]:
                    i = dice.choice(where)
                    if not self.pumps[i].defects and self.there(i, t):   # the choice is made among all of them, so no other machine's luck moves
                        base = 24 * dice.uniform(0.2, 1.0)
                        self.sights.append(dict(t=t, person=person, asset_id=self.pumps[i].asset_id, type=None, what="false", severity=0.0, defect=None))
                        if self.on(3, t):
                            self.add_job(t, i, "check", self.o["work"]["false_report_hours"], t + company.wait_for_day_shift(t, self.co), person, "said it does not sound right", event=("false report", h, who))
                            continue
                        self.checks.append(dict(i=i, asset_id=self.pumps[i].asset_id, told_h=t, work_h=t + company.wait_for_day_shift(t, self.co) + base % 6, who=None, by=person, event=("false report", h, who)))
            self._round_h = h
        for c in self.checks:
            if c["who"] is None and t >= c["work_h"]:
                c["who"] = self.tech(c["i"], "check", t, c["event"])
                self.hours.append((t, self.o["work"]["false_report_hours"], "check"))
                self.look_around(c["i"], c["who"], t, c["event"])

    def decide(self, d, t, early=False):
        """How long until the repair is done, by the on-call rules."""
        ask = getattr(self.repair_delay, "early", self.repair_delay) if early else self.repair_delay
        return d["base"] if ask is None else ask(self.pumps[d["i"]].asset_id, self.modes[d["j"]], t, d["base"])

    # step 3: jobs are done by people
    def skill(self, job, i):
        """The skill a job needs: the pump's own if its type names one, else the job's."""
        return self.o["pump_types"].get(self.machines[i].kind, {}).get("skill") or (self.o["jobs"][job]["skill"] if job in self.o["jobs"] else self.o["work"]["check_skill"])

    def beside(self, person, t):
        """(learner, teacher) if this person is half of a pair now, by the company's file."""
        return next(((a, b) for a, b in self.co.pairs(t) if person in (a, b)), None) if self.on("learning", t) else None

    def trade(self, kind, i, t):
        return "electrical" if {kind, self.machines[i].kind} & set(self.co.fact("jobs for electrical techs", t)) else "mechanical"

    def add_job(self, t, i, kind, hours, ready, who, why, urgent=False, defect=None, assessed=None, event=None):
        """A new job. `event` names what it is about, for its luck; without one it is the machine's next of its kind. `who` noticed it; `assessed` = (engineer, reason) when the on-call engineer has looked at it."""
        job = self.o["modes"][kind]["repaired_by"] if kind in self.o["modes"] else kind
        x = dict(i=i, event=event or self.event(kind, self.machines[i].asset_id), asset_id=self.machines[i].asset_id, kind=kind, trade=self.trade(kind, i, t), skill=self.skill(job, i), other=None, hours=hours, left=None, ready=ready, urgent=urgent, told=t, defect=defect,
                 person=None, there=False, travel=0.0, called_in=False, begun=None, spent=0.0, stints=[], states=[("reported", t, who, why)])
        if assessed:
            x["states"].append(("assessed", t, *assessed))
        x["states"].append(("waiting", t, assessed[0] if assessed else who, "for a tech" if ready <= t else "for the day shift or an answer"))
        self.jobs.append(x)
        return x

    def order_repair(self, d, t, who, early=False):
        """The on-call engineer decides about a defect somebody reported or a pump that stopped."""
        mode, spec = self.modes[d["j"]], self.o["jobs"][self.o["modes"][self.modes[d["j"]]]["repaired_by"]]
        delay, ask = self.decide(d, t, early), getattr(self.repair_delay, "decisions", None)
        shift = t + company.wait_for_day_shift(t, self.co)
        if ask:
            last = ask[-1]
            urgent, ready = last["urgent"], t if last["urgent"] else t + delay if last["escalated"] else shift
            assessed = (last["engineer"], last["reason"])
        else:
            urgent = not early and self.o["modes"][mode]["stops_the_pump"]
            ready, assessed = (t if urgent else shift), ("the engineer on call", "the pump has stopped" if urgent else "the pump still runs")
        why = self.o["modes"][mode]["sign"]["text"] if early else "the pump has stopped" if self.o["modes"][mode]["stops_the_pump"] else "the pump no longer keeps up"
        hours = spec["hours"] * (self.o["work"]["early_share_of_hours"] if early else 1.0)
        if "job" in d:   # it failed while the job was waiting: the same job, now worse
            x = d["job"]
            x["hours"], x["urgent"], x["ready"] = spec["hours"], x["urgent"] or urgent, min(x["ready"], ready)
            if x["left"] is not None:
                x["left"] += spec["hours"] * (1 - self.o["work"]["early_share_of_hours"])
            x["states"].append(("assessed", t, assessed[0], "it got worse while it waited: " + assessed[1]))
        else:
            d["job"] = self.add_job(t, d["i"], mode, hours, ready, who, why, urgent, d, assessed, d["event"])
            if self.on(4, t) and spec.get("part"):
                self.claim(d["job"], spec["part"], t)

    # standing still: a machine is asked to start, and starts or does not
    def refuses(self, pump, t):
        """The control system asks a pump to start. True if it does not."""
        if not self.on("standing", t):
            return False
        i = self.pumps.index(pump)
        if not pump.refused and self.standing.has(i, standing.STUCK):
            self.refused(i, standing.STUCK, t, "the control system")
        return pump.refused

    def try_start(self, asset_id, t, person, load=False):
        """A person asks. Returns "runs already", "refused before", "refuses", "starts", "carries its load" or "does not carry its load"."""
        i = next(i for i, m in enumerate(self.machines) if m.asset_id == asset_id)
        m = self.machines[i]
        if m.running:
            return "runs already"
        if m.refused:
            return "refused before"
        if self.on("standing", t) and self.standing.has(i, standing.STUCK):
            self.refused(i, standing.STUCK, t, person, tested=True)
            return "refuses"
        m.starts += 1   # a start wears, also when it is a test
        self.standing.restart(i, standing.STUCK)
        if not load:
            return "starts"
        if self.on("standing", t) and self.standing.has(i, standing.NO_LOAD):
            self.refused(i, standing.NO_LOAD, t, person, tested=True)
            return "does not carry its load"
        self.standing.restart(i, standing.NO_LOAD)
        return "carries its load"

    def refused(self, i, fault, t, who, tested=False):
        """It is known now, so it is a job like any other. Until the job is done the machine is out."""
        m, spec = self.machines[i], self.o["standing"]["faults"][fault]
        m.refused = True
        rec = dict(asset_id=m.asset_id, type=fault, onset_h=round(t, 2), fail_h=None if tested else round(t, 2), dur_h=0.01, repair_h=None, planted=False, refused=True)
        if tested:
            rec.update(found_h=round(t, 2), found_by=who)
        self.truth.append(rec)
        ask, shift = self.repair_delay, t + company.wait_for_day_shift(t, self.co)
        urgent, ready, assessed = not tested, shift if tested else t, ("the engineer on call", "it did not start")
        if ask is not None:
            delay = (getattr(ask, "early", ask) if tested else ask)(m.asset_id, fault, t, 24.0)
            if getattr(ask, "decisions", None):
                last = ask.decisions[-1]
                urgent, ready = last["urgent"], t if last["urgent"] else t + delay if last["escalated"] else shift
                assessed = (last["engineer"], last["reason"])
        event = self.event(fault, m.asset_id)
        rec["job"] = self.add_job(t, i, fault, spec["hours"], ready, who, spec["shows"], urgent, dict(i=i, rec=rec, event=event), assessed, event)

    # stopped for another reason than a worn part, and somebody has to go there
    def tripped(self, i, cause, t):
        p = self.pumps[i]
        rec = dict(asset_id=p.asset_id, type=stops.KIND, onset_h=round(t, 2), fail_h=round(t, 2), dur_h=0.01, repair_h=None, planted=False, cause=cause)
        self.truth.append(rec)
        ask, shift = self.repair_delay, t + company.wait_for_day_shift(t, self.co)
        urgent, ready, assessed = True, t, ("the engineer on call", "the pump has stopped")
        if ask is not None:
            delay = ask(p.asset_id, stops.KIND, t, 24.0)
            if getattr(ask, "decisions", None):
                last = ask.decisions[-1]
                urgent, ready = last["urgent"], t if last["urgent"] else t + delay if last["escalated"] else shift
                assessed = (last["engineer"], last["reason"])
        event = self.event(stops.KIND, p.asset_id)
        rec["job"] = self.add_job(t, i, stops.KIND, self.o["stops"]["visit_hours"], ready, "the control system", "the pump has stopped and does not reset", urgent,
                                  dict(i=i, rec=rec, event=event), assessed, event)

    # approved jobs
    @staticmethod
    def order_of(pumps):
        return {p.asset_id for p in pumps}

    def place(self, name):
        """The number of a place where somebody works on something new. No name is a desk."""
        for i, m in enumerate(self.machines):
            if m.asset_id == name:
                return i
        self.machines.append(standing.Machine(name, "place"))
        return len(self.machines) - 1

    def until_day_shift(self, t):
        return company.wait_for_day_shift(t, self.co)

    # checks the company orders
    def order_checks(self, t):
        """What falls due today joins the queue. One that still waits is not doubled."""
        day = int(t // 24)
        while self._order_day < day:
            self._order_day += 1
            d = self._order_day
            hold = {name for name, _, _ in checks.at(self.co.ordered, 24.0 * d)}
            for x in [x for x in self.jobs if "order" in x and x["order"][0] not in hold and x["person"] is None and x["begun"] is None]:
                self.jobs.remove(x)
                self.dropped.append(x)
            for name, r, asset in checks.due(self.co.ordered, d):
                if any("order" in x and x["order"][0] == name and x["asset_id"] == asset for x in self.jobs):
                    continue
                i = next(i for i, m in enumerate(self.machines) if m.asset_id == asset)
                ready = 24.0 * d + self.co.fact("day shift starts (hour)", 24.0 * d)
                x = self.add_job(24.0 * d, i, checks.JOB, self.o["work"]["ordered_check_hours"][r["kind"]], ready, "the company", name, event=("ordered check", name, asset, d))
                x.update(order=(name, r), sent=checks.split(r["who"]), trade=r["trade"])

    def goes(self, x, t, on, taken, left_today, travel):
        """(who goes when the company has sent somebody, who comes along), or None. Both of two named people, or neither."""
        named = x["sent"]
        free = lambda p: p in self.co.names(t) and p not in taken and not self.away(p, t) and not self.elsewhere(p, t)
        if not on or left_today < travel + 0.5:
            return None
        if named:
            return (named + [None])[:2] if all(free(p) for p in named) else None
        can = [p for p in self.co.names(t, "tech", x["trade"]) if free(p)]
        return [self.choose(self.crew_rng, can, "goes", x["event"], len(x["stints"])), None] if can else None

    def carry_out(self, x, t):
        """They are done. What they say goes to the company; what is true stays here."""
        (name, r), i, who = x["order"], x["i"], [p for p in (x["person"], x["other"]) if p]
        if not self.there(i, t) and r["question"] != checks.IT:
            said = "there is nothing there"
        elif r["kind"] in (checks.START, checks.LOAD):
            said = {"runs already": "it was running", "refused before": "still out of service", "refuses": "it did not start", "starts": "it started",
                    "carries its load": "it started and carried its load", "does not carry its load": "it started but could not carry its load",
                    }[self.try_start(x["asset_id"], t, who[0], r["kind"] == checks.LOAD)]
        elif r["kind"] == checks.FACT:
            said = f"{r['question']}: {self.facts[x['asset_id'], r['question']]}"
        else:
            before = len(self.sights)
            for p in who:
                row = self.co.person(p, t)
                self.visit(p, {i}, t, {k for k in ("mechanical", "electrical") if row[k] == "yes"}, x["event"], hands_on=True)
            told = dict.fromkeys(self.o["modes"][s["type"]]["sign"]["text"] for s in self.sights[before:] if s["what"] == "reported")
            said = ", ".join(told) or "nothing noticed"
        self.hours.append((t, x["spent"], checks.JOB))
        self.ordered.append(dict(check=name, kind=r["kind"], asset_id=x["asset_id"], due_h=x["ready"], t=t, who=who, said=said, hours=x["spent"]))

    def waiting_checks(self):
        """What the company knows of the checks it has ordered and not heard about: [(check, asset, since)]."""
        return [(x["order"][0], x["asset_id"], x["ready"]) for x in self.jobs if "order" in x]

    # step 4: parts
    def claim(self, x, part, t):
        """Set a part aside for a job, or let the job wait for one. What is used is ordered again."""
        x["part"] = part
        if self.shelf[part] > 0:
            self.shelf[part] -= 1
            x["got_part"] = t
        else:
            x["got_part"] = None
            x["states"].append(("waiting", t, "the store", f"no {part} on the shelf"))
        self.restock(part, t, x["event"])

    def restock(self, part, t, event):
        """Order up to the level the company keeps, counting what is already promised to waiting jobs. `event` is what made them order."""
        short = sum(1 for x in self.jobs if x.get("part") == part and x["got_part"] is None)
        coming = sum(1 for o in self.orders if o["part"] == part)
        for n in range(self.co.keep(part, t) + short - self.shelf[part] - coming):
            p = self.real.parts[part]
            self.orders.append(dict(part=part, ordered=t, promised=t + 24 * p["promised_days"], arrives=t + 24 * self.dice(self.part_rng, "delivery", part, event, n).uniform(*p["lead_days"])))

    def deliveries(self, t):
        if self.shelf is None:
            self.shelf = {p: self.co.keep(p, t) for p in self.o["parts"]}
        elif t // 168 != self._week:   # the company may have changed what it keeps
            for p in self.shelf:
                self.restock(p, t, ("week", int(t // 168)))
        self._week = t // 168
        for o in [o for o in self.orders if o["arrives"] <= t]:
            self.orders.remove(o)
            self.delivered.append(o)
            wait = [x for x in self.jobs if x.get("part") == o["part"] and x["got_part"] is None]
            if wait:
                x = min(wait, key=lambda x: (not x["urgent"], x["told"]))
                x["got_part"] = t
                x["states"].append(("waiting", t, "the store", f"the {o['part']} has come, now for a tech"))
            else:
                self.shelf[o["part"]] += 1

    def waiting_for_parts(self):
        """What the company knows: pump, part and the supplier's promise. The first job in line gets the first promise."""
        out, promises = [], {}
        for o in sorted(self.orders, key=lambda o: o["promised"]):
            promises.setdefault(o["part"], []).append(o["promised"])
        for x in sorted((x for x in self.jobs if x.get("part") and x["got_part"] is None), key=lambda x: (not x["urgent"], x["told"])):
            dates = promises.get(x["part"], [])
            out.append((x["asset_id"], x["part"], dates.pop(0) if dates else None))
        return out

    def on_shift(self, t):
        return (t // 24) % 7 < 5 and company.wait_for_day_shift(t, self.co) == 0

    def away(self, person, t):
        """Sick or on leave, a week at a time."""
        k = (person, int(t // 168))
        if k not in self._away:
            self._away[k] = random.Random(f"away {self.seed} {k}").random() < self.o["people"]["absent_share_of_weeks"]
        return self._away[k]

    def present(self, person, t):
        """On shift and not away, or called in and still on the job."""
        row = self.co.person(person, t)
        if row is None or row["role"] == "left":
            return False
        if self.on_shift(t) and not self.away(person, t):
            return True
        return any(who == person and called and a <= t and (b is None or t <= b) for x in (*self.jobs, *self.finished) for who, a, b, called in x["stints"])

    def next_present(self, person, t):
        """This hour if they are at work, else when their next shift begins; None if they never come back."""
        if self.present(person, t):
            return t
        for day in range(int(t // 24), int(t // 24) + 366):
            begins = day * 24 + self.co.fact("day shift starts (hour)", day * 24.0)
            if begins > t and self.present(person, begins + 1e-6):
                return begins
        return None

    def elsewhere(self, person, t):
        """On other work than these pumps, half a shift at a time."""
        a, b = self.co.fact("day shift starts (hour)", t), self.co.fact("day shift ends (hour)", t)
        k = (person, int(t // 24), t % 24 >= (a + b) / 2)
        if k not in self._busy:
            self._busy[k] = random.Random(f"elsewhere {self.seed} {k}").random() < self.co.fact("tech time on other work (share)", t)
        return self._busy[k]

    def dispatch(self, t):
        """Urgent jobs first, then in the order they became ready. Nobody ranks the rest."""
        waiting = sorted((x for x in self.jobs if x["person"] is None and x["ready"] <= t and x.get("got_part", t) is not None), key=lambda x: (not x["urgent"], x["ready"], x["told"]))
        if not waiting:
            return
        on = self.on_shift(t)
        if not on and not waiting[0]["urgent"]:
            return
        taken = {p for x in self.jobs for p in (x["person"], x["other"]) if p}
        left_today = self.co.fact("day shift ends (hour)", t) - t % 24
        for x in waiting:
            if "sent" in x:
                travel = self.real.hours_to(x["asset_id"]) if x["asset_id"] else 0.0
                if crew := self.goes(x, t, on, taken, left_today, travel):
                    p, other = crew
                    taken |= {q for q in crew if q}
                    x.update(other=other, person=p, called_in=False, travel=travel, there=False)
                    x["left"] = x["hours"] if x["left"] is None else x["left"]
                    x["stints"].append([p, t, None, False])
                    x["states"].append(("scheduled", t, p, "sent to do it"))
                continue
            can = [p for p in self.co.names(t, "tech", x["trade"]) if p not in taken and not self.away(p, t) and self.skills.level[p][x["skill"]] > 0]
            travel = self.real.hours_to(x["asset_id"])
            free = [p for p in can if on and not self.elsewhere(p, t) and left_today >= travel + 0.5]
            called = not free and x["urgent"]
            free = free or (can if called else [])
            if not free:
                continue
            p = self.choose(self.crew_rng, free, "goes", x["event"], len(x["stints"]))
            taken.add(p)
            other = None
            if (pair := self.beside(p, t)) and not called:
                other = pair[1] if p == pair[0] else pair[0]
                if other in taken or self.away(other, t) or self.elsewhere(other, t):
                    other = None
                else:
                    taken.add(other)
                    if self.skills.level[other][x["skill"]] > self.skills.level[p][x["skill"]]:
                        p, other = other, p   # the better one leads
            x.update(other=other, person=p, called_in=called and not on, travel=travel, there=False)
            if x["left"] is None:
                x["left"] = x["hours"]
            x["stints"].append([p, t, None, x["called_in"]])
            x["states"].append(("scheduled", t, p, "called in" if x["called_in"] else "pulled from other work" if called else "free and has the trade"))

    def rate(self, person, x):
        """How many normal hours this person gets done in an hour. What the company sends them to takes the same time for everybody."""
        if "sent" in x:
            return 1.0
        w = self.o["people"]
        return self.people[person]["pace"] / (w["slowest"] - w["skill_saves"] * self.skills.level[person][x["skill"]])

    def people_work(self, t, dt):
        """What the techs got done in the step that ends now."""
        for x in list(self.jobs):
            p = x["person"]
            if p is None:
                continue
            if not x["called_in"] and not self.on_shift(t - dt / 2):
                x["stints"][-1][2] = t - dt
                x["states"].append(("waiting", t - dt, p, "the shift ended"))
                x.update(person=None, other=None, there=False)
                continue
            time = dt
            if x["travel"] > 0:
                go = min(time, x["travel"])
                x["travel"], time = x["travel"] - go, time - go
            if x["travel"] <= 1e-9 and time > 0:
                x["there"] = True
                x["begun"] = t - time if x["begun"] is None else x["begun"]
                need = x["left"] / self.rate(p, x)
                worked = min(time, need)
                x["spent"] += worked * (2 if x["other"] else 1)
                if self.on("learning", t) and "sent" not in x:
                    x["practice"] = [*x.get("practice", []), (p, x["other"], worked)]
                x["left"] -= time * self.rate(p, x)
                if x["left"] <= 1e-9:
                    self.finish(x, t)

    def finish(self, x, t):
        i, p, d = x["i"], x["person"], x["defect"]
        x["stints"][-1][2] = t
        x["states"] += [("done", t, p, "the work is finished"), ("closed", t, p, "back in service")]
        self.jobs.remove(x)
        self.finished.append(x)
        if x["kind"] == "PM":
            q = self.work(i, "PM", t, x["event"], person=(p, x["skill"]), took=x["spent"])
            self.pms.append(dict(asset_id=x["asset_id"], due_h=x["told"], work_h=t, quality=q, who=p, hours=x["spent"]))
        elif x["kind"] == "check":
            self.hours.append((t, x["spent"], "check"))
            self.checks.append(dict(i=i, asset_id=x["asset_id"], told_h=x["told"], work_h=t, who=p, by=x["states"][0][2], hours=x["spent"]))
        elif x["kind"] == checks.JOB:
            self.carry_out(x, t)
        elif x["kind"] == approved.JOB:
            self.approved.worked(x, t)
        elif x["kind"] == stops.KIND:
            rec = d["rec"]
            self.pumps[i].held = False
            self.hours.append((t, x["spent"], stops.KIND))
            rec.update(repair_h=round(t, 2), early=False, who=p, hours=x["spent"], quality=self.quality(x["event"], t, (p, x["skill"])))
            self.down.append(dict(asset_id=x["asset_id"], start=x["told"], end=t, defect=rec))
        elif x["kind"] in self.o["standing"]["faults"]:
            rec, q = d["rec"], self.quality(x["event"], t, (p, x["skill"]))
            self.machines[i].refused = False
            self.standing.restart(i, x["kind"], self.o["standing"]["faults"][x["kind"]]["age_left"][q])
            self.hours.append((t, x["spent"], x["kind"]))
            rec.update(repair_h=round(t, 2), early=False, who=p, hours=x["spent"], quality=q)
            self.down.append(dict(asset_id=x["asset_id"], start=x["told"], end=t, defect=rec))
        else:
            j, rec = d["j"], d["rec"]
            self.open.remove(d)
            self.pumps[i].defects.pop(self.modes[j])
            self.free[i, j], self.cum[i, j], self.limit[i, j] = True, 0.0, self.rng[i].expovariate(1.0)
            if not self.pumps[i].refused:
                self.standing.restart(i, standing.STUCK)   # they run it before they leave
            early = t < d["onset"] + d["dur"]
            rec.update(repair_h=round(t, 2), early=early, who=p, hours=x["spent"], job=x)
            rec["quality"] = self.work(i, self.o["modes"][self.modes[j]]["repaired_by"], t, x["event"], person=(p, x["skill"]), took=x["spent"])
            self.down.append(dict(asset_id=x["asset_id"], start=rec["fail_h"] if rec["fail_h"] is not None else x["begun"], end=t, defect=rec))
        for lead, other, hours in x.get("practice", ()):   # what the work taught them, once it is done
            for me, mate in ((lead, other), (other, lead)):
                if me:
                    self.skills.practise(me, x["skill"], hours, t, beside=mate)
        self.look_around(i, p, t, x["event"], but=i if "order" in x and x["order"][1]["kind"] == checks.LOOK else None)

    def trace(self, rec):
        """One defect from its first sign to its closed job: [(state, hour, who, why)]."""
        seen = [("noticed", s["t"], s["person"], s["what"] + ", " + self.o["modes"][s["type"]]["sign"]["text"]) for s in self.sights if s["defect"] is rec and s["what"] != "missed"]
        return seen + ([] if "job" not in rec else rec["job"]["states"])

    # one step of time
    now, _causes_on = None, False

    def step(self, t, dt):
        self.now = t
        if t > self.start:
            self.standing.tick(dt / 24)
        if self.gone:
            self.take_away(t)
        if self.on(5, t) and not self._causes_on:
            self._causes_on = True
            for i in range(len(self.pumps)):
                self.set_life(i)
        if self.on(4, t):
            self.deliveries(t)
        if self.on("learning", t):
            self.skills.fade(t)
        if self.on(3, t):
            self.people_work(t, dt)
            if t // 24 != (t - dt) // 24:
                self.backlog.append((t, len(self.jobs)))
        if self.on("stops", t):
            self.stops.step(t, dt)
        if self.on(2, t):
            self.operators(t)
        for d in list(self.open):
            fail = d["onset"] + d["dur"]
            if d["repair"] is not None and d["rec"]["fail_h"] is None and d["repair"] > fail <= t and "found_h" in d["rec"] and "again" not in d:
                d["again"] = True   # it failed before the booked repair: decide again
                if self.o["modes"][self.modes[d["j"]]]["stops_the_pump"]:
                    d["rec"]["fail_h"] = round(fail, 2)
                    d["repair"] = min(d["repair"], fail + self.decide(d, fail))
            if self.on(3, t) and d["repair"] is None:
                if t >= fail and "failed" not in d:
                    d["failed"] = True
                    if self.o["modes"][self.modes[d["j"]]]["stops_the_pump"]:
                        d["rec"]["fail_h"] = round(fail, 2)
                    self.order_repair(d, t, "the control system" if d["rec"]["fail_h"] is not None else "the control room")
                continue
            if d["repair"] is None and t >= fail:
                if self.o["modes"][self.modes[d["j"]]]["stops_the_pump"]:
                    d["rec"]["fail_h"] = round(fail, 2)
                d["repair"] = fail + self.decide(d, fail)
            if d["repair"] is not None and t >= d["repair"]:
                self.close(d, t)
        self.preventive(t)
        if self.on(3, t) and self.co.ordered:
            self.order_checks(t)
        if self.on(3, t) and self.approved is not None:
            self.approved.step(t)
        if self.on(3, t):
            self.dispatch(t)
        run = np.array([1.0 if p.running else self.idle for p in self.pumps])
        for d in self.open:
            if self.stopped(d["i"], t):
                run[d["i"]] = 0.0
        grow = run[:, None] * self.free * dt / 24
        now = np.array([p.starts for p in self.pumps], float)
        new, self.starts_seen = now - self.starts_seen, now
        if self.on("starts", t):
            self.starts_counted += new.sum()
            grow = grow + new[:, None] * self.per_start * self.free
        self.age, more = ageing.wear(self.age, grow, self.life_of, self.shape)
        self.cum += more
        self.exposed += float((run[:, None] * self.free * dt / 24).sum()) / 365 / len(self.modes)
        for i, j in zip(*np.where(self.free & (self.cum >= self.limit))):
            self.plant(int(i), int(j), t)

    def preventive(self, t):
        """PM on the company's calendar, one day at a time."""
        day = int((t - 10) // 24) if t >= 10 else -1
        while self._pm_day < day:
            self._pm_day += 1
            d = self._pm_day
            for i, p in enumerate(self.pumps):
                if company.pm_due(self.last_pm, self.order[p.asset_id], d, self.co) and d * 24 + 10 >= self.start and self.there(i, d * 24 + 10):
                    event = ("calendar PM", p.asset_id, d)
                    if self.on(3, t):
                        if not any(x["kind"] == "PM" and x["i"] == i for x in self.jobs):
                            self.add_job(d * 24 + 10, i, "PM", self.o["jobs"]["PM"]["hours"], d * 24 + 10, "the PM calendar", "the interval has passed", event=event)
                        continue
                    pm = dict(asset_id=p.asset_id, due_h=d * 24 + 10, work_h=d * 24 + 10, quality=self.work(i, "PM", t, event))
                    self.pms.append(pm)
                    if self.on(2, t):
                        pm["who"] = self.tech(i, "pm", t, event)
                        self.look_around(i, pm["who"], t, event)


class _Pump:
    def __init__(self, asset_id, kind, duty):
        self.asset_id, self.kind, self.duty, self.running, self.defects = asset_id, kind, duty, duty != "standby", {}
        self.starts, self.refused, self.held = 0, False, False


def alone(seed, days, co=None, onto=None, step_h=24.0, n=None, fresh=False, starts_per_day=0, **kw):
    """The core without the waterworks, for long runs: duty pumps run all the time unless they have stopped."""
    rows = (co or company.load()).plant.rotating[:n]
    pumps, truth = [_Pump(r["asset_id"], r["asset_type"], r["duty"]) for r in rows], []
    c = Core(pumps, seed, truth, co=co, onto=onto, installed={r["asset_id"]: int(r["installed"]) for r in rows}, **kw)
    c.gone = {}   # a laboratory: every machine of the list is in it for the whole run
    if fresh:
        c.age[:] = 0.0
    for k in range(int(days * 24 / step_h)):
        for p in pumps:
            p.starts = int(starts_per_day * k * step_h / 24)
        c.step(k * step_h, step_h)
    return c
