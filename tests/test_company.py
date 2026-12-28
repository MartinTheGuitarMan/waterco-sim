"""Company facts (decisions/company-facts-acceptance.md). Test numbers follow that list."""
import ast
import copy
import json
import re
import shutil
from pathlib import Path

import pytest

from wpc import company, nightrun, oncall, package, world, worklog

from . import where

ROOT = Path(__file__).resolve().parent.parent
CAST = worklog.load_cast()


def firm(tmp_path, *swaps, add="", crew=""):
    """A copy of the company's files with lines changed or added."""
    for f in ("org", "decisions", "hidden"):
        shutil.copytree(ROOT / f, tmp_path / f, dirs_exist_ok=True)
    shutil.copy(ROOT / package.DEFAULT, tmp_path)
    p, c = tmp_path / where.FACTS, tmp_path / where.CREW
    text = p.read_text()
    for a, b in swaps:
        assert a in text
        text = text.replace(a, b)
    p.write_text(text + add)
    c.write_text(c.read_text() + crew)
    return tmp_path


def bare():
    """WaterCo without any entries in its register, whatever it has decided by now."""
    co = copy.copy(company.load())
    co.entries, co._registers = {}, {}
    return co


def pms(co, days=300):
    res = world.run(seed=3, hours=24 * days, step_min=60, record_every=24, faults=False, co=co)
    return [e["work_h"] for e in worklog.make_events(res, 3)]


def test_1_the_old_constants_are_gone():
    src = "\n".join(p.read_text() for p in (ROOT / "src/wpc").glob("*.py") if p.name in
                    ("oncall.py", "worklog.py", "grapevine.py", "kpi.py", "report.py", "world.py", "nightrun.py"))
    assert not re.search(r"^(MECH|ELEC|OPS|RATE|LOG_LABOUR_H|MANDATE_SEK|SAFETY_TYPES|SETPOINT|CFG|FIELDS)\b", src, re.M)
    assert not re.search(r"\b(20000|650)\b|% ?90\b", src)


def test_2_and_3_pm_interval(tmp_path):
    base = pms(company.load())
    more = pms(company.load(firm(tmp_path, add="PM interval (days),45,20,\n")))
    start = 168 * 19
    assert [h for h in base if h < start] == [h for h in more if h < start]
    assert len([h for h in more if h >= start]) > 1.5 * len([h for h in base if h >= start])
    none = pms(company.load(firm(tmp_path / "b", add="PM interval (days),0,20,\n")))
    assert [h for h in none if h >= start] == [] and none


def test_2_and_3_rota_and_mandate(tmp_path):
    co = company.load(firm(tmp_path, add="on-call rota,Jocke,5,\non-call mandate (SEK),50000,6,\n"))
    oc = oncall.OnCall(1, co=co)
    for w in range(8):
        oc("WC1-PL-HL-HLP01", "winding", 168.0 * w + 10, 20.0)
    assert [d["engineer"] for d in oc.decisions] == ["Sara", "Jocke", "Sara", "Jocke", "Jocke", "Jocke", "Jocke", "Jocke"]
    assert [d["escalated"] for d in oc.decisions] == [True] * 5 + [False] * 3
    assert oncall.check_decisions(oc.decisions, co=co) == []


def test_2_someone_leaves_and_someone_loses_a_trade(tmp_path):
    co = company.load(firm(tmp_path, crew="Leif,left,no,no,,3\n"))
    assert "Leif" in co.names(335, "tech") and "Leif" not in co.names(336, "tech")


def test_4_a_finished_week_keeps_its_values(tmp_path):
    root, out = firm(tmp_path / "r"), tmp_path / "out"
    night = lambda n: nightrun.run_night(root, out, n, free=lambda: 0.9, cast=CAST)
    assert night("n1")["ran"]
    facts = root / where.FACTS
    old = facts.read_text()
    before = {p: p.read_bytes() for p in out.rglob("*") if p.is_file()}
    facts.write_text(old.replace("PM interval (days),90,1", "PM interval (days),60,1"))
    with pytest.raises(company.CompanyError, match=r"PM interval \(days\) would change in week 1"):
        night("n2")
    assert {p: p.read_bytes() for p in out.rglob("*") if p.is_file()} == before
    facts.write_text(old + "PM interval (days),60,2,\n")
    assert night("n2")["ran"]
    assert json.loads((out / "state.json").read_text())["company"]["fact PM interval (days)"] == {"1": "90", "2": "60"}


@pytest.mark.parametrize("swap,add,crew,why", [
    (("labour rate (SEK per hour),650,1,\n", ""), "", "", "'labour rate (SEK per hour)' is missing"),
    (("mandate (SEK),20000", "mandate (SEK),lots"), "", "", "must be a number from 0"),
    (("PM interval (days),90", "PM interval (days),90.5"), "", "", "must be a whole number"),
    (("PM interval (days),90,1", "PM interval (days),90,2"), "", "", "has no value for week 1"),
    (None, "PM interval (days),60,1,\n", "", "is given twice for week 1"), (None, "coffee,black,1,\n", "", "does not know the fact 'coffee'"),
    (None, "PM interval (days),60\n", "", "has 2 columns"), (None, "on-call rota,Bertil,4,\n", "", "Bertil is on the on-call rota"),
    (("log fields,entry_id; ", "log fields,"), "", "", "'log fields' from week 1 must be"),
    (None, "", "Leif,wizard,yes,no,,4\n", "role must be one of"), (None, "", "Leif,tech,maybe,no,,4\n", "must be yes or no")])
def test_5_broken_files_are_refused(tmp_path, swap, add, crew, why):
    with pytest.raises(company.CompanyError, match=re.escape(why)):
        company.load(firm(tmp_path, *([swap] if swap else []), add=add, crew=crew))


@pytest.mark.parametrize("name", (where.FACTS, where.CREW, where.SPARES))
def test_5_a_missing_file_is_refused(tmp_path, name):
    (firm(tmp_path) / name).unlink()
    with pytest.raises(package.PackageError, match=f"there is no file {name}"):
        company.load(tmp_path)


def test_5_a_tech_without_a_character_sheet_is_refused(tmp_path):
    with pytest.raises(company.CompanyError, match="no character sheet .* Bertil"):
        nightrun.run_night(firm(tmp_path / "r", crew="Bertil,tech,yes,no,,2\n"), tmp_path / "o", "n1", free=lambda: 0.9)


ALLOWED = set()


def test_7_no_cast_name_in_the_code():
    text = (ROOT / "org/characters.md").read_text()
    names = set(company.load().crew) | {n.split()[0] for n in re.findall(r"^\| ([A-ZÅÄÖ]\S+ \S+) \|", text, re.M)}
    assert len(names) > 15
    found = set()
    for p in (ROOT / "src/wpc").glob("*.py"):
        for node in ast.walk(ast.parse(p.read_text())):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                found |= {(p.name, n) for n in names if re.search(rf"\b{n}\b", node.value)}
    assert found == ALLOWED
