"""Is a machine there (decisions/is-the-dosing-pump-there-acceptance.md). Test numbers follow that list.

The facts here are invented and both answers are tried. Nothing here reads what WaterCo's plant answers."""
import re
from pathlib import Path

import pytest

from wpc import changes, checks, company, core, grapevine, historian, kpi, nightrun, package, plant, replay, report, walkdown, water, world, worklog

from . import where
from .frozen import copy_package
from .test_checks import CAST, DRY, ROOT, WHY, done, life, line, order

PUMP = "WC1-PL-L2-DOS03"
FILE = f"{where.PLANT}/{checks.DATED}"


def fact(root, answer, week, asset=PUMP, question=checks.IT):
    (Path(root) / FILE).write_text(",".join(checks.DATED_FIELDS) + f"\n{asset},{question},{answer},,{week}\n")


def firm(tmp, answer=None, week=3, *lines):
    """WaterCo with these orders, and one invented fact from a week on, or none."""
    root = order(tmp, *lines)
    (root / FILE).unlink(missing_ok=True)
    if answer:
        fact(root, answer, week)
    return company.load(root)


def ask(week=3):
    return line("is it there", "fact", PUMP, who="Linda;Amir", week=week, question=checks.IT)


def before(res, hour):
    """Everything recorded before an hour."""
    n = sum(1 for t in res.t if t < hour)
    return ({k: v[:n] for k, v in res.series.items()}, [(e["asset_id"], e["type"], e["onset_h"]) for e in res.truth if e["onset_h"] < hour],
            [(p["asset_id"], p["work_h"]) for p in res.pms if p["work_h"] < hour])


@pytest.mark.parametrize("answer", checks.THERE)
def test_1_the_same_until_the_week(tmp_path, answer):
    plain = life(firm(tmp_path / "a"), weeks=12, step=60)
    with_ = life(firm(tmp_path / "b", answer, week=9), weeks=12, step=60)
    assert before(plain, 168.0 * 8) == before(with_, 168.0 * 8)


@pytest.mark.parametrize("answer", checks.THERE)
def test_2_it_is_answered(tmp_path, answer):
    res = life(firm(tmp_path, answer, 3, ask()), weeks=4)
    got = done(res, "is it there")
    assert [(c["asset_id"], c["who"], c["said"]) for c in got] == [(PUMP, ["Linda", "Amir"], f"{checks.IT}: {answer}")]
    rows, sides = worklog.build_log(res, CAST, 3)
    text = "\n".join(report.write_weekly(res, rows, sides, w, tmp_path / "o", ROOT, decisions=res.oncall.decisions)[0].read_text() for w in range(4))
    assert len(re.findall(rf"- is it there, {PUMP}: .*: {checks.IT}: {answer}\n", text + "\n")) == 1
    assert kpi.check_inputs(res, rows, sides) == [] and worklog.validate_timing(sides) == []


def test_3_what_is_not_there_does_nothing(tmp_path):
    hour = 168.0 * 2
    co = firm(tmp_path, "no", 3, ask(), line("look", every=7, assets=PUMP))
    res = life(co, weeks=30)
    at = [n for n, t in enumerate(res.t) if t >= hour]
    for tag in ("running", "current_a", "vib_rms_mm_s", "temp_c"):
        assert {res.series[PUMP, tag][n] for n in at} == {0.0}, tag
    assert any(res.series[PUMP, "running"][:at[0]])
    assert not [e for e in res.truth if e["asset_id"] == PUMP and e["onset_h"] >= hour]
    assert not [e for e in res.truth if e["asset_id"] == PUMP and e["repair_h"] is not None and e["repair_h"] >= hour]
    assert not [p for p in res.pms if p["asset_id"] == PUMP and p["work_h"] >= hour]
    assert not [x for x in res.core.jobs if x["asset_id"] == PUMP and "order" not in x]
    assert not [x for x in res.core.finished if x["asset_id"] == PUMP and "order" not in x and x["states"][-1][1] >= hour]
    assert not [c for c in res.checks if c["asset_id"] == PUMP and c["told_h"] >= hour]
    assert not [s for s in res.core.sights if s["asset_id"] == PUMP and s["t"] >= hour]
    assert {c["said"] for c in done(res, "look") if c["t"] >= hour} == {"there is nothing there"}
    rows, sides = worklog.build_log(res, CAST, 3)
    assert not [s for s in sides if s["asset_id"] == PUMP and s["work_h"] >= hour and s["kind"] != "check"]
    assert all(line.split(",")[1].split()[0] != f"asset_id={PUMP}" for line, _ in historian.lines(res, hour, 168.0 * 30))
    gv = grapevine.week_lines(res, sides, CAST, 20, 3, false_rate=1.0, rumour_rate=1.0)
    assert not [x for x in gv if x["asset_id"] == PUMP]
    assert kpi.check_inputs(res, rows, sides) == []
    there = lambda week: PUMP in {r["asset_id"] for r in plant.true_plant(co.package.file, week)}
    assert not there(3)


def test_3_what_was_open_is_dropped():
    """A defect, a job somebody is on and a part set aside for it, all open in the hour the machine goes."""
    p, co = core._Pump(PUMP, "dosing pump", "duty"), company.load()
    known = checks.Facts({(PUMP, checks.IT): "no"}, since={(PUMP, checks.IT): 2})
    c = core.Core([p], 3, [], co=co, starts={s: 0.0 for s in core.STEPS}, facts=known, cast=CAST, repair_delay=lambda *a: 24.0)
    c.deliveries(0.0)
    c.plant(0, c.modes.index("bearing"), 0.0)
    part = next(iter(c.shelf))
    x = c.add_job(0.0, 0, "PM", 2.0, 0.0, "somebody", "a try")
    c.claim(x, part, 0.0)
    had = c.shelf[part]
    x.update(person="Leif", stints=[["Leif", 0.0, None, False]])
    c.take_away(167.0)
    assert c.jobs == [x] and c.open
    c.take_away(168.0)
    assert c.jobs == [] and c.open == [] and p.defects == {} and not c.free[0].any()
    assert c.dropped == [x] and x["stints"][-1][2] == 168.0 and c.shelf[part] == had + 1
    assert c.truth[0]["gone_h"] == 168.0 and c.truth[0]["repair_h"] is None


def test_3_what_is_there_goes_on(tmp_path):
    plain = life(firm(tmp_path / "a"), weeks=8)
    co = firm(tmp_path / "b", "yes", 3)
    assert replay.fingerprint(plain) == replay.fingerprint(life(co, weeks=8))
    found = lambda week: {r["asset_id"] for r in plant.true_plant(co.package.file, week)}
    assert PUMP not in found(2) and PUMP in found(3)
    c = walkdown.compare(where=co.package.file, week=3)
    assert PUMP not in [r["asset_id"] for r in c["missing"]] and PUMP in c["present"]


def test_4_the_old_walkdown_stands(tmp_path):
    for answer in checks.THERE:
        co = firm(tmp_path / answer, answer, 3)
        plain = firm(tmp_path / f"plain {answer}")
        assert walkdown.report(where=co.package.file) == walkdown.report(where=plain.package.file)
        assert plant.true_plant(co.package.file, 2) == plant.true_plant(plain.package.file)


@pytest.mark.parametrize("answer", checks.THERE)
def test_5_the_others_do_not_move(tmp_path, answer):
    a, b = life(firm(tmp_path / "a"), weeks=12), life(firm(tmp_path / "b", answer, 3), weeks=12)
    assert [p.asset_id for p in a.core.pumps] == [p.asset_id for p in b.core.pumps]
    others = [i for i, p in enumerate(a.core.pumps) if p.asset_id != PUMP]
    assert all(a.core.rng[i].getstate()[0] == b.core.rng[i].getstate()[0] for i in others)

    def first(res):   # each other machine's first fault of its own: its dice and its wear, not somebody's work
        out = {}
        for e in res.truth:
            if not e["planted"] and not e.get("refused") and e["asset_id"] != PUMP:
                out.setdefault(e["asset_id"], (e["type"], e["onset_h"], e["dur_h"]))
        return out
    assert first(a) == first(b) and first(a)
    days = lambda res: {(p["asset_id"], p["due_h"]) for p in res.pms if p["asset_id"] != PUMP and p["due_h"] < 168 * 10}
    assert days(a) == days(b)


@pytest.mark.parametrize("answer,week,asset,why", [
    ("perhaps", 3, PUMP, "is answered yes or no"), ("no", 0, PUMP, "not a whole number"), ("no", 3, "WC1-PL-L2-DOS99", "no such machine")])
def test_6_a_broken_row_is_refused(tmp_path, answer, week, asset, why):
    root = order(tmp_path)
    fact(root, answer, week, asset)
    with pytest.raises(water.NetworkError, match=why):
        checks.facts(root)


@pytest.mark.parametrize("answer,week", [(None, 3), ("no", 5)])
def test_6_an_order_before_the_answer_is_refused(tmp_path, answer, week):
    with pytest.raises(company.CompanyError, match="cannot answer the question 'is it there' for " + PUMP):
        life(firm(tmp_path, answer, week, ask(3)), weeks=1)


def test_1_and_6_the_night(tmp_path):
    root = order(tmp_path / "r")
    (root / FILE).unlink(missing_ok=True)
    go = lambda n: nightrun.run_night(root, tmp_path / "o", n, free=lambda: 0.9, cast=CAST)
    assert go("n1")["ran"]
    fact(root, "no", 1)   # it would have held in the week that has run
    with pytest.raises(water.NetworkError, match="has run without it"):
        go("n2")
    fact(root, "no", 2)
    assert go("n2")["ran"]
    kept = (root / FILE).read_text()
    for changed in ("yes", None):
        fact(root, changed, 2) if changed else (root / FILE).unlink()
        with pytest.raises(water.NetworkError, match=PUMP):
            go("n3")
    (root / FILE).write_text(kept)
    assert go("n3")["ran"]


def test_the_row_in_the_plant_is_sound():
    """WaterCo's own row: it loads and begins in a week that had not run. Its answer is not looked at here."""
    rows = checks.dated()
    assert set(rows) == {(PUMP, checks.IT)} and rows[PUMP, checks.IT]["from_week"] == "13"
