"""The on-call maintenance engineer, as a rules stand-in with a personality. Standalone.

Acceptance: decisions/2026-12-20-oncall-acceptance.md. The engineer's decision sets how long a fully developed
fault waits for repair; above the mandate the job waits for the owner and an inbox item is written.
"""
import random

from . import assets, changes, kpi, world, worklog

MANDATE_SEK = 20000.0
FYI = 0.05
SAFETY_TYPES = {"dosing pump", "analyser", "level transmitter", "telemetry unit"}
SAFETY_RULE = "oncall-safety"  # its start week is in decisions/dated-changes.csv
_ROWS = assets.build()
SAFETY = {r["asset_id"] for r in _ROWS if r["criticality"] == "A" and r["asset_type"] in SAFETY_TYPES}
STANDBY = {r["asset_id"]: any(o["duty"] == "standby" and o["parent_id"] == r["parent_id"] for o in _ROWS)
           for r in _ROWS if r["level"] == "asset"}


def wait_for_day_shift(hour):
    """Hours until a day shift (07:00 to 15:00) is on."""
    h = hour % 24
    return 0.0 if 7 <= h < 15 else (7 - h) % 24


class OnCall:
    def __init__(self, seed=0, mandate=MANDATE_SEK, fyi=FYI, dated=None):
        self.rng = random.Random(seed * 31337 + 5)
        self.mandate, self.fyi, self.decisions = mandate, fyi, []
        self.dated = dated or changes.load()

    @staticmethod
    def engineer(t):
        return "Sara" if int(t // 168) % 2 == 0 else "Jocke"

    def __call__(self, asset_id, ftype, t_fail, base):
        eng = self.engineer(t_fail)
        spares = kpi.SPARES[worklog.KNOW[ftype]["spares"]]
        h = t_fail % 24
        night = h >= 22 or h < 6
        trips = world.FAULTS[ftype]["trips"]
        safety = asset_id in SAFETY and self.dated.applies(SAFETY_RULE, t_fail)
        escalated = spares > self.mandate and not safety
        if safety:
            action = "call in a tech now"
            reason = "a fault on a class A asset that can affect water safety is acted on at once, whatever the cost"
            delay = self.rng.uniform(2, 8)
        elif escalated:
            action = "status quo; inbox item for the owner"
            reason = f"the spare costs {spares:,.0f} SEK, above the {self.mandate:,.0f} SEK mandate"
            delay = base + 24 + self.rng.uniform(0, 24)
        elif trips and eng == "Sara" and night and STANDBY.get(asset_id):
            action = "run on the standby pump, call in a tech in the morning"
            reason = "a tripped pump at night with a standby behind it can wait for the day shift"
            delay = wait_for_day_shift(h) + self.rng.uniform(2, 6)
        elif trips:
            action = "call in a tech now"
            reason = "a tripped pump is handled at once" if eng == "Jocke" else "no standby to lean on, or it is daytime"
            delay = self.rng.uniform(2, 8)
        else:
            action = "book it for the next day shift"
            reason = "the pump still runs, so it waits for the day shift"
            delay = wait_for_day_shift(h) + self.rng.uniform(2, 6)
        fyi = self.rng.random() < self.fyi or (safety and spares > self.mandate)  # explain afterwards
        self.decisions.append(dict(engineer=eng, hour=t_fail, asset_id=asset_id, action=action, reason=reason,
                                   escalated=escalated, spares_sek=spares, fyi=fyi))
        return delay


def check_decisions(decisions, mandate=MANDATE_SEK, dated=None):
    bad, dated = [], dated or changes.load()
    for d in decisions:
        for k in ("engineer", "hour", "asset_id", "action", "reason"):
            if d.get(k) in (None, ""):
                bad.append(f"{d.get('asset_id')}: missing {k}")
        safety = d["asset_id"] in SAFETY and dated.applies(SAFETY_RULE, d["hour"])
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
