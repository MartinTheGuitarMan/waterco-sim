"""Nobody writes work orders from the sofa (decisions/no-sofa-writing-acceptance.md). Test numbers follow that list."""
from pathlib import Path

import pytest

from wpc import changes, company, nightrun, oncall, replay, report, world, worklog

from .test_company import bare, firm

ROOT = Path(__file__).resolve().parent.parent
CAST = worklog.load_cast()
TIMES = {"time", company.RUNNING}   # who writes later may also remember the hour differently; the rest is text
LISTED = changes.load().weeks
FULL = {n: 1 for n in LISTED if not n.startswith("water-")}
OLD = {n: w for n, w in FULL.items() if n != "log-1-at-work"}
WEEKS = 26


def life(seed, weeks=WEEKS, dated=FULL, co=None, step=30):
    dated = changes.Changes(dated)
    return world.run(seed=seed, start=nightrun.START, hours=168 * weeks, step_min=step, record_every=24, cast=CAST, dated=dated, co=co,
                     repair_delay=oncall.OnCall(seed, dated=dated, co=co))


def outside(res, sides):
    return [s for s in sides if not res.core.present(s["author"], s["logged_h"] + 1e-6) and not res.core.present(s["author"], s["logged_h"])]


@pytest.mark.parametrize("part", range(4))
def test_1_2_3_over_20_seeds(part):
    sofa = moved = same = 0
    for seed in range(part * 5, part * 5 + 5):
        res = life(seed, co=bare())   # with a pump off the register, a later entry may name another one
        rows, sides = worklog.build_log(res, CAST, seed)
        res.write_from = float("inf")   # the same life, written the old way
        old_rows, old = worklog.build_log(res, CAST, seed)
        assert rows and outside(res, sides) == [] and worklog.validate_timing(sides) == []
        sofa += len(outside(res, old))
        for r, s, r0, s0 in zip(rows, sides, old_rows, old, strict=True):
            assert s["logged_h"] >= s0["logged_h"] >= s0["work_h"]
            assert {k: v for k, v in r.items() if k not in TIMES} == {k: v for k, v in r0.items() if k not in TIMES}
            if res.core.present(s0["author"], s0["logged_h"]):
                assert r == r0
                same += 1
            else:
                moved += 1
    print("sofa entries the old way", sofa, "moved", moved, "unchanged", same)
    assert sofa and moved and same


def test_4_not_lost_not_twice():
    res = life(3, step=60)
    rows, sides = worklog.build_log(res, CAST, 3)
    last = int(max(s["logged_h"] for s in sides) // 168) + 1
    shown = [r["entry_id"] for w in range(last) for r, _ in report.facts(res, rows, sides, w)["logged"]]
    assert sorted(shown) == sorted(r["entry_id"] for r in rows)
    assert any(s["logged_h"] // 168 > s["work_h"] // 168 for s in sides)


def test_5_the_files_decide(tmp_path):
    root = firm(tmp_path, ("day shift starts (hour),7", "day shift starts (hour),9"), ("day shift ends (hour),15", "day shift ends (hour),18"))
    res = life(4, co=company.load(root))
    _, sides = worklog.build_log(res, CAST, 4)
    hours = [s["logged_h"] % 24 for s in sides if not any(c for x in res.core.finished for p, a, b, c in x["stints"] if p == s["author"] and a <= s["logged_h"] <= b)]
    assert hours and min(hours) >= 9 and max(hours) < 18 and 9.0 in hours and max(hours) > 15


def test_5_somebody_who_left():
    res = life(4, weeks=4)
    core = res.core
    core.co = company.Company(core.co.facts, {**core.co.crew, "Amir": {**core.co.crew["Amir"], 3: {**core.co.crew["Amir"][1], "role": "left"}}}, core.co.spares)
    friday = 168 * 2 - 24 * 2 - 9.5   # 14:30 on the last Friday
    assert core.next_present("Amir", friday + 5) is None
    assert worklog.writing_time(res)("Amir", friday + 5, friday) == friday


BEFORE = {n: w for n, w in LISTED.items() if n != "log-1-at-work"}


def test_6_finished_weeks_stay(monkeypatch):
    assert LISTED["log-1-at-work"] >= 6
    new, old = (life(11, weeks=5, dated=d, step=5) for d in (LISTED, BEFORE))
    a, b = (worklog.build_log(r, CAST, 11) for r in (new, old))
    for w in range(5):
        x, y = (report.facts(r, *log, w)["logged"] for r, log in ((new, a), (old, b)))
        assert [r for r, _ in x] == [r for r, _ in y]
    assert outside(new, [s for s in a[1] if 168 * 3 <= s["logged_h"] < 168 * 5])   # sofa entries included
    now = replay.digest(11, 4)
    monkeypatch.setattr(changes, "load", lambda *a: changes.Changes(BEFORE))
    assert replay.digest(11, 4) == now
