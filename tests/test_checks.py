"""Checks the company orders (decisions/a-check-the-company-orders-acceptance.md). Test numbers follow that list. All orders are invented."""
import re
from pathlib import Path

import pytest

from wpc import changes, checks, company, core, kpi, nightrun, oncall, ontology, register, replay, report, standing, world, worklog

from . import where

from .test_company import firm

ROOT = Path(__file__).resolve().parent.parent
CAST, O = worklog.load_cast(), ontology.load()
WHY = "decisions/2026-12-21-walkdown.md"
DRY = changes.Changes({n: 1 for n in changes.load().weeks if not n.startswith("water-")})
SPARE, GEN, VALVE = "WC1-NW-BS2-BP02", "WC1-PL-EL-GEN01", "WC1-PL-L1-FVL01"
QUESTION = "which way it goes when it fails"
ELECS = {"Maria", "Viktor", "Pelle", "Linda"}


def line(check, kind="look", assets=SPARE, who="", trade="mechanical", every="", week=1, question="", why=WHY):
    if kind == "stop":
        assets = who = trade = every = question = ""
    return ",".join([check, kind, question, assets, who, trade, str(every), str(week), why])


def order(tmp, *lines, busy=None):
    """WaterCo with these orders and nothing else of its own on the list."""
    root = firm(tmp)
    if busy is not None:
        f = root / where.FACTS
        f.write_text("\n".join([l for l in f.read_text().splitlines() if not l.startswith("tech time on other work")] + [f"tech time on other work (share),{busy},1,"]) + "\n")
    (root / where.REGISTER).unlink(missing_ok=True)
    (root / where.CHECKS).write_text("\n".join([",".join(checks.HEADER), *lines]) + "\n")
    return root


def life(co, seed=3, weeks=8, step=60, **kw):
    oc = oncall.OnCall(seed, dated=DRY, co=co)
    res = world.run(seed=seed, hours=168 * weeks, step_min=step, record_every=24, cast=CAST, dated=DRY, co=co, repair_delay=oc, **kw)
    res.oncall = oc
    return res


def done(res, name):
    return [c for c in res.core.ordered if c["check"] == name]


def test_2_once_repeated_replaced_and_stopped(tmp_path):
    co = company.load(order(tmp_path, line("once", week=2), line("often", every=7), line("often", "start", every=14, week=5), line("ends", every=2), line("ends", "stop", week=3)))
    day = lambda n: [d for d in range(70) if any(x[0] == n for x in checks.due(co.ordered, d))]
    assert day("once") == [7] and day("often") == [0, 7, 14, 21, 28, 42, 56] and day("ends") == list(range(0, 14, 2))
    res = life(co)
    assert len(done(res, "once")) == 1 and done(res, "once")[0]["t"] >= 168
    assert {c["kind"] for c in done(res, "often") if c["due_h"] < 168 * 4} == {"look"} and {c["kind"] for c in done(res, "often") if c["due_h"] >= 168 * 4} == {"start"}
    assert done(res, "ends") and max(c["due_h"] for c in done(res, "ends")) < 168 * 2 and not any(w[0] == "ends" for w in res.core.waiting_checks())


def backlog(co, seed):
    """Mean number of other jobs that wait or are being done."""
    res = life(co, seed, weeks=26)
    end = 168.0 * 26
    others = [x for x in (*res.core.finished, *res.core.jobs) if "order" not in x]
    return sum((x["states"][-1][1] if x["states"][-1][0] == "closed" else end) - x["told"] for x in others) / end


def test_3_it_costs_time(tmp_path):
    pumps = [p.asset_id for p in world._pumps(0, company.load().plant.machines) if p.duty == "duty"][:10]
    none = company.load(order(tmp_path / "a", busy=0.85))
    ten = company.load(order(tmp_path / "b", line("rounds", assets=";".join(pumps), every=7), busy=0.85))
    got = [(backlog(none, s), backlog(ten, s)) for s in range(10)]
    print([(round(a, 2), round(b, 2)) for a, b in got])
    assert sum(b > a for a, b in got) >= 8


def test_3_what_is_not_done_waits_and_the_report_says_so(tmp_path):
    co = company.load(order(tmp_path, line("never", every=1, who="Pelle"), busy=0.99))
    res = life(co, weeks=2)
    assert not done(res, "never") and [w[:2] for w in res.core.waiting_checks()] == [("never", SPARE)]   # one, not fourteen
    rows, sides = worklog.build_log(res, CAST, 3)
    text = report.write_weekly(res, rows, sides, 1, tmp_path / "o", ROOT, decisions=res.oncall.decisions)[0].read_text()
    assert f"- never, {SPARE}: waiting since" in text


def test_4_the_right_people(tmp_path):
    co = company.load(order(tmp_path, line("two", who="Leif;Maria", every=3), line("one", who="Pelle", every=3, assets="WC1-PL-HL-HLP01"), line("any", trade="electrical", every=2, assets="WC1-NW-BS1-BP01")))
    seen = set()
    for seed in range(4):
        res = life(co, seed)
        assert done(res, "two") and all(c["who"] == ["Leif", "Maria"] and c["hours"] == pytest.approx(2.0) for c in done(res, "two"))
        assert all(c["who"] == ["Pelle"] and c["hours"] == pytest.approx(1.0) for c in done(res, "one"))
        assert all(len(c["who"]) == 1 and c["who"][0] in ELECS for c in done(res, "any"))
        seen |= {c["who"][0] for c in done(res, "any")}
        spans = {}
        for x in (*res.core.finished, *res.core.jobs):
            for p, a, b, called in x["stints"]:
                both = [p] + [q for q in checks.split(x["order"][1]["who"]) if q != p] if "order" in x else [p]
                for q in both:
                    spans.setdefault(q, []).append((a, b if b is not None else 1e9))
                    assert "order" not in x or not res.core.away(q, a) and res.core.on_shift(a)
        for q, s in spans.items():
            s.sort()
            assert all(b1 <= a2 + 1e-6 for (_, b1), (a2, _) in zip(s, s[1:])), q
    assert len(seen) > 1


def test_5_a_test_tells_the_truth():
    said = {}
    for stood in (0.0, 1e6):
        s = standing.load() | {SPARE: ("booster pump", stood, 0.0), GEN: ("backup generator", stood, 0.0)}
        co = company.load()
        co = company.Company(co.facts, co.crew, co.spares, co.paired, {}, {n: {1: dict(zip(checks.HEADER, line(n, k, a, trade=t).split(",")))} for n, k, a, t in (("p", "start", SPARE, "mechanical"), ("g", "load test", GEN, "mechanical"))})
        res = life(co, weeks=2, stood=s)
        said[stood] = [done(res, n)[0]["said"] for n in "pg"]
        assert any(e.get("refused") and e["asset_id"] == SPARE for e in res.truth) == (stood > 0)
    assert said == {0.0: ["it started", "it started and carried its load"], 1e6: ["it did not start"] * 2}


def look(observation, n=200):
    """How many of n machines with the same growing defect one person finds."""
    found = 0
    for seed in range(n):
        p = core._Pump("WC1-PL-HL-HLP01", "high-lift pump", "duty")
        co = company.load()
        co = company.Company(co.facts, co.crew, co.spares, co.paired, {}, {"l": {1: dict(zip(checks.HEADER, line("l", assets=p.asset_id, who="Leif").split(",")))}})
        c = core.Core([p], seed, [], co=co, starts={s: 1e9 if s == 4 else 0.0 for s in core.STEPS}, facts={}, cast=CAST, repair_delay=lambda *a: 24.0)
        c.people = {k: dict(v, observation=observation, reports=1.0) for k, v in c.people.items()}
        j = c.modes.index("bearing")
        c.plant(0, j, 0.0)
        c.sights.clear()
        x = c.open[0]
        x["onset"], x["dur"] = 0.0, 100.0
        c.now = 90.0
        c.visit("Leif", {0}, 90.0, {"mechanical"}, ("a try", len(c.sights)), hands_on=True)
        found += any(s["what"] == "reported" for s in c.sights)
        assert {s["asset_id"] for s in c.sights} <= {p.asset_id}
    return found


def test_5_a_look_can_be_wrong():
    good, poor = look(0.9), look(0.3)
    print("found", good, poor)
    assert 0 < poor < good < 200


def test_5_nobody_reports_from_where_they_were_not(tmp_path):
    co = company.load(order(tmp_path, line("l", every=1, who="Leif", assets="WC1-PL-HL-HLP01")))
    for seed in range(4):
        res = life(co, seed)
        for c in done(res, "l"):
            near = [s for s in res.core.sights if s["t"] == c["t"] and s["person"] == "Leif"]
            assert all(s["asset_id"].startswith("WC1-PL-HL-") for s in near)
            own = [s for s in near if s["what"] == "reported" and s["asset_id"] == c["asset_id"]]
            assert own or c["said"] == "nothing noticed"


def test_6_what_is_found_becomes_a_job(tmp_path):
    co = company.load(order(tmp_path, line("s", "start", every=30), line("l", every=2, assets="WC1-PL-HL-HLP01;WC1-PL-HL-HLP02")))
    refused = found = 0
    for seed in range(6):
        res = life(co, seed, weeks=26, stood=standing.load() | {SPARE: ("booster pump", 1e6, 0.0)})
        for e in res.truth:
            if e.get("refused") and e.get("found_by"):
                refused += 1
                assert e["job"]["kind"] == "stuck"
        for c in done(res, "l"):
            if c["said"] != "nothing noticed":
                found += 1
                assert any(s["t"] == c["t"] and s["asset_id"] == c["asset_id"] and s["what"] == "reported" and s["defect"].get("job", True) for s in res.core.sights)
    print("refused", refused, "found", found)
    assert refused and found


def test_7_the_company_sees_it(tmp_path):
    co = company.load(order(tmp_path, line("valves", "fact", ";".join(f"WC1-PL-L{a}-{t}{b:02d}" for a in (1, 2) for t in ("FVL", "FAC") for b in (1, 2)), question=QUESTION), line("spares", every=7)))
    res = life(co, weeks=4)
    rows, sides = worklog.build_log(res, CAST, 3)
    text = "\n".join(report.write_weekly(res, rows, sides, w, tmp_path / "o", ROOT, decisions=res.oncall.decisions)[0].read_text() for w in range(4))
    assert len(done(res, "valves")) == 8 and set(rows[0]) == set(worklog.build_log(life(company.load(order(tmp_path / "n"))), CAST, 3)[0][0])
    for (a, q), answer in ((k, v) for k, v in checks.facts().items() if k[1] == QUESTION):
        assert re.search(rf"- valves, {a}: .*: {q}: {answer}\n", text + "\n")
    mine = [r for r in rows if kpi.ordered(r)]
    assert len(mine) == len(res.core.ordered)
    assert not re.search(r"missed|kept quiet", text)
    assert kpi.check_inputs(res, rows, sides) == [] and worklog.validate_timing(sides) == []
    with_, without = kpi.compute(res, rows, sides), kpi.compute(res, [r for r in rows if not kpi.ordered(r)], [s for r, s in zip(rows, sides) if not kpi.ordered(r)])
    assert with_["failures"] == without["failures"]


def test_8_an_order_for_later_does_not_stop_a_shorter_run(tmp_path):
    """The generator is only in play from the start week of `core-6-standing`. A run that ends before it must take the order as it stands."""
    dated = changes.Changes({**DRY.weeks, core.STEPS["standing"]: 9})
    short = lambda co, weeks: world.run(seed=3, hours=168 * weeks, step_min=60, record_every=24, cast=CAST, dated=dated, co=co)
    ahead = company.load(order(tmp_path / "a", line("load", "load test", GEN, trade="electrical", week=10), line("monthly", "start", GEN, trade="electrical", every=28, week=14)))
    none = company.load(order(tmp_path / "b"))
    for weeks in (1, 5, 9):
        a, b = short(ahead, weeks), short(none, weeks)
        assert replay.fingerprint(a) == replay.fingerprint(b) and a.core.ordered == []
    assert [c["check"] for c in short(ahead, 11).core.ordered] == ["load"]
    assert core.alone(3, 30, co=ahead).ordered == []   # the page with the graphs runs the core this way
    with pytest.raises(company.CompanyError, match="cannot answer a load test for " + VALVE):
        short(company.load(order(tmp_path / "c", line("c", "load test", VALVE, week=10))), 5)


@pytest.mark.parametrize("bad,why", [
    (line("c", "start", VALVE), "cannot answer a start for " + VALVE), (line("c", "load test", SPARE), "cannot answer a load test for " + SPARE),
    (line("c", "look", "WC1-PL-CW-CWT01"), "cannot answer a look for"), (line("c", "fact", VALVE, question="its colour"), "the question 'its colour'")])
def test_8_what_the_sim_does_not_model_is_refused(tmp_path, bad, why):
    with pytest.raises(company.CompanyError, match=re.escape(why)):
        life(company.load(order(tmp_path, bad)), weeks=1)


@pytest.mark.parametrize("bad,why", [
    (line("c", "smell"), "kind must be one of"), (line("c", assets=""), "needs one or more assets"), (line("c", assets=f"{SPARE};{SPARE}"), "each once"),
    (line("c", who="Leif;Amir;Pelle"), "one or two names"), (line("c", who="Nobody"), "Nobody is not at work"), (line("c", who="Maria"), "nobody who goes has the mechanical trade"),
    (line("c", trade="magic"), "trade must be"), (line("c", every="often"), "every_days must be"), (line("c", question="why"), "a fact needs a question"),
    (line("c", "fact"), "a fact needs a question"), (line("c", "stop"), "nothing to stop"), (line("c", why="decisions/none.md"), "no decision file")])
def test_8_a_broken_line_is_refused(tmp_path, bad, why):
    with pytest.raises(company.CompanyError, match=re.escape(why)):
        company.load(order(tmp_path, bad))


def test_9_finished_weeks_stay(tmp_path):
    root = order(tmp_path / "r")
    go = lambda n: nightrun.run_night(root, tmp_path / "o", n, free=lambda: 0.9, cast=CAST)
    assert go("n1")["ran"]
    f = root / where.CHECKS
    f.write_text(f.read_text() + line("late", week=1) + "\n")
    before = {p: p.read_bytes() for p in (tmp_path / "o").rglob("*") if p.is_file()}
    with pytest.raises(company.CompanyError):
        go("n2")
    assert before == {p: p.read_bytes() for p in (tmp_path / "o").rglob("*") if p.is_file()}
    f.write_text(f.read_text().replace(f"mechanical,,1,{WHY}", f"mechanical,,2,{WHY}"))
    assert go("n2")["ran"]
