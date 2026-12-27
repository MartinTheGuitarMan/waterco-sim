"""Approved jobs, from paper to use (decisions/approved-jobs-acceptance.md). Test numbers follow that list. All jobs are invented."""
import re
from datetime import timedelta
from pathlib import Path

import pytest

from wpc import approved, changes, company, nightrun, oncall, report, water, world, worklog

from .test_company import firm

ROOT = Path(__file__).resolve().parent.parent
CAST, WHY = worklog.load_cast(), "decisions/2026-12-21-walkdown.md"
EVERY = changes.Changes({n: 1 for n in changes.load().weeks})
DRY = changes.Changes({n: 1 for n in changes.load().weeks if not n.startswith("water-")})
ALARM, UNIT = "low-pressure alarm", "telemetry unit"
STATIONS = [f"WC1-NW-BS{i}" for i in range(1, 8)]
FAST = {ALARM: dict(promised_days=2.0, lead_from_days=1.0, lead_to_days=3.0, install_hours=4.0, test_hours=1.0, first_test_fails=0.0, measures=approved.LOW)}


def line(job, step, kind, goods="", places="", who="", trade="", hours="", after="", limit="", every="", week=1, why=WHY):
    return ",".join(str(x) for x in (job, step, kind, goods, places, who, trade, hours, after, limit, every, week, why))


def alarms(places=STATIONS[0], goods=ALARM, limit="10", **kw):
    return [line("alarms", "buy", "order", goods, places, **kw), line("alarms", "put up", "install", goods, places, trade="electrical", after="buy", **kw),
            line("alarms", "try", "test", goods, places, trade="electrical", after="put up", limit=limit, **kw)]


PAPER = [line("wiring", "draw", "paper", who="Jocke", hours=6), line("wiring", "read", "check", who="Maria", hours=2, after="draw"),
         line("wiring", "buy", "order", UNIT, STATIONS[6], after="read"), line("wiring", "swap", "install", UNIT, STATIONS[6], who="Maria;Viktor", trade="electrical", after="buy"),
         line("wiring", "try", "test", UNIT, STATIONS[6], who="Maria", trade="electrical", after="swap")]


def order(tmp, *lines, busy=None):
    root = firm(tmp)
    for f in ("org/register.csv", "org/checks.csv"):
        (root / f).unlink(missing_ok=True)
    if busy is not None:
        f = root / company.FACTS_FILE
        f.write_text("\n".join([l for l in f.read_text().splitlines() if not l.startswith("tech time on other work")] + [f"tech time on other work (share),{busy},1,"]) + "\n")
    (root / approved.FILE).write_text("\n".join([",".join(approved.HEADER), *lines]) + "\n")
    return root


def life(co, seed=3, weeks=30, step=60, dated=DRY, hours=None, **kw):
    oc = oncall.OnCall(seed, dated=dated, co=co)
    res = world.run(seed=seed, start=nightrun.START, hours=hours or 168 * weeks, step_min=step, record_every=24, cast=CAST, dated=dated, co=co, repair_delay=oc, **kw)
    res.oncall = oc
    return res


def iso(h):
    return (nightrun.START + timedelta(hours=h)).isoformat(timespec="minutes")


def when(res, step, what, place=None):
    return [t for t, j, s, p, w in res.core.approved.log if s == step and w == what and place in (None, p)]


def test_2_steps_in_order(tmp_path):
    co = company.load(order(tmp_path, *alarms(";".join(STATIONS[:3])), *PAPER))
    used = failed = 0
    for seed in range(20):
        res = life(co, seed)
        for p in STATIONS[:3]:
            seq = [when(res, "buy", "ordered", p), when(res, "buy", "delivered", p), when(res, "put up", "installed", p), when(res, "try", "tested, in use", p)]
            got = [s[0] for s in seq if s]
            assert got == sorted(got) and all(seq[i] or not seq[i + 1] for i in range(3))
            bad = when(res, "try", "test failed", p)
            assert all(b < seq[3][0] for b in bad if seq[3])
            used, failed = used + bool(seq[3]), failed + len(bad)
        paper = [t for s, w in (("draw", "written"), ("read", "checked"), ("buy", "ordered"), ("swap", "installed"), ("try", "tested, in use")) for t in when(res, s, w, STATIONS[6] if s in ("buy", "swap", "try") else "")]
        assert len(paper) >= 3 and paper == sorted(paper)
    print("in use", used, "failed tests", failed)
    assert used > 40 and failed > 0


@pytest.mark.parametrize("lines,why", [
    (alarms()[1:], "waits for buy"), ([alarms()[0], alarms()[1].replace(",buy,", ",,")], "no order of"), ([alarms()[0], alarms()[2].replace("put up", "buy")], "no install of"),
    ([alarms()[0], alarms(STATIONS[1])[1]], "no order of"), ([PAPER[0], PAPER[1].replace("Maria", "Jocke")], "cannot check their own paper"), ([PAPER[0], PAPER[1].replace("draw", "")], "right after the paper"),
    ([line("a", "x", "paper", who="Jocke", hours=1, after="y"), line("a", "y", "paper", who="Jocke", hours=1, after="x")], "waits for itself"),
    ([line("a", "x", "dance")], "kind must be one of"), ([line("a", "x", "paper", who="Jocke")], "needs who and hours"), ([line("a", "x", "paper", who="Nobody", hours=1)], "Nobody is not at work"),
    ([line("a", "x", "order", ALARM)], "needs goods and places"), ([line("a", "x", "order", ALARM, STATIONS[0], why="decisions/none.md")], "no decision file"),
    ([*alarms()[:2], alarms(limit="low")[2]], "metres of water"), ([*alarms()[:2], alarms(every="often")[2]], "every_days is"), ([alarms()[0], line("alarms", "more", "order", ALARM, STATIONS[0])], "ordered twice"),
    ([alarms()[0], alarms(week=3)[0].replace(",order,", ",test,")], "cannot change kind")])
def test_2_a_broken_file_is_refused(tmp_path, lines, why):
    with pytest.raises(company.CompanyError, match=re.escape(why)):
        company.load(order(tmp_path, *lines))


@pytest.mark.parametrize("lines,why", [(alarms(goods="magic wand"), "no goods 'magic wand'"), (alarms("WC1-NW-BS9"), "no place 'WC1-NW-BS9'"), (alarms("WC1-PL-HL"), "to measure at WC1-PL-HL"),
                                       (alarms(limit=""), "needs the low_limit_m"), (alarms(goods=UNIT), "has no low_limit_m")])
def test_2_what_the_sim_cannot_do_is_refused(tmp_path, lines, why):
    with pytest.raises(company.CompanyError, match=re.escape(why)):
        life(company.load(order(tmp_path, *lines)), weeks=1)


def test_3_it_costs_time(tmp_path):
    lines = alarms(";".join(STATIONS)) + PAPER
    calm, busy = (company.load(order(tmp_path / str(b), *lines, busy=b)) for b in (0.2, 0.85))
    end = lambda res: max(when(res, "try", "tested, in use"), default=1e9) if len([1 for t, j, s, p, w in res.core.approved.log if w == "tested, in use"]) == 8 else 1e9
    later = 0
    for seed in range(20):
        a, b = life(calm, seed, weeks=40), life(busy, seed, weeks=40)
        later += end(b) > end(a)
        for res in (a, b):
            for (j, s, p), st in res.core.approved.steps.items():
                assert all(h == pytest.approx(8.0 * 2 if s == "swap" else h) for _, who, h in st.get("by", []))
            spans = {}
            for x in (*res.core.finished, *res.core.jobs):
                for p, t0, t1, called in x["stints"]:
                    for q in {p, *x.get("sent", [])}:
                        spans.setdefault(q, []).append((t0, 1e9 if t1 is None else t1))
            assert all(b1 <= a2 + 1e-6 for s in map(sorted, spans.values()) for (_, b1), (a2, _) in zip(s, s[1:]))
    print("later when busy", later)
    assert later >= 18


def test_4_late_is_possible(tmp_path):
    g = approved.goods()[ALARM]
    c = type("C", (), dict(seed=0))
    lead = []
    for seed in range(400):
        c.seed = seed
        lead.append(approved.Approved(c, {}, {}).rng("delivery", "alarms", "buy", "x").uniform(g["lead_from_days"], g["lead_to_days"]))
    assert min(lead) >= 14 and max(lead) <= 70 and 40 < sum(d <= 28 for d in lead) < 360
    co = company.load(order(tmp_path, *alarms()))
    res = life(co)
    s = res.core.approved.steps["alarms", "buy", STATIONS[0]]
    (job, steps), = res.core.approved.rows(s["arrives"] - 1)
    assert steps == [("buy", "ordered", [STATIONS[0]], s["began"], s["promised"])] and s["promised"] == s["began"] + 28 * 24
    assert res.core.approved.rows(s["done"] + 0.1)[0][1][0][1] in ("delivered", "waits for people")


def dead(co, stations, hours=120, seed=3, until=99.0):
    """All pumps at these stations stop at hour 96."""
    net = water.load()
    pumps = {p for p in net.pumps if p.rsplit("-", 1)[0] in stations}
    return life(co, seed, hours=hours, step=15, dated=EVERY, forced={p: (96.0, until) for p in pumps}, goods=FAST, stood={})


def test_5_and_6_the_alarm_follows_the_pressure(tmp_path):
    three = [STATIONS[i] for i in (0, 3, 6)]
    res = dead(company.load(order(tmp_path / "a", *alarms(";".join(three)), busy=0)), STATIONS)
    assert len(when(res, "try", "tested, in use")) == 3
    got = {a["place"]: a for a in res.core.approved.alarms}
    assert set(got) == set(three) and len(res.core.approved.alarms) == 3
    for a in got.values():
        assert 96.0 <= a["start"] <= 96.25 and 99.0 <= a["end"] <= 99.25
    one = dead(company.load(order(tmp_path / "b", *alarms(";".join(three)), busy=0)), [STATIONS[3]])
    assert [a["place"] for a in one.core.approved.alarms] == [STATIONS[3]]
    untested = dead(company.load(order(tmp_path / "c", *alarms()[:2], busy=0)), STATIONS)
    assert when(untested, "put up", "installed") and untested.core.approved.alarms == []


def test_6_a_later_test_takes_time_and_passes(tmp_path):
    co = company.load(order(tmp_path, *alarms()[:2], alarms(every=30)[2]))
    res = life(co, goods=FAST)
    t = when(res, "try", "tested, in use")
    assert len(t) >= 5 and all(b - a >= 24 * 29 for a, b in zip(t, t[1:]))
    assert len(res.core.approved.steps["alarms", "try", STATIONS[0]]["by"]) == len(t)


def test_7_it_can_be_followed(tmp_path):
    co = company.load(order(tmp_path / "f", *alarms(";".join(STATIONS[:2])), *PAPER))
    res = life(co, weeks=16)
    rows, sides = worklog.build_log(res, CAST, 3)
    promised, secret = 0, set()
    for w in range(16):
        text = report.write_weekly(res, rows, sides, w, tmp_path / "o", ROOT, decisions=res.oncall.decisions)[0].read_text()
        part = text.split("## Approved jobs\n")[1].split("\n\n")[0]
        assert len(part.splitlines()) == 2 and "%" not in part and "not begun" not in part, part
        promised += "promised" in part
        for s in res.core.approved.steps.values():
            if s.get("arrives", 0) >= 168 * (w + 1):
                day = iso(s["arrives"])[:10]
                secret |= {day} if day in part and day != iso(s["promised"])[:10] else set()
    assert part.splitlines()[1].startswith("- wiring: try at WC1-NW-BS7: tested, in use since") and ";" not in part.splitlines()[1]   # what is behind it is gone
    assert promised and not secret


def test_8_finished_weeks_stay(tmp_path):
    root = order(tmp_path / "r")
    go = lambda n: nightrun.run_night(root, tmp_path / "o", n, free=lambda: 0.9, cast=CAST)
    files = lambda: {p: p.read_bytes() for p in (tmp_path / "o").rglob("*") if p.is_file()}
    assert go("n1")["ran"]
    f, before = root / approved.FILE, files()
    head = f.read_text()
    f.write_text(head + "\n".join(alarms()) + "\n")
    with pytest.raises(company.CompanyError):
        go("n2")
    assert before == files()
    f.write_text(head + "\n".join(alarms(week=2)) + "\n")
    assert go("n2")["ran"]
    g, before = root / water.FOLDER / approved.GOODS, files()
    g.write_text(g.read_text().replace(",28,", ",29,"))
    with pytest.raises(water.NetworkError, match="goods.csv changed"):
        go("n3")
    assert before == files()


def test_9_another_job_same_code(tmp_path):
    lines = [line("lamp", "think", "paper", who="Sara", hours=3), line("lamp", "buy one", "order", "big lamp", "WC1-PL-HL"), line("lamp", "hang", "install", "big lamp", "WC1-PL-HL", trade="mechanical", after="think;buy one"),
             line("lamp", "light", "test", "big lamp", "WC1-PL-HL", trade="mechanical", after="hang")]
    root = order(tmp_path, *lines)
    with open(root / water.FOLDER / approved.GOODS, "a") as f:
        f.write("big lamp,5,3,9,2,1,0,,\n")
    res = life(company.load(root), weeks=8, goods=approved.goods(root))
    assert [w for t, j, s, p, w in res.core.approved.log if s != "think"] == ["ordered", "delivered", "installed", "tested, in use"]
    assert when(res, "hang", "installed")[0] > when(res, "think", "written")[0]


@pytest.mark.parametrize("old,new,why", [(",28,", ",soon,", "promised_days cannot be"), (",14,", ",90,", "is after"), ("low pressure,", "beauty,", "cannot measure"), ("telemetry unit", ALARM, "a name of its own"), (",note\n", ",why\n", "first line")])
def test_a_broken_goods_file_is_refused(tmp_path, old, new, why):
    root = order(tmp_path)
    p = root / water.FOLDER / approved.GOODS
    p.write_text(p.read_text().replace(old, new, 1))
    with pytest.raises(water.NetworkError, match=why):
        approved.goods(root)
