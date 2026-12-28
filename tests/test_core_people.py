"""Matrix core step 3: a real person does the work (decisions/matrix-core-step-3-acceptance.md)."""
import ast
import copy
from pathlib import Path

import numpy as np
import pytest

from wpc import company, core, ontology

from . import where
from .test_company import firm as files

from .test_core import CO, YEAR, failures, firm, run

ROOT = Path(__file__).resolve().parent.parent
THREE = {2: 0.0, 3: 0.0}
PEOPLE = ontology.people()


def alone(seed, days, **kw):
    return core.alone(seed, days, step_h=1.0, starts=THREE, **kw)


def crew(co=CO, **trades):
    """The company with only these techs, each with their trades: crew(Leif='m', Maria='e')."""
    rows = copy.deepcopy(co.crew)
    for p, ws in rows.items():
        if ws[1]["role"] == "tech":
            t = trades.get(p)
            ws[1].update(role="tech" if t else "left", mechanical="yes" if t and "m" in t else "no", electrical="yes" if t and "e" in t else "no")
    return company.Company(co.facts, rows, co.spares)


@pytest.fixture(scope="module")
def year():
    return [alone(s, YEAR) for s in range(4)]


def test_10_every_repair_can_be_traced(year):
    n = 0
    for c in year:
        for rec in c.truth:
            if rec["repair_h"] is None:
                continue
            steps = c.trace(rec)
            names = [s[0] for s in steps]
            assert names[-2:] == ["done", "closed"] and {"reported", "assessed", "waiting", "scheduled"} <= set(names)
            assert all(who and why for _, _, who, why in steps)
            told = [s for s in steps if s[0] != "noticed"]
            assert [s[1] for s in told] == sorted(s[1] for s in told)
            assert steps[0][1] >= rec["onset_h"] - 0.01 and abs(steps[-1][1] - rec["repair_h"]) < 0.01
            n += 1
    assert n > 200


def test_11_nobody_in_two_places_or_where_they_should_not_be(year):
    called = 0
    for c in year:
        stints = {}
        for x in c.finished:
            for p, a, b, called_in in x["stints"]:
                stints.setdefault(p, []).append((a, b))
                called += called_in
                assert CO.person(p)[x["trade"]] == "yes" and PEOPLE[p][x["skill"]] > 0
                assert not c.away(p, a)
                if not called_in:
                    assert c.on_shift(a) and b % 24 <= CO.fact("day shift ends (hour)") and b - a <= 8
                    assert b % 24 >= 7
        for p, ws in stints.items():
            ws.sort()
            assert all(b0 <= a1 for (_, b0), (a1, _) in zip(ws, ws[1:])), p
    assert called > 10


def test_12_the_person_matters():
    got = {}
    for who in ("Leif", "Pelle"):
        co = crew(**{who: "m", "Maria": "e"})
        runs = [alone(s, 3 * YEAR, co=co) for s in range(10)]
        jobs = [e for c in runs for e in c.truth if e.get("who") == who]
        got[who] = (np.mean([e["hours"] for e in jobs if e["type"] == "bearing" and not e["early"]]), np.mean([e["quality"] == "poor" for e in jobs]))
    assert got["Pelle"][0] < got["Leif"][0] and got["Pelle"][1] > got["Leif"][1]


def test_12_a_skilled_and_careful_crew_gets_fewer_failures():
    def all_like(x):
        return {p: {**t, "pump maintenance": x, "electrical work": x, "dosing": x, "care": x} for p, t in PEOPLE.items()}
    good, bad = (np.array([failures(alone(s, 3 * YEAR, people=all_like(x))) for s in range(10)]) for x in (0.95, 0.3))
    assert good.mean() < bad.mean() and (good < bad).sum() >= 8


def quarters(c):
    return [np.mean([n for t, n in c.backlog if q * YEAR * 6 <= t < (q + 1) * YEAR * 6]) for q in range(4)]


def test_12b_a_stretched_crew_falls_behind(year):
    co = crew(firm(("tech time on other work (share)", 0.9, 1)), Amir="m", Viktor="e")
    small = np.mean([quarters(alone(s, YEAR, co=co)) for s in range(5)], axis=0)
    full = np.mean([quarters(c) for c in year], axis=0)
    assert small[3] > small[1] > small[0] and small[3] > 5 * full[3]
    assert full[3] <= 2 * full[1]


def test_15_no_model_anywhere_in_the_core():
    for name in ("core", "ontology", "company", "changes", "oncall", "world", "worklog", "kpi", "report"):
        tree = ast.parse((ROOT / f"src/wpc/{name}.py").read_text())
        for node in ast.walk(tree):
            mods = [a.name for a in node.names] if isinstance(node, (ast.Import, ast.ImportFrom)) else []
            mods += [node.module or ""] if isinstance(node, ast.ImportFrom) else []
            assert not any(w in m for m in mods for w in ("copilot", "ollama", "anthropic", "openai", "httpx", "urllib", "requests")), name
    res = run(8)
    assert res.core.finished and all(x["states"][-1][0] == "closed" for x in res.core.finished)
    assert all(x["states"][-1][0] in ("waiting", "scheduled", "assessed") for x in res.core.jobs)


def test_the_jobs_reach_the_log_under_the_right_name():
    from wpc import kpi, worklog
    res = run(20, step_min=60, record_every=24)
    rows, sides = worklog.build_log(res, worklog.load_cast(), 11)
    done = {(x["asset_id"], round(x["states"][-1][1], 2)): x["states"][-1][2] for x in res.core.finished if x["states"][-1][1] <= res.t[-1]}   # what was finished after the last recorded hour is not written yet
    mine = [s for s in sides if (s["asset_id"], round(s["work_h"], 2)) in done]
    assert len(mine) == len(done)
    assert all(done[s["asset_id"], round(s["work_h"], 2)] == s["author"] for s in sides if (s["asset_id"], round(s["work_h"], 2)) in done)
    assert kpi.check_inputs(res, rows, sides) == [] and worklog.validate_timing(sides) == []


def test_an_impossible_person_is_refused(tmp_path):
    files(tmp_path)
    (tmp_path / where.PEOPLE).write_text((ROOT / where.PEOPLE).read_text().replace("Leif,0.95", "Leif,9.5"))
    with pytest.raises(ontology.OntologyError, match="Leif"):
        ontology.people(tmp_path)
