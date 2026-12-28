"""Matrix core step 5: causes that come back (decisions/matrix-core-step-5-acceptance.md)."""
import copy
import json

import numpy as np
import pytest

from wpc import core, graph, nightrun, ontology, reportspush

from .test_company import firm as files
from .test_core import NO_PM, YEAR, failures, run
from .test_core_parts import FOUR, ROOT

FIVE = {**FOUR, 5: 0.0}


def alone(seed, days, starts=FIVE, **kw):
    return core.alone(seed, days, step_h=1.0, starts=starts, **kw)


def next_seal(seed, remove):
    """Days from a seal repair to the next seal defect on a misaligned pump, with the cause left in or removed."""
    o = copy.deepcopy(ontology.load())
    o["work"]["plants_a_defect"] = {"good": 0.0, "poor": 0.0}
    c = core.alone(seed, 0, starts={5: 0.0}, onto=o, co=NO_PM, n=4)
    i, j = seed % 4, c.modes.index("seal")
    keep = c.limit[i, j]
    c.limit[:] = 1e9   # no other defect may begin
    c.add_cause(i, "misalignment", 0.0)
    c.step(0.0, 24.0)
    if remove:
        for cause in list(c.causes[i]):
            c.remove_cause(i, cause, 0.0)
    c.work(i, "seal repair", 0.0, ("a try", i))
    c.limit[i, j], c.cum[i, j] = keep, 0.0
    n = len(c.truth)
    for k in range(1, 5000):
        c.step(24.0 * k, 24.0)
        if len(c.truth) > n:
            assert c.truth[-1]["type"] == "seal"
            return k
    raise AssertionError("no new defect")


@pytest.mark.parametrize("part", range(4))
def test_5_the_cause_brings_the_fault_back_sooner(part):
    left, gone = (np.array([next_seal(s, r) for s in range(50 * part, 50 * part + 50)]) for r in (False, True))
    assert (left < gone).all() and left.mean() <= 0.75 * gone.mean()


def test_5a_no_causes_equals_step_4():
    o = ontology.load()
    o["causes"] = {}
    keep = ("asset_id", "type", "onset_h", "fail_h", "repair_h", "quality", "who")
    for s in range(3):
        a, b = alone(s, 2 * YEAR, starts=FOUR), alone(s, 2 * YEAR, onto=o)
        assert [[e.get(k) for k in keep] for e in a.truth] == [[e.get(k) for k in keep] for e in b.truth]


def test_5b_removing_the_causes_helps_what_they_wear():
    o = ontology.load()
    for d in o["causes"].values():
        d.update(at_start={}, left_by_poor=0.0)
    count = lambda c, ms: sum(e["type"] in ms for e in c.truth)
    runs = [(alone(s, 3 * YEAR), alone(s, 3 * YEAR, onto=o)) for s in range(10)]
    assert sum(count(a, ("bearing", "seal")) > count(b, ("bearing", "seal")) for a, b in runs) >= 9
    left, gone = (sum(count(r[k], ("winding", "blockage")) for r in runs) for k in (0, 1))
    assert abs(left / gone - 1) <= 0.10


def test_5c_how_causes_come_and_go():
    log = []
    for s in range(10):
        c = alone(s, 3 * YEAR)
        log += c.cause_log
        fresh = alone(s, 0)
        built_in = [{k for k in p if k != "misalignment"} for p in fresh.causes]
        assert [{k for k in p if k != "misalignment"} for p in c.causes] == built_in
    assert {e["what"] for e in log} == {"came", "went"}
    assert all(e["cause"] == "misalignment" and e["by"] in ("bearing repair", "motor swap") for e in log)


def test_5d_the_graph_can_be_walked():
    c, untouched = alone(3, 2 * YEAR), alone(3, 2 * YEAR)
    nodes, links = graph.build(c)
    assert len(graph.build(c)[1]) == len(links)
    c2 = [(e["asset_id"], e["onset_h"], e["repair_h"]) for e in c.truth]
    assert c2 == [(e["asset_id"], e["onset_h"], e["repair_h"]) for e in untouched.truth]
    assert all(a in nodes and b in nodes for a, _, b, _ in links)
    when = lambda k: nodes[k]["rec"]["onset_h"] if k[0] == "defect" else nodes[k]["job"]["states"][0][1] if k[0] == "job" else None
    for a, what, b, t in links:
        if what in ("repaired by", "came back as", "left behind") and None not in (when(a), when(b)):
            assert when(a) <= when(b) + 0.01, (a, what, b)
    again = 0
    for k, f in nodes.items():
        if k[0] != "defect":
            continue
        rec = f["rec"]
        assert sum(b == k and w == "had" for a, w, b, _ in links) == 1
        if rec["repair_h"] is not None:
            jobs = [b for a, w, b, _ in links if a == k and w == "repaired by"]
            assert len(jobs) == 1 and nodes[jobs[0]]["job"]["states"][-1][0] == "closed"
        causes, before = graph.why(nodes, links, k)
        assert {x[1] for x in causes if x[0] == "cause"} == set(rec.get("causes", []))
        again += bool(before)
        assert all(set(nodes[b]["rec"].get("causes", [])) for b in before)
    assert again > 10


def test_1_prevention_still_matters_with_all_five():
    w, wo = (np.array([failures(alone(s, 3 * YEAR, **kw)) for s in range(10)]) for kw in ({}, dict(co=NO_PM)))
    assert (w < wo).sum() >= 9


def test_14_causes_need_their_links():
    o = ontology.load()
    o["causes"]["misalignment"].update(wears=["rust"], jobs=["prayer"])
    o["causes"]["wrong seal material"]["at_start"] = {"teapot": 1}
    bad = " ".join(ontology.check(o))
    assert "unknown failure mode 'rust'" in bad and "unknown job 'prayer'" in bad and "unknown pump type 'teapot'" in bad


def test_16_no_report_names_a_cause(tmp_path):
    root = files(tmp_path / "r")
    for n in range(8):
        nightrun.run_night(root, tmp_path / "o", f"n{n}", free=lambda: 0.9)
    text = "\n".join(q.read_text() for q in (tmp_path / "o/reports").rglob("*") if q.is_file()) + json.dumps(reportspush.sim_state(tmp_path / "o", ROOT))
    res = run(8)
    assert any(res.core.causes) and any(e.get("causes") for e in res.truth)
    assert len(text) > 1000 and not any(c in text for c in [*ontology.load()["causes"], "misaligned", '"causes"'])
