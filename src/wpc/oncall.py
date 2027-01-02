"""The on-call maintenance engineer, as a rules stand-in with a personality. Standalone.

Acceptance: decisions/2026-12-20-oncall-acceptance.md. The engineer's decision sets how long a fully developed
fault waits for repair; above the mandate the job waits for the owner and an inbox item is written.
"""
import random
from collections import Counter

from . import changes, company, luck, stops, world, worklog

FYI = 0.05
SAFETY_RULE = "oncall-safety"  # its start week is in decisions/dated-changes.csv
CAN_WAIT = "a tripped pump at night waits for the morning if a standby runs"  # an on-call habit in the table `crew`


def is_safety(asset_id, hour, co):
    """By the class and type the company's register gives now, right or wrong. Not listed: no class."""
    r = co.register(hour).get(asset_id)
    return r is not None and r["criticality"] == "A" and r["asset_type"] in co.fact("safety asset types", hour)


def has_standby(asset_id, hour, co):
    """Does the register show a standby in the same place?"""
    listed = co.register(hour)
    return asset_id in listed and any(o["duty"] == "standby" and o["parent_id"] == listed[asset_id]["parent_id"] for o in listed.values())


class OnCall:
    def __init__(self, seed=0, fyi=FYI, dated=None, co=None):
        self.rng, self.luck, self.asked = random.Random(seed * 31337 + 5), luck.Luck(seed), Counter()
        self.fyi, self.decisions = fyi, []
        self.co = co or company.load()
        self.dated = dated or changes.load()

    def dice(self, asset_id, ftype, t):
        """What this engineer's answer hangs on: the pump, the kind of fault and which time somebody asks. Before the start week, the shared dice."""
        self.asked[asset_id, ftype] += 1
        named = luck.START in self.dated.weeks and self.dated.applies(luck.START, t)
        return self.luck.draw("on call", asset_id, ftype, self.asked[asset_id, ftype]) if named else self.rng

    def engineer(self, t):
        rota = self.co.fact("on-call rota", t)
        return rota[int(t // 168) % len(rota)]

    def early(self, asset_id, ftype, t, base):
        """A defect somebody reported while the pump still runs: the same rules, without a trip."""
        return self(asset_id, ftype, t, base, running=True)

    def __call__(self, asset_id, ftype, t_fail, base, running=False):
        co, eng, dice = self.co, self.engineer(t_fail), self.dice(asset_id, ftype, t_fail)
        mandate, patient = co.fact("on-call mandate (SEK)", t_fail), co.person(eng, t_fail)["on-call habit"] == CAN_WAIT
        spares = co.plant.prices[worklog.KNOW[ftype]["spares"]]
        h = t_fail % 24
        night = h >= co.fact("night starts (hour)", t_fail) or h < co.fact("night ends (hour)", t_fail)
        trips = (ftype not in world.FAULTS or world.FAULTS[ftype]["trips"]) and not running
        safety = is_safety(asset_id, t_fail, co) and self.dated.applies(SAFETY_RULE, t_fail)
        escalated = spares > mandate and not safety
        if safety:
            action = "call in a tech now"
            reason = "a fault on a class A asset that can affect water safety is acted on at once, whatever the cost"
            delay = dice.uniform(2, 8)
        elif escalated:
            action = "status quo; inbox item for the owner"
            reason = f"the spare costs {spares:,.0f} SEK, above the {mandate:,.0f} SEK mandate"
            delay = base + 24 + dice.uniform(0, 24)
        elif trips and ftype in (*world.FAULTS, stops.KIND) and patient and night and has_standby(asset_id, t_fail, co):
            action = "run on the standby pump, call in a tech in the morning"
            reason = "a tripped pump at night with a standby behind it can wait for the day shift"
            delay = company.wait_for_day_shift(t_fail, co) + dice.uniform(2, 6)
        elif trips:
            action = "call in a tech now"
            reason = "a pump that does not start when it is needed is handled at once" if ftype not in (*world.FAULTS, stops.KIND) else "a tripped pump is handled at once" if not patient else "no standby to lean on, or it is daytime"
            delay = dice.uniform(2, 8)
        else:
            action = "book it for the next day shift"
            reason = "the pump still runs, so it waits for the day shift" if ftype in world.FAULTS else "it was only a test, so it waits for the day shift"
            delay = company.wait_for_day_shift(t_fail, co) + dice.uniform(2, 6)
        fyi = dice.random() < self.fyi or (safety and spares > mandate)  # explain afterwards
        self.decisions.append(dict(engineer=eng, hour=t_fail, asset_id=asset_id, action=action, reason=reason,
                                   escalated=escalated, spares_sek=spares, fyi=fyi, urgent=safety or action == "call in a tech now"))
        return delay


def check_decisions(decisions, dated=None, co=None):
    bad, dated, co = [], dated or changes.load(), co or company.load()
    for d in decisions:
        mandate = co.fact("on-call mandate (SEK)", d["hour"])
        for k in ("engineer", "hour", "asset_id", "action", "reason"):
            if d.get(k) in (None, ""):
                bad.append(f"{d.get('asset_id')}: missing {k}")
        safety = is_safety(d["asset_id"], d["hour"], co) and dated.applies(SAFETY_RULE, d["hour"])
        if safety and (d["action"] != "call in a tech now" or d["escalated"]):
            bad.append(f"{d['asset_id']}: a safety asset fault was not acted on at once")
        if d["spares_sek"] > mandate and not d["escalated"] and not safety:
            bad.append(f"{d['asset_id']}: {d['spares_sek']:,.0f} SEK is above the mandate but was not escalated")
        if d["spares_sek"] <= mandate and d["escalated"]:
            bad.append(f"{d['asset_id']}: escalated although within the mandate")
    return bad


def inbox_items(decisions, week):
    """Inbox files (name -> text) for the week's above-mandate decisions."""
    out = {}
    for i, d in enumerate(x for x in decisions if x["escalated"] and 168.0 * week <= x["hour"] < 168.0 * (week + 1)):
        out[f"w{week + 1:03d}-{i + 1}-{d['asset_id']}.md"] = (
            f"# Above the on-call mandate: {d['asset_id']}\n\nAbove mandate: yes\n\n{d['engineer']} on call, sim hour {d['hour']:.0f}: "
            f"{d['reason']}. Default taken: {d['action']}. Your answer applies from the next night.\n")
    return out
