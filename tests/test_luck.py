"""Every event its own luck (decisions/every-event-its-own-luck-acceptance.md). Test numbers follow that list. All lives are invented."""
import json
import os
import subprocess
import sys
import time

import numpy as np
import pytest

from wpc import changes, checks, company, core, luck, oncall, world, worklog

NEVER = float("inf")
OWN = {s: 0.0 for s in core.STEPS}
SHARED = {**OWN, "luck": NEVER}
CAST = worklog.load_cast()
EVERY = changes.Changes({n: 1 for n in changes.load().weeks})
BEFORE = changes.Changes({n: w for n, w in EVERY.weeks.items() if n != luck.START})
PUMP = 5   # the one that gets the extra hour


def extra(c, kind, h, i=PUMP):
    """One more hour of work on one pump."""
    x = c.add_job(h, i, checks.JOB if kind == "look" else kind, 1.0, h, "somebody", "one more hour")
    if kind == "look":
        x.update(order=("one more look", dict(kind=checks.LOOK, question="", assets="")), sent=[], trade="mechanical")


def alone(seed, starts=OWN, days=730, at=None, do=None, **kw):
    c = core.alone(seed, 0, starts=starts, **kw)
    for h in range(24 * days):
        if h == at:
            do(c, h)
        c.step(float(h), 1.0)
    return c


def faults(c, but=None):
    return [(r["asset_id"], r["type"], r["onset_h"]) for r in c.truth if r["asset_id"] != but]


def still_there(a, b):
    """The share of faults in a that b has too: same pump, same kind, begun within 24 hours."""
    left, n = {}, 0
    for p, m, h in b:
        left.setdefault((p, m), []).append(h)
    for p, m, h in a:
        if near := [x for x in left.get((p, m), []) if abs(x - h) <= 24]:
            left[p, m].remove(min(near, key=lambda x: abs(x - h)))
            n += 1
    return n / len(a)


# 2
@pytest.fixture(scope="module")
def plain():
    return {s: alone(s) for s in range(100, 120)}


def pairs(plain, starts, kind, day):
    share, more = [], []
    for s, base in plain.items():
        me = base.pumps[PUMP].asset_id
        a, b = faults(base, me), faults(alone(s, starts, at=24 * day + 9, do=lambda c, h: extra(c, kind, h)), me)
        share.append(still_there(a, b))
        more.append(len(b) - len(a))
    return np.median(share), np.std(more, ddof=1)


@pytest.mark.parametrize("day", (30, 200, 400))
@pytest.mark.parametrize("kind", ("check", "PM", "look"))
def test_2_a_small_change_stays_small(plain, kind, day):
    same, spread = pairs(plain, OWN, kind, day)
    assert same >= 0.90 and spread <= 2


def test_2_the_shared_dice_fail_it():
    same, spread = pairs({s: alone(s, SHARED) for s in range(100, 106)}, SHARED, "check", 30)
    assert same < 0.75 and spread > 2


# 3
def sim(seed, dated=EVERY, weeks=52, at=None, do=None, monkeypatch=None):
    co, step = company.load(), core.Core.step

    def stepping(c, t, dt):
        if at is not None and t == at:
            do(c, t)
        step(c, t, dt)
    if at is not None:
        monkeypatch.setattr(core.Core, "step", stepping)
    res = world.run(seed=seed, hours=168 * weeks, step_min=60, record_every=24, co=co, dated=dated, cast=CAST, repair_delay=oncall.OnCall(seed, dated=dated, co=co))
    if at is not None:
        monkeypatch.undo()
    return res


def entries(res, seed, but):
    """{the job it is about: (author, text)}. A fault is known by its number on its pump, and by when it began."""
    rows, sides = worklog.build_log(res, CAST, seed)
    names = [e["event"] for e in worklog.make_events(res, seed)]
    return {n: (round(s["onset_h"] / 24), s["author"], *(r[k] for k in worklog.CONTENT)) for n, s, r in zip(names, sides, rows) if s["asset_id"] != but}


def test_3_the_log_says_the_same_about_what_was_not_touched(monkeypatch):
    same = both = total = 0
    for s in range(200, 210):
        a = sim(s)
        me = a.core.pumps[PUMP].asset_id
        b = sim(s, at=24 * 30 + 9, do=lambda c, h: extra(c, "check", h), monkeypatch=monkeypatch)
        x, y = entries(a, s, me), entries(b, s, me)
        there = [k for k in x if k in y and abs(x[k][0] - y[k][0]) <= 1]
        total, both, same = total + len(x), both + len(there), same + sum(x[k][1:] == y[k][1:] for k in there)
    print(f"jobs in both {both / total:.3f}, of those the same entry {same / both:.3f}")
    assert total > 500 and same / both >= 0.90


# 4
def odds(c):
    rec = c.truth
    done = [x["quality"] for x in (*rec, *c.pms) if x.get("quality")]
    mended = [r for r in rec if r["repair_h"] is not None]
    lead = [o["arrives"] - o["ordered"] for o in (*c.delivered, *c.orders)]
    return [len(rec), sum(r["fail_h"] is not None for r in rec), done.count("poor") / len(done), sum(bool(r.get("early")) for r in mended) / len(mended), np.mean(lead), sum(h for _, h, _ in c.hours)]


def compare(old, new):
    """How many standard errors the means differ by, for each measure."""
    runs = []
    for seeds, starts, dated in ((old, SHARED, BEFORE), (new, OWN, EVERY)):
        runs.append(np.array([odds(alone(s, starts, repair_delay=oncall.OnCall(s, dated=dated))) for s in seeds]))
    a, b = runs
    return (b.mean(0) - a.mean(0)) / np.sqrt(a.var(0, ddof=1) / len(a) + b.var(0, ddof=1) / len(b)), a.mean(0), b.mean(0)


def test_4_the_odds_are_the_same():
    z, a, b = compare(range(1000, 1100), range(2000, 2100))
    print(z.round(2), a.round(3), b.round(3))
    assert (abs(z) <= 2).all()


# 5
def mended(c, but=None):
    return [(r["asset_id"], r["type"], r["onset_h"], r["repair_h"]) for r in c.truth if r["asset_id"] != but]


def test_5_the_last_part_of_a_kind():
    """Somebody takes what is left of the seal kits just before the next job needs one."""
    differs = 0
    for s in range(300, 310):
        waited = []

        def gone(c, h):
            claim = c.claim

            def without(x, part, t):
                if part == "seal kit" and not waited:
                    waited.append(x["asset_id"])
                    c.shelf[part] = 0
                claim(x, part, t)
            c.claim = without
        a, b = alone(s), alone(s, at=24 * 30, do=gone)
        assert waited
        differs += mended(a, waited[0]) != mended(b, waited[0])
    assert differs >= 8


def test_5_a_tech_away_for_a_month():
    def away(c, h):
        for w in range(h // 168, h // 168 + 5):
            c._away["Leif", w] = True
    assert sum(mended(alone(s)) != mended(alone(s, at=24 * 28, do=away)) for s in range(300, 310)) >= 8


# 6
def test_6_no_pattern_between_neighbours():
    n, d = 4000, lambda seed, *name: luck.Luck(seed).draw(*name).random()
    pumps, jobs = [d(1, "x", ("seal", f"P{k}", 1)) for k in range(n + 1)], [d(1, "x", ("seal", "P1", k)) for k in range(n + 1)]
    seeds = [d(k, "x", ("seal", "P1", 1)) for k in range(n + 1)]
    for x in (pumps, jobs, seeds):
        assert abs(np.corrcoef(x[1:], x[:-1])[0, 1]) < 0.05 and abs(np.mean(x) - 0.5) < 0.02
    who = [luck.Luck(1).pick(["a", "b", "c", "d"], "who", k) for k in range(n)]
    assert all(abs(who.count(p) / n - 0.25) < 0.03 for p in "abcd")


def test_6_no_two_events_share_a_name(monkeypatch):
    monkeypatch.setattr(luck.Luck, "heard", [])
    worklog.build_log(sim(210), CAST, 210)
    heard = luck.Luck.heard
    kinds = {json.loads(n)[2] for n in heard}
    assert {"done well", "plants a defect", "cause", "carries", "sees", "false report", "goes", "delivery", "on call", "entry"} <= kinds
    assert len(heard) > 1000 and luck.clashes(heard) == []
    monkeypatch.setattr(core.Core, "event", lambda self, kind, asset_id: (kind, asset_id, 1))   # planted: every fault on a pump is its first
    monkeypatch.setattr(luck.Luck, "heard", [])
    sim(210)
    assert luck.clashes(luck.Luck.heard)


def test_6_names_cannot_run_together():
    a, b = luck.Luck(1).draw("a", "b c"), luck.Luck(1).draw("a b", "c")
    assert a.random() != b.random()


def test_who_goes_does_not_hang_on_who_else_could():
    l, crew = luck.Luck(3), ["Amir", "Leif", "Pelle", "Sven"]
    for k in range(200):
        goes = l.pick(crew, "goes", k)
        assert all(l.pick([p for p in crew if p != other], "goes", k) == goes for other in crew if other != goes)


# 7
ONE_LIFE = """
import hashlib, sys
sys.path.insert(0, {root!r})
from tests import test_luck as t
res = t.sim(211, weeks=20)
print(hashlib.sha256(repr((t.mended(res.core), t.worklog.build_log(res, t.CAST, 211))).encode()).hexdigest())
"""


def test_7_same_luck_in_a_new_process():
    root = str(core.ontology.ROOT)
    out = [subprocess.run([sys.executable, "-c", ONE_LIFE.format(root=root)], capture_output=True, text=True, check=True, cwd=root,
                          env={**os.environ, "PYTHONHASHSEED": h}).stdout for h in ("1", "2")]
    assert out[0] == out[1] and len(out[0]) == 65


# the switch
def test_before_the_start_week_nothing_moves():
    later = changes.Changes({**BEFORE.weeks, luck.START: 9})
    a, b = sim(212, BEFORE, weeks=8), sim(212, later, weeks=8)
    assert mended(a.core) == mended(b.core) and worklog.build_log(a, CAST, 212) == worklog.build_log(b, CAST, 212)
    a, b = sim(212, BEFORE, weeks=30), sim(212, later, weeks=30)
    early = lambda res: [(r, s) for r, s in zip(*worklog.build_log(res, CAST, 212)) if s["work_h"] < 168 * 8]
    assert early(a) == early(b) and len(early(a)) > 5 and mended(a.core) != mended(b.core)
    begun = lambda res: [(r["asset_id"], r["type"], r["onset_h"], r["dur_h"]) for r in res.truth if r["onset_h"] < 168 * 8]
    assert begun(a) == begun(b)
    coming = lambda res: sorted((o["part"], o["ordered"], o["arrives"]) for o in (*res.core.orders, *res.core.delivered) if o["ordered"] < 168 * 8)
    assert coming(a) == coming(b)


# 9
def test_9_fast_enough():
    def cost(starts):
        begin = time.process_time()
        alone(400, starts, days=365)
        return time.process_time() - begin
    ratio = min(min(cost(OWN) for _ in range(4)) / min(cost(SHARED) for _ in range(4)) for _ in range(2))
    print(f"a year of the core takes {ratio:.2f} times as long")
    assert ratio <= 1.2
