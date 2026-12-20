import copy
import statistics
from pathlib import Path

from wpc import oncall, report, world, worklog

CAST = worklog.load_cast()


def call(oc, ftype, t, asset="WC1-PL-HL-HLP01", base=20.0):
    return oc(asset, ftype, t, base)


def test_rota():
    oc = oncall.OnCall(1)
    for t, want in ((10, "Sara"), (170, "Jocke"), (340, "Sara"), (500, "Sara"), (510, "Jocke")):
        call(oc, "bearing", t)
        assert oc.decisions[-1]["engineer"] == want


def test_mandate():
    oc = oncall.OnCall(1)
    for ft in worklog.TYPES:
        for t in (10, 200, 3 * 24 + 2):
            call(oc, ft, t)
    for d in oc.decisions:
        assert d["escalated"] == (d["spares_sek"] > 20000)
    assert any(d["escalated"] for d in oc.decisions) and any(not d["escalated"] for d in oc.decisions)
    items = oncall.inbox_items(oc.decisions, 0)
    assert items and all("Above mandate: yes" in v for v in items.values())


def test_personality():
    share = {}
    for eng, t0 in (("Sara", 0), ("Jocke", 168)):
        oc = oncall.OnCall(2)
        n = 0
        for day in range(300):
            t = t0 + (day % 7) * 24 + 1 + (day % 4)  # hours 1 to 4, night, inside the week
            call(oc, "bearing", t)
            n += 1
        share[eng] = sum("morning" in d["action"] for d in oc.decisions) / n
    assert share["Sara"] >= share["Jocke"] + 0.2 and share["Jocke"] == 0


def test_escalated_jobs_wait_longer():
    oc = oncall.OnCall(3)
    esc, within = [], []
    for i in range(200):
        t = 8 + 24 * (i % 6) + 0.1 * i  # day hours
        esc.append(call(oc, "winding", t))
        within.append(call(oc, "bearing", t))
    assert statistics.mean(esc) - statistics.mean(within) >= 24


def test_neutral_hook_keeps_the_sim():
    plain = world.run(seed=5, hours=24 * 60, step_min=60, record_every=24)
    hooked = world.run(seed=5, hours=24 * 60, step_min=60, record_every=24, repair_delay=lambda a, f, t, base: base)
    assert plain.truth == hooked.truth
    assert all(list(plain.series[k]) == list(hooked.series[k]) for k in plain.series)


def test_report_lists_decisions_without_leaking(tmp_path):
    oc = oncall.OnCall(4)
    res = world.run(seed=4, hours=24 * 28, step_min=60, record_every=1, repair_delay=oc)
    rows, sides = worklog.build_log(res, CAST, 4)
    assert oc.decisions and oncall.check_decisions(oc.decisions) == []
    for d in oc.decisions:
        assert d["engineer"] and d["reason"]
    week = int(oc.decisions[0]["hour"] // 168)
    text = report.render_decisions([d for d in oc.decisions if week * 168 <= d["hour"] < (week + 1) * 168], res.start)
    assert oc.decisions[0]["asset_id"] in text and "onset" not in text.lower() and "severity" not in text.lower()


def test_fyi_rate():
    oc = oncall.OnCall(5)
    for i in range(1200):
        call(oc, "bearing", 8 + (i % 150))
    share = sum(d["fyi"] for d in oc.decisions) / len(oc.decisions)
    assert abs(share - 0.05) <= 0.03


def test_planted_bad_decision_is_rejected():
    oc = oncall.OnCall(1)
    call(oc, "winding", 10)
    assert oncall.check_decisions(oc.decisions) == []
    bad = copy.deepcopy(oc.decisions)
    bad[0]["escalated"] = False
    assert any("above the mandate" in p for p in oncall.check_decisions(bad))
