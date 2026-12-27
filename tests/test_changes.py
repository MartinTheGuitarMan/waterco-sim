"""Dated changes (decisions/2026-12-22-dated-changes-acceptance.md). Test numbers follow that list."""
import json
import re
from pathlib import Path

import pytest

from wpc import changes, nightrun, oncall, reportspush, world

from . import where

ROOT = Path(__file__).resolve().parent.parent
DOSING = "WC1-PL-L2-DOS02"
HEAD = "name,week,decision\n"


def root(tmp_path, body, head=HEAD):
    (tmp_path / "decisions").mkdir(exist_ok=True)
    (tmp_path / "decisions" / "a.md").write_text("# A\n")
    (tmp_path / where.RULES).write_text(head + body)
    return tmp_path


@pytest.mark.parametrize("week", (1, 2, 5))
def test_2_the_rule_starts_where_the_list_says(tmp_path, week):
    dated = changes.read(root(tmp_path, f"oncall-safety,{week},decisions/a.md\n"), where.RULES)
    for w in range(1, 7):
        oc = oncall.OnCall(1, dated=dated)
        oc(DOSING, "seal", 168 * (w - 1) + 12, 20.0)
        assert ("safety" in oc.decisions[0]["reason"]) == (w >= week)
        assert oncall.check_decisions(oc.decisions, dated=dated) == []


def test_2_no_start_week_left_in_the_code():
    assert not re.search(r"168\.0 \* \d|336|_FROM", (ROOT / "src/wpc/oncall.py").read_text())
    assert changes.load().weeks["oncall-safety"] == 3


@pytest.mark.parametrize("body,why", [
    ("x,3\n", "line 2: needs"), ("x,,decisions/a.md\n", "line 2: needs"), ("x,0,decisions/a.md\n", "whole number"),
    ("x,2.5,decisions/a.md\n", "whole number"), ("x,-1,decisions/a.md\n", "whole number"), ("x,soon,decisions/a.md\n", "whole number"),
    ("x,3,decisions/a.md\nx,4,decisions/a.md\n", "line 3: 'x' is on the list twice"), ("x,3,decisions/b.md\n", "no decision file"),
    ("x,3,../a.md\n", "no decision file")])
def test_3_a_broken_list_is_refused(tmp_path, body, why):
    with pytest.raises(changes.ChangeError, match=re.escape(why)):
        changes.read(root(tmp_path, body), where.RULES)


def test_3_wrong_header_or_no_list(tmp_path):
    with pytest.raises(changes.ChangeError, match="first line"):
        changes.read(root(tmp_path, "", head="name,when\n"), where.RULES)
    (tmp_path / where.RULES).unlink()
    with pytest.raises(changes.ChangeError, match="missing"):
        changes.read(tmp_path, where.RULES)


def test_4_an_unknown_name_is_an_error():
    with pytest.raises(changes.ChangeError, match="nosuch"):
        changes.load().applies("nosuch", 0)


@pytest.mark.parametrize("before,now,named", [
    ({"a": 3}, {"a": 3}, None), (None, {"a": 1}, None), ({}, {"a": 6}, None), ({"a": 6}, {"a": 7}, None), ({"a": 6}, {}, None),
    ({}, {"a": 5}, "a was added, but week 5"), ({"a": 3}, {}, "a was removed, but week 3"),
    ({"a": 3}, {"a": 8}, "a was moved from week 3 to 8, but week 3"), ({"a": 8}, {"a": 2}, "a was moved from week 8 to 2, but week 2")])
def test_5_only_finished_weeks_are_protected(before, now, named):
    out = changes.rewrites(before, now, weeks_done=5)
    assert (out == []) if named is None else (len(out) == 1 and named in out[0])


def snapshot(out):
    return {str(p.relative_to(out)): p.read_bytes() for p in out.rglob("*") if p.is_file()}


def test_5_the_night_refuses_before_it_writes(tmp_path, capsys):
    assert nightrun.run_night(ROOT, tmp_path, "n1", free=lambda: 0.9)["ran"]
    st = json.loads((tmp_path / "state.json").read_text())
    assert st["changes"] == changes.load().weeks
    st["changes"] = {**st["changes"], "gone": 1}
    (tmp_path / "state.json").write_text(json.dumps(st))
    before = snapshot(tmp_path)
    with pytest.raises(changes.ChangeError, match="gone was removed, but week 1"):
        nightrun.run_night(ROOT, tmp_path, "n2", free=lambda: 0.9)
    assert snapshot(tmp_path) == before
    assert nightrun.main(["--root", str(ROOT), "--out", str(tmp_path), "--night", "n2", "--no-copilot"]) == 1
    assert "gone was removed" in capsys.readouterr().out and snapshot(tmp_path) == before


def test_5_a_state_from_before_the_list_is_accepted(tmp_path):
    st = nightrun.load_state(tmp_path)
    st["week"] = 3
    nightrun.save_state(tmp_path, st)
    assert nightrun.run_night(ROOT, tmp_path, "n4", free=lambda: 0.9)["ran"]


def test_6_across_a_start_week_the_past_stays(tmp_path):
    dated = changes.load()
    runs = {}
    for weeks in (2, 3, 4):
        oc = oncall.OnCall(11, dated=dated)
        world.run(seed=11, hours=168 * weeks, repair_delay=oc)
        runs[weeks] = oc.decisions
    for a, b in ((2, 3), (3, 4)):
        past = lambda n: [d for d in runs[n] if d["hour"] < 168 * a]  # a decision is made when the fault begins, for a later hour
        assert past(a) and past(b) == past(a)


def test_7_a_second_change_needs_one_line_and_one_question(tmp_path):
    dated = changes.read(root(tmp_path, "oncall-safety,3,decisions/a.md\nlonger-shifts,4,decisions/a.md\n"), where.RULES)
    shift = lambda hour: 10 if dated.applies("longer-shifts", hour) else 8
    assert [shift(168 * w + 1) for w in range(5)] == [8, 8, 8, 10, 10]


def test_8_the_list_is_not_in_what_leaves_the_night_host(tmp_path):
    assert nightrun.run_night(ROOT, tmp_path, "n1", free=lambda: 0.9)["ran"]
    assert "changes" not in reportspush.sim_state(tmp_path, ROOT)
    assert not any("oncall-safety" in p.read_text() for p in (tmp_path / "reports").rglob("*.md"))
