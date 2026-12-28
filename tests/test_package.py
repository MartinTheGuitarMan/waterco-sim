"""People: general in the Matrix, individual in the package (decisions/traits-belong-to-the-package-acceptance.md). Numbers follow that list."""
import csv
import json
import re
import shutil
from pathlib import Path

import numpy as np
import pytest

from wpc import assets, changes, company, nightrun, oncall, ontology, package, plant, replay, reportspush, walkdown, water, world, worklog

from . import where

from .test_company import firm

ROOT = Path(__file__).resolve().parent.parent
BEFORE = {4: "cfef02c144404a92", 7: "720dad049dfca8cb"}   # replay.fingerprint, sim weeks 5 and 8; the same on the commit that built this


def test_1_the_path_is_written_once():
    hits = [f.name for f in (ROOT / "src/wpc").glob("*.py") if re.search(r"""["'](hidden|ontology/people)""", f.read_text())]
    assert hits == ["package.py"]


def names():
    out = set()
    with open(ROOT / where.CREW, newline="") as f:
        out |= {r["person"] for r in csv.DictReader(f)}
    for line in re.findall(r"^### (.+?) — ", (ROOT / "org/characters.md").read_text(), re.M):
        out |= set(re.findall(r"\w+", line))
    return out - {"Per"}   # also the English word; the same person's nickname and family name are looked for


def named(folder, who):
    return [(f.name, n) for f in sorted(Path(folder).rglob("*")) if f.is_file() and f.suffix != ".pyc" for n in who if re.search(rf"\b{n}\b", f.read_text())]


def test_2_no_names(tmp_path):
    who = names()
    assert {"Leif", "Holm", "Nyberg", "Jocke", "Annika"} <= who
    assert named(ROOT / "src/wpc", who) == [] and named(ROOT / "ontology", who) == []
    (tmp_path / "x.py").write_text("# as " + "Holm said\n")
    assert named(tmp_path, who) == [("x.py", "Holm")]


CREW = """person,role,mechanical,electrical,on-call habit,from_week
Ada,engineer,yes,yes,a tripped pump is handled at once,1
Bo,tech,yes,no,,1
Cleo,tech,no,yes,,1
Dag,tech,yes,yes,,1
Eva,operator,no,no,,1
Finn,CEO,no,no,,1
"""
TRAITS = "person,pump maintenance,electrical work,dosing,care,pace,observation,reports,learns,shares,why\nBo,0.6,0,0,0.5,1.1,0.5,0.9,1,1,x\nCleo,0,0.9,0.5,0.7,0.7,0.8,0.2,1,1,y\nDag,0.8,0.4,0.6,0.95,1.5,0.3,0.6,1,1,z\n"


@pytest.fixture
def other(tmp_path):
    root = firm(tmp_path, ("Sara; Jocke", "Ada"), ("10 Nadia; 18 Erik; 2 Kent", "9 Eva"))
    (root / where.CREW).write_text(CREW)
    (root / where.PEOPLE).write_text(TRAITS)
    return root


def test_3_another_crew(other):
    co, dated = company.load(other), changes.Changes({n: 1 for n in changes.load().weeks})
    cast = {p: dict(log_quality=0.6, log_delay=0.3, ai_trust=0.3, change_appetite=0.5) for p in co.crew}
    res = world.run(seed=5, hours=168 * 8, step_min=15, co=co, dated=dated, cast=cast, people=ontology.people(other),
                    repair_delay=oncall.OnCall(5, dated=dated, co=co))
    done = res.core.finished
    assert len(done) > 20 and {x["person"] for x in done} == {"Bo", "Cleo", "Dag"}
    rows, sides = worklog.build_log(res, cast, 5)
    assert rows and {s["author"] for s in sides} <= set(co.crew)


@pytest.mark.parametrize("old,new,why", [
    ("Bo,0.6", "Bob,0.6", "Bo: no true traits"), ("observation,reports", "eyesight,reports", "no trait or skill 'eyesight'.*observation must be a number"),
    ("0.95,1.5", ",1.5", "Dag: care must be a number"), ("0.7,0.7", "0.7,9", "Cleo: pace must be a number from 0.2 to 3")])
def test_4_refused_with_a_message(other, old, new, why):
    p = other / where.PEOPLE
    assert old in TRAITS
    p.write_text(TRAITS.replace(old, new))
    with pytest.raises(ontology.OntologyError, match=why):
        ontology.people(other, techs=("Bo", "Cleo", "Dag"))


def test_4_the_core_refuses_a_stranger(other):
    dated = changes.Changes({n: 1 for n in changes.load().weeks})
    people = {p: t for p, t in ontology.people(other).items() if p != "Bo"}
    with pytest.raises(ontology.OntologyError, match="no true traits for Bo"):
        world.run(seed=5, hours=1, co=company.load(other), dated=dated, people=people)


@pytest.mark.parametrize("week", BEFORE)
def test_5_nothing_moved_but_the_files(week):
    if any(w <= week + 1 for n, w in changes.load().weeks.items() if not n.startswith(("core-", "water-", "oncall-"))):
        pytest.skip("a later dated change starts in these weeks")
    assert replay.fingerprint(replay.life(11, week)).startswith(BEFORE[week])


def test_5_the_walkdown_note_is_the_same():
    note = next(r["note"] for r in plant.true_plant() if r["asset_type"] == "single-board computer")
    assert note and note in (ROOT / "reports/walkdown-2026-12-23.md").read_text()


def test_6_hidden_stays_hidden(tmp_path):
    for name in ("report", "kpi", "grapevine", "dashboard", "reportspush", "sitepush", "historian", "status", "worklog", "oncall"):
        assert not re.search(r"\bpackage\b|people\(|hidden/", (ROOT / f"src/wpc/{name}.py").read_text()), name
    for n in range(6):
        nightrun.run_night(ROOT, tmp_path, f"n{n}", free=lambda: 0.9)
    text = "\n".join(p.read_text() for p in (tmp_path / "reports").rglob("*.md")) + json.dumps(reportspush.sim_state(tmp_path, ROOT))
    with open(ROOT / where.PEOPLE, newline="") as f:
        whys = [r["why"] for r in csv.DictReader(f)]
    assert len(text) > 1000 and not any(w in text for w in whys) and "hidden" not in text.lower()


def test_7_a_changed_trait_is_refused(tmp_path):
    root = firm(tmp_path / "r")
    listed = root / where.RULES
    listed.write_text(listed.read_text().replace("core-3-people,4,", "core-3-people,1,").replace("core-1-ageing,4,", "core-1-ageing,1,").replace("core-2-noticing,4,", "core-2-noticing,1,"))
    assert nightrun.run_night(root, tmp_path / "o", "a", free=lambda: 1.0)["ran"]
    p = root / where.PEOPLE
    p.write_text(p.read_text().replace("Leif,0.95", "Leif,0.90"))
    with pytest.raises(water.NetworkError, match="people.csv changed, but sim week 1 ran with it"):
        nightrun.run_night(root, tmp_path / "o", "b", free=lambda: 1.0)
