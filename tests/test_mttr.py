"""MTTR from the alarm and the log. Checks 1 to 11 of decisions/measure-mttr-acceptance.md. Never prints or names what seed 11 holds."""
import copy
import random
import shutil
import statistics
from datetime import datetime, timedelta
from functools import cache
from pathlib import Path

import pytest

from wpc import company, dashboard, grapevine, kpi, nightrun, report, reportspush, world, worklog

from . import where
from .test_dashboard import make

ROOT = Path(__file__).resolve().parent.parent
CAST = worklog.load_cast()
PERFECT = {k: {**v, "log_quality": 1.0, "log_delay": 0.0} for k, v in CAST.items()}
START = datetime(2027, 1, 4)
COLUMNS = "entry_id; asset_id; symptom; cause; fix; time; spares"
HOURS = 24 * 120


def firm(tmp, week=None):
    """WaterCo's files, with the new column from a sim week on."""
    for f in ("org", "decisions", "hidden"):
        shutil.copytree(ROOT / f, tmp / f, dirs_exist_ok=True)
    shutil.copy(where.HERE.file, tmp)
    (tmp / "org/register.csv").unlink(missing_ok=True)   # these tests are about the time field, not about what is on the list
    p = tmp / where.FACTS
    lines = [x for x in p.read_text().splitlines() if not (x.startswith("log fields") and company.RUNNING in x)]
    if week == 1:
        lines = [x for x in lines if not x.startswith("log fields")]
    if week:
        lines.append(f"log fields,{COLUMNS}; {company.RUNNING},{week},test")
    p.write_text("\n".join(lines) + "\n")
    return company.load(tmp)


@cache
def sim(seed):
    return world.run(seed=seed, start=START, hours=HOURS, step_min=60, record_every=24)


def log(seed, co, cast=CAST):
    res = copy.copy(sim(seed))
    res.company = co
    return res, *worklog.build_log(res, cast, seed)


@pytest.fixture(scope="module")
def on(tmp_path_factory):
    return firm(tmp_path_factory.mktemp("on"), 1)


@pytest.fixture(scope="module")
def off(tmp_path_factory):
    return firm(tmp_path_factory.mktemp("off"))


def published(k):
    return reportspush.public_text("reports/kpi/x.md", "# KPIs\n\n" + kpi.table(k))


def plain(rows):
    return [{k: v for k, v in r.items() if k != company.RUNNING} for r in rows]


def test_1_and_2_only_the_new_field_changes(on, off):
    filled = 0
    for seed in range(1, 11):
        res, rows, sides = log(seed, on)
        res0, rows0, sides0 = log(seed, off)
        assert plain(rows) == plain(rows0) and sides == sides0
        assert not any(r[company.RUNNING] for r in rows0)
        assert not any(r[company.RUNNING] for r, s in zip(rows, sides) if s["kind"] != "corrective")
        filled += sum(bool(r[company.RUNNING]) for r in rows)
        text = published(kpi.compute(res0, rows0, sides0))
        assert f"| MTTR (hours) | {kpi.NO_MTTR} |" in text and "stops" not in text
    assert filled > 0


def test_3_no_truth_in_the_figure(on):
    res, rows, sides = log(2, on)
    k = kpi.compute(res, rows, sides, 0, 24 * 90)
    res2, rows2, sides2 = copy.deepcopy((res, rows, sides))
    for e in res2.truth:
        e["type"] = "winding"
        for f in ("onset_h", "repair_h", "dur_h"):
            e[f] = e[f] * 0.9 + 3 if e[f] is not None else None
    for r, s in zip(rows2, sides2):
        r["_onset_h"] = -1.0
        s.update(work_h=s["work_h"] * 0.9, onset_h=0.0, logged_h=0.0, invented=True, cause_true=None)
    k2 = kpi.compute(res2, rows2, sides2, 0, 24 * 90)
    assert k["stops_measured"] > 0 and published(k) == published(k2)
    assert k["mttr_truth_h"] != k2["mttr_truth_h"]


def test_4_people_make_it_wrong_and_careful_people_do_not(on):
    gaps, exact = [], 0
    for seed in range(1, 11):
        res, rows, sides = log(seed, on)
        k = kpi.compute(res, rows, sides)
        if k["mttr_log_h"] is not None:
            gaps.append(k["mttr_log_h"] - k["mttr_truth_h"])
        res, rows, sides = log(seed, on, PERFECT)
        true = {s["entry_id"]: res.truth[s["event_idx"]] for s in sides if s["kind"] == "corrective"}
        for r, alarm, back in kpi.match(rows, START, report.alarms(res))[0]:
            e = true[r["entry_id"]]
            if e["fail_h"] is not None:
                assert abs((back - alarm) - (e["repair_h"] - e["fail_h"])) <= 1 / 60 + 1e-6
                exact += 1
            else:
                assert alarm is None
    assert exact > 0 and statistics.mean(abs(g) for g in gaps) > 0.05


def entry(asset, written, back=None, fix="fixed"):
    at = lambda h: (START + timedelta(hours=h)).isoformat(timespec="minutes")
    return {"asset_id": asset, "fix": fix, "time": at(written), company.RUNNING: "" if back is None else at(back)}


def week(rows, alarms):
    return kpi.mttr(rows, START, 0.0, 168.0, alarms)


def test_5_bad_times_are_not_used():
    k = week([entry("P1", 20, 14), entry("P2", 30), entry("P3", 40, 5)], [("P1", 10.0), ("P2", 11.0), ("P3", 12.0)])
    assert k["mttr_log_h"] == pytest.approx(4) and k["stops_measured"] == 1
    assert k["stops_written"] == 2 and k["stops_waiting"] == 1 and k["never_stopped"] == 1


def test_6_the_right_alarm():
    two = week([entry("P1", 60, 50), entry("P1", 21, 20)], [("P1", 10.0), ("P1", 45.0)])   # two stops on one pump
    assert two["mttr_log_h"] == pytest.approx((10 + 5) / 2) and two["stops_measured"] == 2
    pumps = week([entry("P1", 21, 20), entry("P2", 22, 21)], [("P1", 10.0), ("P2", 10.5)])
    assert pumps["mttr_log_h"] == pytest.approx((10 + 10.5) / 2)
    later = week([entry("P1", 20), entry("P1", 90, 80)], [("P1", 10.0)])   # the empty one uses up the alarm
    assert later["mttr_log_h"] is None and later["never_stopped"] == 1 and later["stops_written"] == 1
    wrong = week([entry("P2", 21, 20)], [("P1", 10.0)])
    assert wrong["stops_measured"] == 0 and wrong["stops_waiting"] == 1 and wrong["never_stopped"] == 1
    quiet = week([entry("P1", 12, fix="PM done"), entry("P1", 13, fix="nothing found"), entry("P1", 21, 20)], [("P1", 10.0)])
    assert quiet["mttr_log_h"] == pytest.approx(10) and quiet["never_stopped"] == 0


def test_7_old_entries_stay_old(tmp_path):
    co, seen = firm(tmp_path, 9), 0
    for seed in range(1, 11):
        res, rows, sides = log(seed, co, PERFECT)
        assert not any(r[company.RUNNING] for r, s in zip(rows, sides) if s["logged_h"] < 8 * 168)
        assert all(r[company.RUNNING] for r, s in zip(rows, sides) if s["logged_h"] >= 8 * 168 and s["kind"] == "corrective")
        assert "mttr_log_h" not in kpi.compute(res, rows, sides, 7 * 168.0, 8 * 168.0)
        assert "mttr_log_h" in kpi.compute(res, rows, sides, 8 * 168.0, 9 * 168.0)
    slow = {k: {**v, "log_quality": 1.0, "log_delay": 1.0} for k, v in CAST.items()}   # careful, but they write days later
    for seed in range(1, 11):
        res, rows, _ = log(seed, co, slow)
        seen += sum(a is not None and a < 8 * 168 and back is not None for _, a, back in kpi.match(rows, START, report.alarms(res))[0])
    assert seen > 0   # stopped before the column came, written about after


def test_8_never_per_person(on, off, tmp_path):
    texts = []
    for n, co in enumerate((on, off)):
        res, rows, sides = log(3, co)
        text = "".join(report.write_weekly(res, rows, sides, w, tmp_path / str(n), ROOT)[0].read_text() for w in range(12))
        text += "".join(Path(grapevine.write_week(res, sides, CAST, w, 3, tmp_path / f"g{n}")[0]).read_text() for w in range(12))
        texts.append(text)
        table = kpi.table(kpi.compute(res, rows, sides))
        assert not any(p in table for p in co.crew)
    assert texts[0] == texts[1]


def test_9_no_stop_no_number(on):
    res = world.run(seed=1, start=START, hours=24 * 7, step_min=60, record_every=24, faults=False, co=on)
    rows, sides = worklog.build_log(res, CAST, 1)
    text = published(kpi.compute(res, rows, sides))
    assert "| MTTR (hours) | no stop measured |" in text and "0 of 0 written about, 0 without an entry yet" in text


def test_10_the_page_follows(on, tmp_path):
    rep, repo = make(tmp_path)
    folder = rep / "reports/kpi"
    for f in folder.glob("*.md"):
        f.unlink()
    card = lambda: (dashboard.build(rep, repo, tmp_path / "s"), (tmp_path / "s/index.html").read_text())[1].split(">MTTR</p>")[1].split('<div class="card">')[0]
    base = kpi.compute(*log(2, on))
    write = lambda w, **k: (folder / f"2027-W{w:02d}.md").write_text(published({**base, **k}))
    write(1, mttr_log_h=None, stops_measured=0, stops_written=0, stops_waiting=1)
    assert "no stop measured yet" in card() and "one time field" not in card()
    write(2, mttr_log_h=12.5, stops_measured=1, stops_written=2, stops_waiting=0)
    write(3, mttr_log_h=None, stops_measured=0, stops_written=0, stops_waiting=0)
    assert "12.5" in card() and "week 2, stops measured: 1 of 2 written about" in card() and "one time field" not in card()


def test_11_a_finished_week_refuses_the_column(tmp_path):
    before = firm(tmp_path / "a").table()
    assert company.rewrites(before, firm(tmp_path / "b", 6).table(), 6)
    assert not company.rewrites(before, firm(tmp_path / "c", 7).table(), 6)


def test_what_people_write():
    rng = random.Random(1)
    many = [worklog.running_again(100.02, 130.0, q, rng) for q in (0.3,) for _ in range(4000)]
    told = [x for x in many if x is not None]
    assert 0.24 < 1 - len(told) / len(many) < 0.32 and max(told) <= 130.0
    assert all(worklog.running_again(100.02, 130.0, 1.0, rng) == pytest.approx(100.02, abs=0.01) for _ in range(50))
