"""The company's own asset register (decisions/company-register-acceptance.md). Test numbers follow that list. All entries are invented."""
import ast
import random
import json
import re
import shutil
from functools import cache
from pathlib import Path

import pytest

from wpc import assets, changes, company, copilot_local, dashboard, kpi, nightrun, oncall, plant, register, replay, report, walkdown, world, worklog

from .test_company import bare, firm
from .test_dashboard import make

ROOT = Path(__file__).resolve().parent.parent
CAST = worklog.load_cast()
WHY = "decisions/2026-12-21-walkdown.md"
PUMP, PEER = "WC1-PL-HL-HLP01", {f"WC1-PL-HL-HLP{i:02d}" for i in (2, 3, 4)}
DOSING = "WC1-PL-L1-DOS01"
EVERY = changes.Changes({n: 1 for n in changes.load().weeks if not n.startswith("water-")})


def line(asset, entry, week, **cells):
    return ",".join([asset, entry, *(str(cells.get(c, "")) for c in register.CELLS), str(week), cells.get("decision", WHY)])


def new(asset, week, parent="WC1-PL-HL", kind="flow meter", name="Invented thing", rotating="no", **cells):
    return line(asset, "add", week, parent_id=parent, asset_type=kind, name=name, rotating=rotating, **cells)


def write(root, *lines):
    (root / register.FILE).write_text("\n".join([",".join(register.HEADER), *lines]) + "\n")
    return root


def co_with(tmp, *lines, name="c"):
    return company.load(write(firm(tmp / name), *lines))


def h(week):
    """The first hour of a sim week."""
    return 168.0 * (week - 1)


def life(co, seed=3, weeks=12):
    oc = oncall.OnCall(seed, dated=EVERY, co=co)
    res = world.run(seed=seed, start=nightrun.START, hours=168 * weeks, step_min=60, record_every=24, cast=CAST, dated=EVERY, co=co, repair_delay=oc)
    return res, oc, *worklog.build_log(res, CAST, seed)


@cache
def plain():
    return life(bare())


def test_1_without_entries_it_is_the_starting_list(tmp_path):
    start = {r["asset_id"]: r for r in assets.build()}
    none = firm(tmp_path / "none")
    (none / register.FILE).unlink(missing_ok=True)
    for co in (company.load(none), co_with(tmp_path)):
        assert co.register(0) == co.register(h(40)) == start and list(co.register(0)) == list(start)
        assert not [k for k in co.table() if k.startswith("register")]


def test_2_entries_from_their_week(tmp_path):
    co = co_with(tmp_path, line("WC1-PL-EL", "add", 3, parent_id="WC1-PL", asset_type="unit", name="Electrical room"),
                 new("WC1-PL-EL-GEN01", 3, "WC1-PL-EL", "backup generator", rotating="yes"), new("WC1-PL-CW-X01", 5),
                 line(PUMP, "change", 4, criticality="C"), new("WC1-PL-HL-HLP09", 4, kind="high-lift pump", name="High-lift pump 9", rotating="yes"),
                 line("WC1-NW-BS1-BP03", "remove", 6), line(PUMP, "change", 7, criticality="none", name="The old one"))
    has = lambda w: set(co.register(h(w)))
    start = {r["asset_id"] for r in assets.build()}
    assert has(1) == has(2) == start and has(3) - start == {"WC1-PL-EL", "WC1-PL-EL-GEN01"}
    assert has(4) - has(3) == {"WC1-PL-HL-HLP09"} and has(5) - has(4) == {"WC1-PL-CW-X01"} and has(5) - has(6) == {"WC1-NW-BS1-BP03"}
    assert [co.register(h(w))[PUMP]["criticality"] for w in (3, 4, 6, 7)] == ["B", "C", "C", ""]
    now, before = co.register(h(7))[PUMP], co.register(0)[PUMP]
    assert now == {**before, "criticality": "", "name": "The old one"}
    gen = co.register(h(3))["WC1-PL-EL-GEN01"]
    assert (gen["area"], gen["unit"], gen["level"], gen["criticality"]) == ("plant", "electrical room", "asset", "")
    never = {r["asset_id"] for r in plant.true_plant()} - has(9)
    assert len(never) > 50   # what nobody has added stays off
    assert {r["asset_id"]: r for r in assets.build()}[PUMP] == before   # the plant's own list is not touched


def off(tmp):
    return co_with(tmp, line(PUMP, "remove", 1), line(DOSING, "change", 1, criticality="C"), name="off")


def same_truth(a, b):
    keep = lambda r: [{k: v for k, v in e.items() if k != "job"} for e in r.truth]
    return keep(a) == keep(b) and all((v == b.arrays()[k]).all() for k, v in a.arrays().items())


def test_3_faults_do_not_care(tmp_path):
    kinds = picked = 0
    for seed in range(12):
        # the engineers' answers are held still: what they decide may follow the register, what breaks may not
        runs = []
        for co in (bare(), co_with(tmp_path, line(PUMP, "remove", 1), name=f"s{seed}")):
            res = world.run(seed=seed, start=nightrun.START, hours=168 * 16, step_min=60, record_every=24, cast=CAST, dated=EVERY, co=co)
            runs.append((res, *worklog.build_log(res, CAST, seed)))
        (a, rows0, sides0), (b, rows, sides) = runs
        assert same_truth(a, b) and len(rows) == len(rows0)
        for r, s, r0, s0 in zip(rows, sides, rows0, sides0):
            assert s["asset_id"] == s0["asset_id"] and s == s0
            if s["asset_id"] != PUMP:
                assert r == r0
                continue
            picked += 1
            assert r["asset_id"] in PEER   # wrong, and nothing says so
            assert {k: v for k, v in r.items() if k not in ("asset_id", "symptom")} == {k: v for k, v in r0.items() if k not in ("asset_id", "symptom")}
            assert "pump 1" not in r["symptom"]
            kinds += r["symptom"].endswith("on high-lift pump")
        k, k0 = kpi.compute(b, rows, sides), kpi.compute(a, rows0, sides0)
        wrong = [s for s in sides if s["asset_id"] == PUMP and s["kind"] == "corrective"]
        assert kpi.check_inputs(b, rows, sides) == [] and len(kpi.check_inputs(a, rows, sides)) == len(wrong)   # wrong for a reason, or just wrong
        for x in ("mtbf_h", "mttr_truth_h", "mtbf_asset_h", "cost_truth", "failures", "trips", "assets"):
            assert k[x] == k0[x], x
    assert picked > 5 and kinds
    print("entries for the pump that is not listed", picked, "in the writer's own words", kinds)


def test_3_every_entry_names_something_listed_when_written(tmp_path):
    co = co_with(tmp_path, line(PUMP, "remove", 5), line("WC1-PL-L1-BWP01", "remove", 3), new(PUMP, 9, kind="high-lift pump", name="High-lift pump 1", rotating="yes"))
    res, _, rows, sides = life(co)
    assert all(r["asset_id"] in co.register(s["logged_h"]) for r, s in zip(rows, sides))
    assert [r for r, s in zip(rows, sides) if s["asset_id"] != r["asset_id"]]


def test_3_the_nearest_thing():
    rows = assets.build()
    listed, m, rng = {r["asset_id"]: r for r in rows}, plant.load().things[DOSING], random.Random(1)
    pick = lambda keep: {register.nearest(m, {i: r for i, r in listed.items() if keep(r)}, rng) for _ in range(60)}
    assert pick(lambda r: r["asset_id"] != DOSING) == {"WC1-PL-L1-DOS02", "WC1-PL-L1-DOS03"}
    assert pick(lambda r: "L1-DOS" not in r["asset_id"]) == {"WC1-PL-L1-BWP01", "WC1-PL-L1-BLW01"}
    assert pick(lambda r: "-L1" not in r["asset_id"]) == {f"WC1-PL-L2-DOS0{i}" for i in (1, 2, 3)}
    assert pick(lambda r: r["asset_type"] in ("telemetry unit", "unit")) == {f"WC1-NW-BS{s}-RTU01" for s in range(1, 8)}
    assert pick(lambda r: r["level"] != "asset") == {""}


def test_4_on_call_follows_the_class_given(tmp_path):
    co = co_with(tmp_path, line(DOSING, "change", 4, criticality="C"), line("WC1-PL-L1-DOS02", "remove", 4), line(DOSING, "change", 6, criticality="A"),
                 line("WC1-PL-L1-DOS03", "change", 4, criticality="none"), line(PUMP, "remove", 4))
    oc = oncall.OnCall(1, co=co, dated=changes.Changes({"oncall-safety": 1}))
    for asset, weeks in ((DOSING, (3, 6)), ("WC1-PL-L1-DOS02", (3,)), ("WC1-PL-L1-DOS03", (3,))):
        for w in range(3, 8):
            oc(asset, "seal", h(w) + 10, 20.0)
            assert ("water safety" in oc.decisions[-1]["reason"]) == (w in weeks or (asset == DOSING and w > 6)), (asset, w)
    assert oncall.check_decisions(oc.decisions, changes.Changes({"oncall-safety": 1}), co) == []
    # no known standby for what is not listed, and only for that
    assert oncall.has_standby(PUMP, h(3), co) and not oncall.has_standby(PUMP, h(4), co) and oncall.has_standby("WC1-PL-HL-HLP02", h(4), co)


def test_5_kpis_count_the_register_of_that_week(tmp_path):
    co = co_with(tmp_path, new("WC1-PL-HL-HLP09", 3, kind="high-lift pump", rotating="yes"), new("WC1-PL-HL-FLM09", 3), line(PUMP, "remove", 5), line(DOSING, "remove", 5))
    n = sum(r["rotating"] == "yes" for r in assets.build())
    assert [kpi.asset_hours(co, h(w), 168.0) for w in (2, 3, 5)] == [n * 168.0, (n + 1) * 168.0, (n - 1) * 168.0]
    assert kpi.asset_hours(co, h(2), 168.0 * 4) == 168.0 * (n + 2 * (n + 1) + n - 1)
    assert kpi.asset_hours(bare(), 10.0, 1000.0) == n * 1000.0
    res, _, rows, sides = life(co)
    k = kpi.compute(res, rows, sides, h(6), h(7))
    assert k["failures_log"] and k["mtbf_log_h"] == pytest.approx((n - 1) * 168 / k["failures_log"]) and k["assets"] == n


def test_6_old_entries_stay_readable(tmp_path):
    _, _, rows0, sides0 = plain()
    _, _, rows, sides = life(co_with(tmp_path, line(PUMP, "remove", 9)))
    old = [(r, r0) for r, s, r0 in zip(rows, sides, rows0) if s["logged_h"] < h(9)]
    assert all(r == r0 for r, r0 in old) and any(r["asset_id"] == PUMP for r, _ in old)
    assert not any(r["asset_id"] == PUMP for r, s in zip(rows, sides) if s["logged_h"] >= h(9))


def go(root, out, n, **kw):
    return nightrun.run_night(root, out, f"n{n}", free=lambda: 0.9, cast=CAST, **kw)


def kept(out):
    return {str(p.relative_to(out)): p.read_bytes() for p in sorted(out.rglob("*")) if p.is_file()}


SCRAP, METER = line(PUMP, "remove", 2), new("WC1-PL-HL-FLM09", 3)


@pytest.mark.parametrize("lines,why", [
    ([SCRAP, METER, line(DOSING, "change", 1, criticality="B")], f"register {DOSING} would change in week 1"),
    ([METER], f"register {PUMP} would change in week 2"),
    ([line(PUMP, "remove", 3), METER], f"register {PUMP} would change in week 2"),
    ([line(PUMP, "change", 2, criticality="A"), METER], f"register {PUMP} would change in week 2")])
def test_7_finished_weeks_stay(tmp_path, lines, why):
    root, out = write(firm(tmp_path / "r"), SCRAP, METER), tmp_path / "out"
    assert go(root, out, 1)["ran"] and go(root, out, 2)["ran"]
    before = kept(out)
    write(root, *lines)
    with pytest.raises(company.CompanyError, match=re.escape(why)):
        go(root, out, 3)
    assert kept(out) == before
    write(root, SCRAP, METER.replace("Invented thing", "Another name"), line(DOSING, "change", 3, criticality="B"))   # what has not run may still change
    assert go(root, out, 3)["ran"]


def test_7_a_night_that_resumes_gives_the_same(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    early, late = firm(tmp_path / "early"), write(firm(tmp_path / "late"), SCRAP, METER)
    assert go(early, a, 1)["ran"]      # the entry was decided after week 1 had run
    write(early, SCRAP, METER)
    for n in (2, 3):
        assert go(early, a, n)["ran"]
    for n in (1, 2, 3):
        assert go(late, b, n)["ran"]
    drop = lambda d: {k: v for k, v in d.items() if k not in ("lock", "state.json")}
    assert drop(kept(a)) == drop(kept(b)) and len(kept(a)) > 10
    sa, sb = (json.loads((x / "state.json").read_text()) for x in (a, b))
    # what each week was made of may differ (week 1 ran before the entry was written); what came out of it may not
    came = lambda st: [(w["events"], w["sums"]) for w in st.pop("past")["weeks"]]
    assert came(sa) == came(sb) and sa == sb


def test_8_new_assets_are_only_names(tmp_path):
    ghosts = {"WC1-PL-HL-HLP09", "WC1-PL-HL-FLM09"}
    co = co_with(tmp_path, new("WC1-PL-HL-HLP09", 1, kind="high-lift pump", rotating="yes"), new("WC1-PL-HL-FLM09", 1))
    res, oc, rows, sides = life(co)
    assert same_truth(res, plain()[0])
    runs = {a for a, _ in res.series}
    assert {i for i, r in co.register(0).items() if r["level"] == "asset" and i not in runs and i not in plant.load().things} == ghosts
    assert not ghosts & ({e["asset_id"] for e in res.truth} | {p["asset_id"] for p in res.pms} | {d["asset_id"] for d in oc.decisions} | {s["asset_id"] for s in sides})


def test_9_nobody_is_told(tmp_path):
    texts = {}
    for name, co in (("right", bare()), ("wrong", off(tmp_path))):
        res, oc, rows, sides = life(co)
        out = []
        for w in range(12):
            path, _ = report.write_weekly(res, rows, sides, w, tmp_path / name, ROOT, decisions=oc.decisions)
            out.append(path.read_text() + "# KPIs\n" + kpi.table(kpi.compute(res, rows, sides, h(w + 1), h(w + 2))))
        texts[name] = "\n".join(out)
    shape = lambda t: [l.split("|")[1] if l.startswith("|") else l for l in t.splitlines() if l.startswith(("#", ">", "|")) and "entries written" not in l]
    assert shape(texts["wrong"]) == shape(texts["right"])   # the same headings, reminders and rows
    for word in ("register", "not listed", "not on the list", "unknown asset", "missing from"):
        assert word not in texts["wrong"].lower()
    assert walkdown.report() == walkdown.report(walkdown.compare(assets.build(), plant.true_plant()))
    assert not re.search(r"register\.|\.register", (ROOT / "src/wpc/walkdown.py").read_text())


def site(tmp, week, *lines):
    rep, repo = make(tmp, weeks=(week,))
    shutil.copy(ROOT / WHY, repo / WHY)
    if lines:
        write(repo, *lines)
    return dashboard.build_model(rep, repo)


def test_9_the_page_shows_the_register_of_its_week(tmp_path):
    lines = [new("WC1-PL-HL-FLM09", 3, criticality="B"), line(PUMP, "remove", 4)]
    n = sum(r["level"] == "asset" for r in assets.build())
    shown = {w: sum(r["level"] == "asset" for r in site(tmp_path / str(w), w, *lines)["assets"]) for w in (2, 3, 4)}
    assert shown == {2: n, 3: n + 1, 4: n}
    m = site(tmp_path / "p", 4, *lines)
    assert site(tmp_path / "q", 4)["assets"] == m["assets_start"]
    page = dashboard.render(m)
    b = sum(r["criticality"] == "B" for r in assets.build() if r["level"] == "asset")
    assert f"{b} in B" in page   # one came, one went
    line_ = dashboard.walkdown_line(m["assets"], 4, True, m["assets_start"])
    assert line_.startswith(f"{n} assets in the register before the walkdown") and line_.endswith(f"The register has {n} assets now.")
    with pytest.raises(ValueError, match="cannot be removed"):
        site(tmp_path / "bad", 4, line("WC1-PL-HL-HLP77", "remove", 2))


@pytest.mark.parametrize("bad,why", [
    (line(PUMP, "scrap", 3), "entry must be add, change or remove"), (line(PUMP, "remove", 3, criticality="A"), "a remove has no other cells"),
    (line(PUMP, "change", 3), "a change that changes nothing"), (line(PUMP, "change", 3, criticality="D"), "criticality must be A, B or C"),
    (line(PUMP, "change", 3, installed="old"), "installed must be a year"), (line(PUMP, "remove", 0), "from_week '0' is not a whole number"),
    (line(PUMP, "remove", 3, decision="decisions/nothing.md"), "no decision file"), (line("WC1-PL-HL-HLP77", "remove", 3), "cannot be removed"),
    (line("WC1-PL-HL-HLP77", "change", 3, criticality="A"), "cannot be changed"), (new(PUMP, 3), "listed already"),
    (new("WC1-PL-XX-A01", 3, "WC1-PL-XX"), "its parent 'WC1-PL-XX' is not a listed unit"), (line("WC1-PL-HL", "remove", 3), "its parent 'WC1-PL-HL' is not a listed unit"),
    (new("WC1-PL-HL-FLM09", 3, rotating=""), "an add needs rotating"), (new("flow meter 9", 3), "capital letters"),
    (line("WC1-PL-HL", "change", 3, criticality="A"), "a unit has only a parent and a name"), (line(PUMP, "change", 3, asset_type="unit"), "cannot become"),
    (line("WC1", "remove", 3), "not a listed asset or unit"), (PUMP + ",remove,3", "columns, needs"),
    ("\n".join([line(PUMP, "remove", 3)] * 2), "is given twice")])
def test_10_broken_files_are_refused(tmp_path, bad, why):
    root = write(firm(tmp_path / "r"), *bad.split("\n"))
    with pytest.raises(company.CompanyError, match=re.escape(why)) as e:
        go(root, tmp_path / "out", 1)
    assert register.FILE in str(e.value)
    assert not [p for p in (tmp_path / "out").rglob("*") if p.is_file()]


def test_10_the_first_line_and_all_at_once(tmp_path):
    root = write(firm(tmp_path / "r"), line(PUMP, "scrap", 3), line(DOSING, "change", 3, criticality="D"))
    with pytest.raises(company.CompanyError, match="entry must be .*criticality must be"):
        company.load(root)
    (root / register.FILE).write_text("asset,week\n")
    with pytest.raises(company.CompanyError, match="the first line must be"):
        company.load(root)


def test_10_a_thing_can_come_back_and_come_with_its_place(tmp_path):
    co = co_with(tmp_path, new("WC1-PL-EL-A01", 2, "WC1-PL-EL"), line("WC1-PL-EL", "add", 2, parent_id="WC1-PL", asset_type="unit", name="Room"),
                 line(PUMP, "remove", 2), new(PUMP, 4, kind="high-lift pump", rotating="yes", name="Back again"))
    assert co.register(h(2))["WC1-PL-EL-A01"]["unit"] == "room" and PUMP not in co.register(h(3)) and co.register(h(4))[PUMP]["name"] == "Back again"


def test_the_copilot_is_told_what_the_list_says(tmp_path):
    entry = dict(asset_id=PUMP, symptom="", cause="", fix="fixed", spares="")
    assert copilot_local.build_prompt(entry) == copilot_local.build_prompt(entry, bare().register(0))
    co = co_with(tmp_path, line(PUMP, "change", 1, asset_type="blower"))
    assert "(blower)" in copilot_local.build_prompt(entry, co.register(0))


READS_THE_REGISTER = {"company.py", "oncall.py", "kpi.py", "worklog.py", "copilot_local.py", "dashboard.py", "register.py"}


def test_11_only_the_company_side_reads_it():
    """The plant, the core, the instruments, the studies and the walkdown do not."""
    hits = set()
    for p in (ROOT / "src/wpc").glob("*.py"):
        for node in ast.walk(ast.parse(p.read_text())):
            if isinstance(node, ast.Attribute) and node.attr == "register" or isinstance(node, ast.alias) and node.name == "register":
                hits.add(p.name)
    assert hits <= READS_THE_REGISTER and {"oncall.py", "kpi.py", "worklog.py", "dashboard.py"} <= hits
