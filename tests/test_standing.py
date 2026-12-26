"""Machines that stand still (decisions/a-standby-can-fail-acceptance.md). Test numbers follow that list."""
import copy
import json
import random
import shutil
from datetime import datetime
from pathlib import Path

import numpy as np
import pytest

from wpc import changes, core, grapevine, kpi, nightrun, oncall, ontology, package, replay, report, reportspush, standing, water, world, worklog

from . import where

ROOT = Path(__file__).resolve().parent.parent
O, NET, CAST = ontology.load(), water.load(), worklog.load_cast()
ALL = changes.Changes({n: 1 for n in changes.load().weeks})
WITHOUT = changes.Changes({n: 1 for n in changes.load().weeks if n != "core-6-standing"})
DRY = changes.Changes({n: 1 for n in changes.load().weeks if not n.startswith("water-")})
GEN = "WC1-PL-EL-GEN01"
PAIRS = {k: r["pumps"] for k, r in NET.links.items() if r["kind"] == "station" and len(r["pumps"]) == 2}
ON = {s: 0.0 for s in core.STEPS}


def life(seed, dated=ALL, hours=168 * 26, step=30, co=None, **kw):
    oc = oncall.OnCall(seed, dated=dated, co=co)
    res = world.run(seed=seed, hours=hours, step_min=step, record_every=kw.pop("record_every", 4), cast=CAST, dated=dated, repair_delay=oc, co=co, **kw)
    res.oncall = oc
    return res


def truth(res):
    return [{k: v for k, v in e.items() if k != "job"} for e in res.truth]


def machines(n, days, kind="booster pump"):
    ps = [core._Pump(f"X-{i}", kind, "standby") for i in range(n)]
    return standing.Standing(O["standing"], ps, 1, {p.asset_id: (kind, days, 0.0) for p in ps})


@pytest.mark.parametrize("seed", range(5))
def test_1_off_is_off(seed, monkeypatch):
    before = life(seed, WITHOUT)
    o = copy.deepcopy(O)
    for f in o["standing"]["faults"].values():
        f["effect"] = 0.0
    monkeypatch.setattr(ontology, "load", lambda *a: o)
    now = life(seed)
    assert truth(before) == truth(now) and all((v == now.arrays()[k]).all() for k, v in before.arrays().items())
    assert worklog.build_log(before, CAST, seed) == worklog.build_log(now, CAST, seed)


def test_2_standing_still_matters():
    year = sum(machines(400, 365).has(i, standing.STUCK) for i in range(400)) / 400
    s = machines(400, 0)
    refused = 0
    for month in range(12):
        s.tick(365 / 12)
        for i in range(400):
            refused += s.has(i, standing.STUCK)
            s.restart(i, standing.STUCK)
    print("refused after a year", year, "per monthly start", refused / 4800)
    assert year >= 0.40 and refused / 4800 <= 0.05


def test_2_the_step_does_not_matter():
    a, b = machines(300, 0), machines(300, 0)
    a.tick(200.0)
    for _ in range(800):
        b.tick(0.25)
    assert [a.has(i, standing.STUCK) for i in range(300)] == [b.has(i, standing.STUCK) for i in range(300)]


def standby(seed, every_h, days=730):
    """One standby pump that is started every so many hours by a person, and never runs on its own."""
    p, seen = core._Pump("WC1-PL-IN-RWP03", "raw water pump", "standby"), []
    c = core.Core([p], seed, [], starts=ON)
    for k in range(days * 24):
        c.step(float(k), 1.0)
        if k and k % every_h == 0 and not p.refused:
            seen.append(c.try_start(p.asset_id, float(k), "somebody") == "refuses")
    return len(seen), sum(seen), sum(e["type"] in ("seal", "winding") for e in c.truth)


def test_3_starting_is_not_free():
    got = {e: np.sum([standby(s, e) for s in range(40)], axis=0) for e in (1, 24 * 30, 24 * 365)}
    per = {e: r / n for e, (n, r, _) in got.items()}
    print({e: dict(starts=int(n), refused=int(r), wear=int(w)) for e, (n, r, w) in got.items()})
    assert per[1] < per[720] < per[8760]
    assert got[1][2] > got[720][2] and got[1][2] > got[8760][2]
    everything = " ".join(p.read_text().lower() for p in (ROOT / "src/wpc/standing.py", ROOT / "ontology/sim.yaml"))
    assert "best interval" not in everything and "optim" not in everything


def stuck(asset, days=1e6):
    return {asset: ("booster pump", days, 0.0)}


@pytest.mark.parametrize("station", PAIRS)
def test_4_a_refusal_reaches_the_water(station):
    duty, spare = PAIRS[station]
    zone, i = station.replace("station", "zone"), list(NET.zones).index(station.replace("station", "zone"))
    runs = {n: life(3, hours=1, step=5, record_every=1, forced={duty: (0, 99)}, stood=s) for n, s in (("sound", {}), ("stuck", stuck(spare)))}
    a, b = (np.array(runs[n].zones.supply).sum(0) for n in ("sound", "stuck"))
    assert runs["stuck"].zones.now[1][zone] == 0 and b[i] / a[i] < 0.001 and runs["sound"].zones.missing[zone] <= 1e-4 * runs["sound"].zones.asked[zone]
    assert all(abs(b[j] / a[j] - 1) < 0.001 for j in range(len(a)) if j != i)
    e = next(e for e in runs["stuck"].truth if e.get("refused"))
    assert e["asset_id"] == spare and e["type"] == "stuck"


@pytest.mark.parametrize("seed", (1, 2, 3))
def test_5_it_adds_up(seed):
    first = {p: ("booster pump", 1e6, 0.0) for ps in PAIRS.values() for p in ps[1:]}
    res = life(seed, stood=first)
    assert sum(bool(e.get("refused")) for e in res.truth) > 0
    for books in (res.zones.books, res.zones.chlorine.books):
        assert books.error() <= 1e-9 and books.steps


def test_6_same_rule_for_both():
    answers = []
    for ask in (lambda c, p: c.refuses(p, 1.0), lambda c, p: c.try_start(p.asset_id, 1.0, "somebody") == "refuses"):
        ps = [core._Pump(f"WC1-NW-X{i}-BP01", "booster pump", "standby") for i in range(400)]
        c = core.Core(ps, 5, [], starts=ON, stood={p.asset_id: (p.kind, 300.0, 0.0) for p in ps})
        answers.append([ask(c, p) for p in ps])
    assert answers[0] == answers[1] and 50 < sum(answers[0]) < 350


def test_7_the_ordinary_repair_flow():
    n = 0
    for seed in range(6):
        res = life(seed, DRY, hours=168 * 52, step=60, record_every=24)
        rows, sides = worklog.build_log(res, CAST, seed)
        for e in (e for e in res.truth if e.get("refused")):
            x = e["job"]
            asked = [d for d in res.oncall.decisions if d["asset_id"] == e["asset_id"] and abs(d["hour"] - e["onset_h"]) < 0.01]
            assert asked and x["states"][0][0] == "reported" and x["trade"] == "mechanical"
            if e["repair_h"] is not None:
                n += 1
                assert e["who"] and e["hours"] > 0 and x["stints"] and e["repair_h"] > e["fail_h"]
                s = next(s for s in sides if s["kind"] == "corrective" and res.truth[s["event_idx"]] is e)
                assert s["true_cause"] == "stuck" and s["author"] == e["who"]
        waiting = {x["asset_id"] for x in res.core.jobs if x["kind"] in O["standing"]["faults"]}
        assert {m.asset_id for m in res.core.machines if m.refused} == waiting
        assert kpi.check_inputs(res, rows, sides) == [] and worklog.validate_timing(sides) == [] and oncall.check_decisions(res.oncall.decisions, DRY) == []
        kpi.table(kpi.compute(res, rows, sides))
    print("refusals repaired", n)
    assert n > 5


def published(res, seed, tmp):
    rows, sides = worklog.build_log(res, CAST, seed)
    out = []
    for w in range(int(res.t[-1] // 168) + 1):
        path, _ = report.write_weekly(res, rows, sides, w, tmp, ROOT, decisions=res.oncall.decisions)
        gv, _ = grapevine.write_week(res, sides, CAST, w, seed, tmp / "g")
        out += [path.read_text(), gv.read_text(), kpi.table(kpi.compute(res, rows, sides, 168.0 * w, 168.0 * (w + 1)))]
    return out


def test_8_hidden_until_asked(tmp_path):
    spare = PAIRS["station 2"][1]
    for seed in range(20):
        a = life(seed, hours=168 * 3, stood=stuck(GEN) | {GEN: ("backup generator", 0.0, 0.0)})
        if not a.arrays()[spare, "running"].any():
            break
    b = life(seed, hours=168 * 3, stood=stuck(spare) | {GEN: ("backup generator", 1e6, 1e6)})
    assert b.core.standing.has(next(i for i, m in enumerate(b.core.machines) if m.asset_id == spare), standing.STUCK)
    assert not a.arrays()[spare, "running"].any() and published(a, seed, tmp_path / "a") == published(b, seed, tmp_path / "b")
    # and once it is asked, the report says so
    c = life(seed, hours=168, stood=stuck(spare), forced={PAIRS["station 2"][0]: (50, 60)})
    assert f"{spare}: did not start when asked" in published(c, seed, tmp_path / "c")[0]


def test_8_not_in_what_leaves_the_night_host(tmp_path):
    (tmp_path / "state.json").write_text(json.dumps({"seed": 1, "week": 2, "plant": {"standing.csv": "abc"}}))
    assert "standing" not in json.dumps(reportspush.sim_state(tmp_path, ROOT))


@pytest.mark.parametrize("week,was", [(3, "be54950f6dd66386"), (6, "3e34699d35eb9d6f"), (7, "dddeb377e124d5fc")])   # replay.fingerprint, taken before the standbys were built
def test_9_finished_weeks_stay(week, was):
    assert changes.load().weeks["core-6-standing"] >= 9
    assert replay.fingerprint(replay.life(11, week)).startswith(was)


def test_9_a_changed_file_is_refused_once_a_week_has_run_with_it(tmp_path):
    root = tmp_path / "r"
    for f in ("org", "decisions", "hidden"):
        shutil.copytree(ROOT / f, root / f)
    shutil.copy(where.HERE.file, root)
    listed = (root / "decisions/dated-changes.csv")
    listed.write_text("\n".join(",".join([l.split(",")[0], "1", l.split(",")[2]]) if n else l for n, l in enumerate(listed.read_text().splitlines())) + "\n")
    go = lambda n: nightrun.run_night(root, tmp_path / "o", n, free=lambda: 0.9, cast=CAST)
    assert go("n1")["ran"]
    p = root / where.PLANT / standing.FILE
    p.write_text(p.read_text().replace(GEN, GEN[:-1] + "2"))
    with pytest.raises(water.NetworkError, match="standing.csv changed"):
        go("n2")


@pytest.mark.parametrize("old,new,why", [("booster pump", "rowing boat", "knows no machine 'rowing boat'"), (",note\n", ",why\n", "the first line must be"),
                                         ("WC1-NW-BS2-BP02,booster pump,", "WC1-NW-BS2-BP02,booster pump,x", "must be a number from 0 up"), ("BS2-BP02", "BS3-BP02", "there twice")])
def test_a_broken_file_is_refused(tmp_path, old, new, why):
    for f in ("org", "decisions", "hidden"):
        shutil.copytree(ROOT / f, tmp_path / f)
    shutil.copy(where.HERE.file, tmp_path)
    p = tmp_path / where.PLANT / standing.FILE
    assert old in p.read_text()
    p.write_text(p.read_text().replace(old, new))
    with pytest.raises(water.NetworkError, match=why):
        standing.load(tmp_path)


def generator(seed, stood, unloaded):
    return core.Core([core._Pump("WC1-PL-HL-HLP01", "high-lift pump", "duty")], seed, [], starts=ON, stood={GEN: ("backup generator", stood, unloaded)})


def test_11_the_generator():
    answers = {}
    for name, load in (("start", False), ("load test", True)):
        answers[name] = [generator(s, 60.0, 900.0).try_start(GEN, 1.0, "somebody", load) for s in range(200)]
    plain, loaded = answers["start"], answers["load test"]
    print({k: {x: v.count(x) for x in set(v)} for k, v in answers.items()})
    assert set(plain) == {"starts", "refuses"} and set(loaded) == {"refuses", "carries its load", "does not carry its load"}
    assert [a == "refuses" for a in plain] == [b == "refuses" for b in loaded]   # the load decides nothing about the start
    assert loaded.count("does not carry its load") > 50


def test_11_a_generator_that_fails_becomes_a_job():
    c = generator(1, 1e6, 0.0)
    assert c.try_start(GEN, 0.0, "somebody") == "refuses" and c.try_start(GEN, 1.0, "somebody") == "refused before"
    for k in range(24 * 60):
        c.step(float(k), 1.0)
    e = next(e for e in c.truth if e.get("refused"))
    assert e["repair_h"] and e["who"] and e["fail_h"] is None and not c.machines[1].refused
    assert not any(p["asset_id"] == GEN for p in c.pms)
