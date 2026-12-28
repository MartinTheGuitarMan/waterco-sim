"""Skills and learning (decisions/skills-and-learning-acceptance.md). Test numbers follow that list."""
import copy
import json
import re
from pathlib import Path

import numpy as np
import pytest

from wpc import changes, company, core, nightrun, ontology, replay, reportspush, skills

from . import where

from .frozen import FROZEN
from .test_company import firm

ROOT = Path(__file__).resolve().parent.parent
O, PEOPLE, YEAR = ontology.load(), ontology.people(), 365
ON = {s: 0.0 for s in core.STEPS}
OFF = {s: 0.0 for s in core.STEPS if s != "learning"}
BEFORE = {4: "cfef02c144404a92", 5: "244663d9266960a2", 7: "720dad049dfca8cb"}   # replay.fingerprint; the same on the commit that built this


def alone(seed, days, **kw):
    return core.alone(seed, days, step_h=1.0, starts=kw.pop("starts", ON), **kw)


def paired(tmp_path, rows, name="p"):
    root = firm(tmp_path / name)
    (root / where.PAIRS).write_text("learner,with,from_week,note\n" + rows)
    return root


def test_1_the_catalogue():
    assert ontology.check(O) == []
    o = copy.deepcopy(O)
    o["jobs"]["PM"]["skill"] = "welding"
    del o["jobs"]["seal repair"]["skill"]
    o["pump_types"]["blower"]["skill"] = "magic"
    bad = "; ".join(ontology.check(o))
    assert "job 'PM': unknown skill 'welding'" in bad and "job 'seal repair': skill is missing" in bad and "'blower': unknown skill 'magic'" in bad


def test_1_a_skill_nobody_has_a_level_for():
    o = copy.deepcopy(O)
    o["skills"]["instruments"] = {"for": "x", "without": "y"}
    with pytest.raises(ontology.OntologyError, match="instruments must be a number"):
        ontology.people(traits=ontology.known(o))


@pytest.mark.parametrize("week", BEFORE)
def test_2_10_learning_off_nothing_changes(week, monkeypatch):
    listed = changes.load()
    assert listed.weeks["skills-1-learning"] >= 6
    monkeypatch.setattr(changes, "load", lambda *a: changes.Changes({n: w for n, w in listed.weeks.items() if n.startswith(("oncall-", "core-", "water-"))}))
    assert replay.fingerprint(replay.life(11, week)).startswith(BEFORE[week])


def test_3_habits_show():
    careful, quick = dict(care=0.95, pace=0.8), dict(care=0.2, pace=1.2)
    got = []
    for habit in (careful, quick):
        people = {p: {**t, **habit, **dict.fromkeys(O["skills"], 0.6)} for p, t in PEOPLE.items()}
        runs = [alone(s, 200, people=people, starts=OFF) for s in range(30)]
        done = [e for c in runs for e in c.truth if e.get("quality") and e["type"] == "seal" and not e["early"]]
        got.append((np.mean([e["hours"] for e in done]), np.mean([e["quality"] == "poor" for c in runs for e in c.truth if e.get("quality")])))
    print("hours per seal and share done badly: careful", np.round(got[0], 3), "quick", np.round(got[1], 3))
    assert got[0][0] >= 1.2 * got[1][0] and got[0][1] < got[1][1]


def test_4_practice_helps_the_right_skill_only():
    c = alone(1, YEAR)
    now = c.skills.level
    used = {(x["person"], x["skill"]) for x in c.finished}
    assert now["Amir"]["pump maintenance"] > PEOPLE["Amir"]["pump maintenance"]
    assert any(now[p]["dosing"] > PEOPLE[p]["dosing"] for p in ("Maria", "Viktor", "Linda"))
    for p, mine in now.items():
        for s, x in mine.items():
            assert (p, s) in used or x <= PEOPLE[p][s]
    print({p: {s: (PEOPLE[p][s], round(x, 3)) for s, x in m.items() if x} for p, m in now.items()})


def test_5_beside_somebody_who_shares(tmp_path):
    root = paired(tmp_path, "Amir,Leif,1,\n")
    ends = []
    for co, shares in ((company.load(root), 1.0), (company.load(root), 0.0), (company.load(), 1.0)):
        people = copy.deepcopy(PEOPLE)
        people["Amir"]["pump maintenance"], people["Leif"]["shares"] = 0.3, shares
        ends.append(np.array([alone(s, 2 * YEAR, co=co, people=people).skills.level["Amir"]["pump maintenance"] for s in range(10)]))
    share, silent, by_himself = ends
    print("after two years from 0.3: beside one who shares", share.mean().round(3), "who does not", silent.mean().round(3), "alone", by_himself.mean().round(3))
    assert share.mean() > silent.mean() >= by_himself.mean() and (share > by_himself).all()


def test_6_pairing_costs(tmp_path):
    c = alone(3, YEAR, co=company.load(paired(tmp_path, "Amir,Leif,1,\n")))
    two = [x for x in c.finished if x["other"] and all(b for _, b, _ in x["practice"])]
    one = [x for x in c.finished if not any(b for _, b, _ in x["practice"])]
    assert len(two) > 10 and one
    for x in two:
        assert x["spent"] == pytest.approx(2 * sum(h for _, _, h in x["practice"]))
        assert {x["person"], x["other"]} == {"Amir", "Leif"}
    assert all(x["spent"] == pytest.approx(sum(h for _, _, h in x["practice"])) for x in one)
    x = dict(two[0])
    assert c.rate("Leif", x) == c.rate("Leif", {**x, "other": None})   # no faster


def test_7_limits():
    c = alone(2, 10 * YEAR)
    assert all(0 <= x <= 1 for m in c.skills.level.values() for x in m.values())
    assert all(c.skills.level[p][s] == 0 for p, t in PEOPLE.items() for s in O["skills"] if t[s] == 0)
    k = skills.Skills(O, PEOPLE)
    for d in range(YEAR):
        k.fade(d * 24.0)
    assert all(0 < k.level[p][s] < t[s] for p, t in PEOPLE.items() for s in O["skills"] if t[s] > 0)
    for _ in range(1000):
        k.practise("Viktor", "dosing", 1000, 0.0, beside="Maria")
    assert k.level["Viktor"]["dosing"] <= 1


@pytest.mark.parametrize("rows,why", [("Amir,Sara,1,\n", "Sara is in a pair in week 1 but is not a tech"), ("Amir,Leif,1,\nLinda,Leif,1,\n", "Leif is in two pairs"), ("Bo,Leif,1,\n", "Bo is in a pair")])
def test_8_a_wrong_pair_is_refused(tmp_path, rows, why):
    with pytest.raises(company.CompanyError, match=why):
        company.load(paired(tmp_path, rows))


def test_8_a_pair_works_from_its_week(tmp_path):
    co = company.load(paired(tmp_path, "Amir,Leif,5,\nAmir,,9,ends\n"))
    assert [co.pairs(168.0 * (w - 1)) for w in (4, 5, 8, 9)] == [[], [("Amir", "Leif")], [("Amir", "Leif")], []]
    c = alone(3, 7 * 20, co=co)
    together = [t / 168 + 1 for x in c.finished if x["other"] for _, t, _, _ in x["stints"][-1:]]
    assert together and 5 <= min(together) and max(together) < 9
    assert company.load().pairs(0.0) == [] and not (FROZEN / where.PAIRS).exists()


def test_8_a_pair_in_a_finished_week_is_refused(tmp_path):
    root = firm(tmp_path / "r")
    assert nightrun.run_night(root, tmp_path / "o", "a", free=lambda: 1.0)["ran"]
    (root / where.PAIRS).write_text("learner,with,from_week,note\nAmir,Leif,1,\n")
    with pytest.raises(company.CompanyError, match="pair Amir would change in week 1"):
        nightrun.run_night(root, tmp_path / "o", "b", free=lambda: 1.0)
    (root / where.PAIRS).write_text("learner,with,from_week,note\nAmir,Leif,2,\n")
    assert nightrun.run_night(root, tmp_path / "o", "b", free=lambda: 1.0)["ran"]


def test_9_hidden(tmp_path):
    for n in range(8):
        nightrun.run_night(ROOT, tmp_path, f"n{n}", free=lambda: 0.9)
    text = "\n".join(p.read_text() for p in (tmp_path / "reports").rglob("*.md")) + json.dumps(reportspush.sim_state(tmp_path, ROOT))
    assert len(text) > 1000 and not re.search(r"pump maintenance|electrical work|skill|learns|level of", text, re.I)
