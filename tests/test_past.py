"""The past cannot change unnoticed (decisions/the-past-cannot-change-acceptance.md). Test numbers follow that list."""
import json
import random
import shutil
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from wpc import changes, nightrun, oncall, ontology, package, past, reportspush, water, world, worklog

from . import where
from .frozen import FROZEN, copy_package

ROOT = Path(__file__).resolve().parent.parent
WEEKS = 7   # the water is in the finished weeks from week 6


def night(root, out, n):
    return nightrun.run_night(root, out, f"n{n}", free=lambda: 0.9)


def files(out):
    return {p.relative_to(out).as_posix(): p.read_bytes() for p in sorted(Path(out).rglob("*")) if p.is_file()}


@pytest.fixture(scope="module")
def lived(tmp_path_factory):
    """An invented copy of the company that has lived some weeks, one night at a time."""
    base = tmp_path_factory.mktemp("life")
    copy_package(base / "root")
    shutil.copytree(ROOT / "ontology", base / "root" / "ontology")
    for n in range(WEEKS):
        assert night(base / "root", base / "out", n)["ran"]
    return base


@pytest.fixture
def life(lived, tmp_path, monkeypatch):
    shutil.copytree(lived, tmp_path / "life")
    root, out = tmp_path / "life" / "root", tmp_path / "life" / "out"
    load = ontology.load
    monkeypatch.setattr(ontology, "ROOT", root)
    monkeypatch.setattr(ontology, "load", lambda r=None: load(r or root))
    return root, out


def edit(path, old, new):
    text = path.read_text()
    assert old in text
    path.write_text(text.replace(old, new))


def refused(root, out):
    before = files(out)
    with pytest.raises(past.PastError) as e:
        night(root, out, "next")
    assert files(out) == before
    said = str(e.value)
    assert said.startswith("sim week ") and "Changed since: " in said
    assert "WC1-" not in said and not any(name in said for name in worklog.load_cast())   # 7: no asset, no person
    return said


# 3
def test_a_number_in_the_ontology(life):
    root, out = life
    p = root / ontology.FILE
    o = json.loads(p.read_text())
    for mode in o["modes"].values():
        mode["life_days"] *= 0.5
    p.write_text(json.dumps(o))
    assert "the ontology" in refused(root, out)


def test_a_trait_in_the_cast_sheet(life):
    root, out = life
    p = root / "org" / "characters.md"
    lines = p.read_text().splitlines(keepends=True)
    p.write_text("".join(l.replace("log_quality 0.", "log_quality 0.0") if l.startswith("- Sim:") else l for l in lines))
    assert "org/characters.md" in refused(root, out)


def test_a_class_in_the_criticality_table(life):
    root, out = life
    for name in ("assets.csv", "criticality.csv"):
        p = root / "org" / name
        p.write_text(p.read_text().replace(",A,", ",C,"))
    assert "org/" in refused(root, out)


def test_a_rule_in_the_code(life, monkeypatch):
    monkeypatch.setitem(worklog.KNOW["pm"], "fix", "looked at it")
    refused(*life)


def test_what_a_week_was_made_of_follows_the_companys_file(tmp_path):
    """Tables under other names, in other folders, are still watched, and so is the file itself. A note it does not name is not."""
    copy_package(tmp_path)
    (tmp_path / "people").mkdir()
    (tmp_path / where.CREW).rename(tmp_path / "people" / "staff.csv")
    edit(tmp_path / package.DEFAULT, where.CREW, "people/staff.csv")
    made = lambda: past.ingredients(package.at(tmp_path), ontology.ROOT / ontology.FILE)
    first = made()
    assert {package.DEFAULT, "people/staff.csv", where.PEOPLE, where.RULES} <= set(first["package"])
    assert any(f.startswith(where.PLANT + "/") for f in first["package"])
    (tmp_path / "org" / "a-new-note.md").write_text("Nothing reads this.\n")
    assert made() == first
    for f in ("people/staff.csv", package.DEFAULT, where.RULES):
        before = made()
        with open(tmp_path / f, "a") as out:
            out.write("\n")
        assert past.changed(before, made()) == [f]


# 4
def test_the_harmless_passes(life):
    root, out = life
    with open(root / "org" / "characters.md", "a") as f:
        f.write("\nA remark that changes nothing.\n")
    (root / "org" / "a-new-note.md").write_text("Nothing reads this.\n")
    with open(root / where.RULES, "a") as f:
        f.write("test-later,50,decisions/2026-12-22-matrix-core-first.md\n")
    assert night(root, out, "next")["ran"]


# 5
def test_rounding_is_not_a_change(life, monkeypatch):
    solve, rng = water.Water.solve, random.Random(1)
    nudge = lambda x: x * (1 + 1e-12 * rng.uniform(-1, 1))
    monkeypatch.setattr(water.Water, "solve", lambda self, level, capacity, demand, holes=None: solve(
        self, nudge(level), {p: nudge(c) for p, c in capacity.items()}, {z: nudge(q) for z, q in demand.items()}, holes))
    assert night(*life, "next")["ran"]


def test_the_limit():
    a = dict(events="e", sums={"x": 1000.0, "y": 0.0})
    assert past.same(a, dict(events="e", sums={"x": 1000.0 + 5e-6, "y": 5e-9}))
    for other in (dict(events="f", sums=a["sums"]), dict(events="e", sums={"x": 1000.5, "y": 0.0}), dict(events="e", sums={"x": 1000.0})):
        assert not past.same(a, other)


# 2
def test_a_state_from_before(life):
    root, out = life
    st = nightrun.load_state(out)
    del st["past"]
    nightrun.save_state(out, st)
    said = night(root, out, "next")
    assert said["ran"] and f"1 to {WEEKS} " in said["past"]
    assert len(nightrun.load_state(out)["past"]["weeks"]) == WEEKS + 1
    again = night(root, out, "after")
    assert again["ran"] and "past" not in again


# 6: a fault that began in one week and is repaired in a later one belongs to both
def test_a_fault_over_two_weeks():
    fault = dict(asset_id="X", type="seal", onset_h=100.0, repair_h=200.0, who="somebody")
    res = SimpleNamespace(step_min=5, core=None, zones=None, series={}, t=[], truth=[fault], stops=[])
    before, after = past.look(res, [], [], 2), past.look(SimpleNamespace(**{**vars(res), "truth": [{**fault, "repair_h": None}]}), [], [], 2)
    assert before[0] == after[0] and before[1] != after[1]


def test_26_weeks_one_at_a_time(tmp_path):
    for n in range(26):
        assert night(FROZEN, tmp_path, n)["ran"], n
    assert len(nightrun.load_state(tmp_path)["past"]["weeks"]) == 26


# 8
def test_it_stays_on_the_night_host(life):
    root, out = life
    st = nightrun.load_state(out)
    st["past"]["made"]["planted"] = {"note": "PLANTED-ENTRY"}
    nightrun.save_state(out, st)
    assert night(root, out, "next")["ran"]
    saved = nightrun.load_state(out)["past"]
    marks = ["PLANTED-ENTRY", *(w["events"] for w in saved["weeks"])]
    seen = [json.dumps(reportspush.sim_state(out, ROOT))] + [data.decode() for rel, data in files(out).items() if rel != "state.json"]
    assert not [m for m in marks for text in seen if m in text]
    assert "state.json" not in reportspush.candidates(out)


# 9
def test_cheap_at_52_weeks():
    cast, dated, pkg = worklog.load_cast(), changes.load(), package.at(FROZEN)
    res = world.run(seed=11, hours=168 * 52, step_min=5, cast=cast, dated=dated, repair_delay=(oc := oncall.OnCall(11, dated=dated)))
    rows, sides = worklog.build_log(res, cast, 11)
    begin = time.process_time()
    weeks, made = past.look(res, rows, sides, 52, oc.decisions), past.ingredients(pkg, ontology.ROOT / ontology.FILE)
    past.guard(past.remember(None, weeks, made), weeks, made)
    assert time.process_time() - begin <= 2.0
    saved = past.remember(None, weeks, made)
    assert len(json.dumps(saved, separators=(",", ":"))) / 52 <= 2000
