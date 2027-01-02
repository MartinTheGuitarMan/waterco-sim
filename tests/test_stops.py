"""A pump can stop for more reasons (decisions/more-reasons-to-stop-acceptance.md). Test numbers follow that list."""
import copy
import math
from collections import Counter

import pytest

from wpc import changes, company, core, kpi, luck, nightrun, oncall, ontology, past, report, stops, water, world, worklog

from . import where
from .test_elsewhere import kalla

CO = company.load()
ONTO = ontology.load()
FEEDS = stops.load(CO.package.plant)
MODES = ("bearing", "seal", "winding", "blockage")
NEVER = 1000
CAST = worklog.load_cast(CO.side.path("who they are"))


def dated(week=1):
    """Every rule from week 1, the new one from `week`."""
    return changes.Changes(dict.fromkeys(changes.RULES, 1) | {"core-7-stops": week})


def quiet():
    o = copy.deepcopy(ONTO)
    o["stops"]["dip_stops_a_pump"] = o["stops"]["drive_per_running_year"] = 0.0
    for d in o["stops"]["protection"].values():
        d["per_day_full"] = 0.0
    return o


def life(weeks, week=1, power=None, seed=11):
    d = dated(week)
    oc = oncall.OnCall(seed, dated=d, co=CO)
    res = world.run(seed=seed, hours=168 * weeks, repair_delay=oc, dated=d, co=CO, power=power)
    rows, sides = worklog.build_log(res, CAST, seed)
    return res, rows, sides, oc


def every_stop(res):
    """(asset, hour) of every stop that is not a standby refusing."""
    return [(s["asset_id"], s["hour"]) for s in res.stops] + [(e["asset_id"], e["fail_h"]) for e in res.truth if e["fail_h"] is not None and not e.get("refused")]


@pytest.fixture(scope="module")
def busy():
    """Twelve weeks with a dip a day everywhere, so that there are many stops of every kind."""
    return life(12, power=dict.fromkeys(FEEDS, 365.0))


def lab(seed, on, days=3 * 365, step_h=6.0):
    """The pumps alone, each with its standbys covering for a duty pump that is held. Returns the core."""
    rows = CO.plant.rotating
    pumps, truth = [core._Pump(r["asset_id"], r["asset_type"], r["duty"]) for r in rows], []
    unit = {p.asset_id: CO.plant.unit(p.asset_id) for p in pumps}
    c = core.Core(pumps, seed, truth, co=CO, onto=ONTO if on else quiet(), installed={r["asset_id"]: int(r["installed"]) for r in rows},
                  starts={"stops": 0.0, "starts": 0.0}, power=FEEDS if on else {}, stop_list=[])
    c.gone = {}
    for k in range(int(days * 24 / step_h)):
        short = Counter((unit[p.asset_id], p.kind) for p in pumps if p.duty == "duty" and p.held)
        for p in pumps:
            if p.duty == "duty":
                run = not p.held
            else:
                key = unit[p.asset_id], p.kind
                run = not p.held and short[key] > 0
                short[key] -= run
            p.starts += run and not p.running
            p.running = run
        c.step(k * step_h, step_h)
    return c


@pytest.fixture(scope="module")
def labs():
    return {on: [lab(seed, on) for seed in range(40)] for on in (True, False)}


def test_01_same_history_before_the_start_week():
    a, b = life(3, week=3), life(3, week=NEVER)
    assert past.look(a[0], a[1], a[2], 2, a[3].decisions) == past.look(b[0], b[1], b[2], 2, b[3].decisions)
    assert not [h for _, h in every_stop(a[0]) if h < 336 and (_, h) not in every_stop(b[0])]


def test_02_wear_is_untouched(labs):
    count = {on: Counter(r["type"] for c in cs for r in c.truth if r["type"] in MODES) for on, cs in labs.items()}
    assert sum(len(c.stops.list) for c in labs[True]) > 1000
    for m in MODES:
        assert abs(count[True][m] / count[False][m] - 1) < 0.05, (m, count[True][m], count[False][m])


def test_03_dips_per_feed_and_year_in_the_published_range(labs):
    working = {labs[True][0].stops.feed[i] for i, p in enumerate(labs[True][0].pumps) if p.duty == "duty" and p.kind not in ("backwash pump", "blower")}
    assert len(working) > 1
    dips = {f: 0 for f in working}
    for c in labs[True]:
        where = {p.asset_id: c.stops.feed.get(i) for i, p in enumerate(c.pumps)}
        hit = {(where[s["asset_id"]], s["hour"]) for s in c.stops.list if s["cause"] == stops.DIP}
        for f, _ in hit:
            if f in dips:
                dips[f] += 1
    for f, n in dips.items():
        assert 2 <= n / (40 * 3) <= 9, (f, n / 120)


def test_04_a_dip_stops_running_pumps_of_one_place_only():
    c = lab(3, True, days=0)
    feed = c.stops.feed
    place = Counter(feed.values()).most_common(1)[0][0]
    mine = [i for i in feed if feed[i] == place]
    for i, p in enumerate(c.pumps):
        p.running = i != mine[0]
    c.o["stops"] = copy.deepcopy(c.stops.spec) | {"dip_stops_a_pump": 1.0, "drive_per_running_year": 0.0}
    c.stops.spec = c.o["stops"]
    c.stops.dips = {place: (1, 10.0)}
    c.now = 10.0
    c.stops.step(10.0, 1.0)
    held = {i for i, p in enumerate(c.pumps) if p.held}
    assert held == set(mine[1:]) and len(held) > 1
    assert len({s["hour"] for s in c.stops.list}) == 1 and len(c.stops.list) == len(held)


def test_05_worse_means_likelier():
    for spec in ONTO["stops"]["protection"].values():
        x = [stops.risk(spec, s / 100) for s in range(101)]
        assert x[0] == 0 and x[-1] > 0 and all(b >= a for a, b in zip(x, x[1:]))


def test_06_every_stop_ends(busy):
    res = busy[0]
    end = res.t[-1]
    assert {s["how"] for s in res.stops} == {stops.BY_ITSELF, stops.RESET}
    for s in res.stops:
        longest = ONTO["stops"]["wait_h"][s["how"]][1]
        assert (s["back_h"] is not None and s["back_h"] - s["hour"] <= longest + 0.1) or end - s["hour"] <= longest
    jobs = [e for e in res.truth if e["type"] == stops.KIND]
    assert jobs and any(e["repair_h"] is not None for e in jobs)
    for e in jobs:
        assert e["repair_h"] is not None or e["job"] in res.core.jobs
        assert e["repair_h"] is not None or next(p for p in res.core.pumps if p.asset_id == e["asset_id"]).held


def test_07_counted_once(busy):
    res, rows, sides, oc = busy
    all_ = every_stop(res)
    assert len(all_) == len(set(all_))
    for a in {a for a, _ in all_}:
        spans = sorted([(s["hour"], s["back_h"] or math.inf) for s in res.stops if s["asset_id"] == a]
                       + [(e["fail_h"], e["repair_h"] or math.inf) for e in res.truth if e["asset_id"] == a and e["type"] == stops.KIND])
        assert all(b[0] >= a_[1] - 0.01 for a_, b in zip(spans, spans[1:])), a
    for week in range(12):
        f = report.facts(res, rows, sides, week)
        listed = Counter((x["asset_id"], x["hour"]) for x in f["trips"])
        want = Counter(x for x in all_ if 168 * week <= x[1] < 168 * (week + 1))
        assert not want - listed and max(listed.values(), default=1) == 1


def test_07_the_report_says_how_it_came_back(busy):
    res, rows, sides, _ = busy
    text = "".join(report.render(report.facts(res, rows, sides, w), res.start, [], []) for w in range(12))
    assert "(started by itself)" in text and "(reset from the control room)" in text


def test_08_a_short_stop_is_not_waited_for(busy):
    res, rows, sides, oc = busy
    alarms = report.alarms(res)
    assert not {(s["asset_id"], s["hour"]) for s in res.stops} & set(alarms)
    jobs = [e for e in res.truth if e["type"] == stops.KIND and e["repair_h"] is not None]
    assert all((e["asset_id"], e["fail_h"]) in alarms for e in jobs)
    logged = [s for s in sides if s["true_cause"] == stops.KIND]
    assert len(logged) == len(jobs) and not any(s["invented"] or s["cause_filled"] for s in logged)
    assert kpi.check_inputs(res, rows, sides) == []
    kpi.table(kpi.compute(res, rows, sides))


def test_08_nobody_is_called_for_a_pump_that_came_back(busy):
    res, _, _, oc = busy
    asked = {(d["asset_id"], round(d["hour"], 2)) for d in oc.decisions}
    assert not asked & {(s["asset_id"], s["hour"]) for s in res.stops}


def test_09_the_water_notices():
    one = {"WC1-PL": 365.0}
    a, b = life(3, power=one)[0], life(3, power={})[0]
    hall = {p.asset_id for p in a.core.pumps if p.kind == "high-lift pump"}
    hit = [s["hour"] for s in a.stops if s["cause"] == stops.DIP and s["asset_id"] in hall]
    assert hit
    less = [h for h in hit for i in [min(range(len(a.t)), key=lambda i: abs(a.t[i] - h))]
            if a.series[a.site, "delivered_m3h"][i] < b.series[b.site, "delivered_m3h"][i] - 1]
    assert less
    a.zones.books.close()   # what goes in comes out, is stored or is lost


def test_10_every_rate_at_zero_is_no_rule(monkeypatch):
    b = life(3, week=NEVER)
    monkeypatch.setattr(ontology, "load", lambda *a, _o=quiet(): copy.deepcopy(_o))
    a = life(3, power={})
    assert not a[0].stops
    assert past.look(a[0], a[1], a[2], 3, a[3].decisions) == past.look(b[0], b[1], b[2], 3, b[3].decisions)


def test_10_no_two_events_share_a_draw(monkeypatch):
    monkeypatch.setattr(luck.Luck, "heard", [])
    life(4, power=dict.fromkeys(FEEDS, 365.0))
    mine = [n for n in luck.Luck.heard if any(f'"{k}' in n for k in ('dip"', 'dip trips"', 'trip limit"', 'stop"'))]
    assert mine and luck.clashes(mine) == []


def test_11_without_the_file_the_power_is_perfect(tmp_path):
    assert stops.load(tmp_path) == {}
    res = life(3, power={})[0]
    assert not [s for s in res.stops if s["cause"] == stops.DIP]
    (tmp_path / stops.FILE).write_text("place,dips_per_year,note\nX,-1,\nX,2,\n")
    with pytest.raises(water.NetworkError, match="from 0 up.*there twice.*no such place"):
        stops.load(tmp_path, places=set())


def test_11_and_12_the_other_waterworks_runs_without_models(tmp_path):
    """Kalla has every rule from week 1 and no power.csv; the night runs with no Copilot, so with no language model."""
    root = kalla(tmp_path / "k")
    assert not (root / where.PLANT / stops.FILE).exists()
    for n in range(4):
        assert nightrun.run_night(root, tmp_path / "o", f"n{n}", free=lambda: 0.9, cast=CAST)["ran"]
    res = world.run(seed=4, hours=168 * 12, co=company.load(root), dated=dated())
    assert res.stops and not [s for s in res.stops if s["cause"] == stops.DIP]
    assert world.check_run(res) == [] and res.zones.books.error() <= 1e-9
