"""One file names a company (decisions/a-company-is-a-file-acceptance.md). Test numbers follow that list."""
import json
import re
import shutil
from datetime import datetime
from pathlib import Path

import pytest
import yaml

from wpc import changes, company, nightrun, package, plant, replay, world, worklog

from . import where
from .test_elsewhere import kalla, life, shape

ROOT = Path(__file__).resolve().parent.parent
CAST = worklog.load_cast()
FILE = """name: Kalla
kind: waterworks
first day: 2031-01-06
company side:
  how we work: books/rules-of-the-house.csv
  crew: books/people-here.csv
  who they are: books/faces.md
  spares: books/shelf.csv
  assets: books/list.csv
  criticality: books/classes.csv
hidden side:
  people: truth/insides.csv
  plant: truth/works
"""


def settle(checkout):
    """Kalla in a folder of its own beside WaterCo's files, with other names for its tables and no list of rules."""
    here, there = yaml.safe_load(FILE), kalla(checkout / "tmp")
    root, old = checkout / "kalla", yaml.safe_load((there / package.DEFAULT).read_text())
    for side, tables in ((s, here[s]) for s in ("company side", "hidden side")):
        for k, path in tables.items():
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.move(there / old[side][k], root / path)
    shutil.rmtree(there)
    (root / "kalla.yaml").write_text(FILE)
    return root / "kalla.yaml"


@pytest.fixture(scope="module")
def checkout(tmp_path_factory):
    """A checkout with both companies in it. Not to be changed."""
    top = tmp_path_factory.mktemp("checkout")
    for f in ("org", "decisions", "hidden"):
        shutil.copytree(ROOT / f, top / f)
    shutil.copy(where.HERE.file, top)
    settle(top)
    return top


def night(where_, out, n):
    return nightrun.run_night(where_, out, f"n{n}", free=lambda: 0.9, cast=CAST)


def files(out):
    return {str(p.relative_to(out)): p.read_bytes() for p in out.rglob("*") if p.is_file()}


def test_1_waterco_is_the_default():
    pkg = package.at()
    assert (pkg.name, pkg.kind, pkg.first_day, pkg.root) == ("WaterCo", "waterworks", datetime(2027, 1, 4), ROOT)
    assert package.at(ROOT).file == pkg.file == package.at(ROOT / "waterco.yaml").file and package.at(pkg) is pkg
    assert replay.digest(week=0, where=ROOT / "waterco.yaml").startswith("bf289d75ee044fb7")


def test_2_a_state_from_before_goes_on(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    assert night(ROOT, a, 1)["ran"]
    st = json.loads((a / "state.json").read_text())
    assert st.pop("company file") == "WaterCo"
    shutil.copytree(a, b)
    (b / "state.json").write_text(json.dumps(st))
    assert night(ROOT, a, 2)["ran"] and night(ROOT, b, 2)["ran"]
    said = lambda out: {n: json.loads(b) if n == "state.json" else b for n, b in files(out).items()}
    assert said(a) == said(b)


def test_3_a_new_company_is_a_new_file(checkout, tmp_path):
    for n in range(8):
        assert night(checkout / "kalla/kalla.yaml", tmp_path / "o", n)["ran"]
    text = "\n".join(p.read_text() for p in (tmp_path / "o").rglob("*") if p.is_file())
    assert "WC1" not in text and "WaterCo" not in text
    weekly = sorted((tmp_path / "o/reports/weekly").glob("*.md"))
    assert len(weekly) == 8 and "2031-01-06 to 2031-01-12" in weekly[0].read_text()
    st = json.loads((tmp_path / "o/state.json").read_text())
    assert st["company file"] == "Kalla" and st["week"] == 8 and {"books/list.csv", "truth/insides.csv"} <= set(st["plant"])


def test_3_neither_changes_the_other(checkout):
    k, w = checkout / "kalla/kalla.yaml", checkout / "waterco.yaml"
    alone = shape(life(k, weeks=5))
    ours = replay.digest(week=3, where=w)
    assert shape(life(k, weeks=5)) == alone and replay.digest(week=3) == ours   # one after the other, and WaterCo without Kalla beside it


def test_4_no_mixing(checkout, tmp_path):
    k, w = checkout / "kalla/kalla.yaml", checkout / "waterco.yaml"
    for mine, other, say in ((k, w, "waterco.yaml: these weeks belong to Kalla, not to WaterCo"), (w, k, "kalla.yaml: these weeks belong to WaterCo, not to Kalla")):
        out = tmp_path / mine.stem
        assert night(mine, out, 1)["ran"]
        before = files(out)
        with pytest.raises(package.PackageError, match=say):
            night(other, out, 2)
        assert files(out) == before
    st = json.loads((tmp_path / "waterco/state.json").read_text())
    del st["company file"]   # from before companies had names
    (tmp_path / "waterco/state.json").write_text(json.dumps(st))
    with pytest.raises(package.PackageError, match="belong to WaterCo"):
        night(k, tmp_path / "waterco", 2)


def test_4_the_launcher_says_so(checkout, tmp_path, capsys):
    assert night(checkout / "kalla/kalla.yaml", tmp_path, 1)["ran"]
    assert nightrun.main(["--root", str(ROOT), "--out", str(tmp_path), "--night", "x", "--no-copilot"]) == 1
    assert "the night is refused: waterco.yaml: these weeks belong to Kalla" in capsys.readouterr().out


SWAPS = {"unknown key": ("kind: waterworks", "kind: waterworks\nmotto: water", "'motto': unknown key"),
         "unknown table": ("  crew:", "  staff: books/shelf2.csv\n  crew:", "company side: 'staff': unknown key"),
         "missing key": ("first day: 2031-01-06\n", "", "'first day' is missing"),
         "missing table": ("  spares: books/shelf.csv\n", "", "company side: 'spares' is missing"),
         "twice": ("name: Kalla\n", "name: Kalla\nname: Kall\n", "'name' is there twice"),
         "kind": ("kind: waterworks", "kind: brewery", "'kind': the Matrix knows waterworks, not 'brewery'"),
         "not there": ("books/shelf.csv", "books/shelves.csv", "company side: 'spares': there is no file books/shelves.csv"),
         "no folder": ("truth/works", "truth/insides2", "hidden side: 'plant': there is no folder truth/insides2"),
         "outside": ("books/shelf.csv", "../org/spares.csv", "company side: 'spares': ../org/spares.csv is outside the package"),
         "absolute": ("books/shelf.csv", "/etc/hosts", "company side: 'spares': /etc/hosts is outside the package"),
         "both sides": ("truth/insides.csv", "books/shelf.csv", "hidden side: 'people': books/shelf.csv is company side: 'spares' too"),
         "in the plant": ("books/shelf.csv", "truth/works/parts.csv", "company side: 'spares': lies inside the hidden plant"),
         "no Monday": ("2031-01-06", "2031-01-07", "'first day' must be the date of a Monday"),
         "no date": ("2031-01-06", "soon", "'first day' must be the date of a Monday, got soon"),
         "no yaml": ("name: Kalla", "name: [Kalla", "is not readable as YAML"),
         "code": ("name: Kalla", "name: !!python/object/apply:os.getcwd []", "is not readable as YAML")}


@pytest.mark.parametrize("old,new,say", SWAPS.values(), ids=SWAPS)
def test_5_the_file_is_checked(checkout, old, new, say):
    bad = checkout / "kalla" / f"bad-{abs(hash(new))}.yaml"
    bad.write_text(FILE.replace(old, new))
    assert old in FILE
    with pytest.raises(package.PackageError, match=f"^{bad.name}: .*{re.escape(say)}"):
        package.at(bad)
    bad.unlink()


def test_5_all_at_once_and_nothing_is_run(checkout, tmp_path):
    text = FILE
    for name in ("unknown key", "kind", "not there", "no Monday", "no folder"):
        text = text.replace(*SWAPS[name][:2])
    bad = checkout / "kalla/five.yaml"
    bad.write_text(text)
    with pytest.raises(package.PackageError) as e:
        night(bad, tmp_path / "o", 1)
    assert all(SWAPS[n][2] in str(e.value) for n in ("unknown key", "kind", "not there", "no Monday", "no folder")) and not (tmp_path / "o").exists()
    bad.unlink()


def test_5_a_decision_cannot_be_left_out(checkout):
    (checkout / "kalla/org").mkdir()
    f = checkout / "kalla/org/checks.csv"
    f.write_text("x\n")
    with pytest.raises(package.PackageError, match="'checks': org/checks.csv is there, but the file does not name it"):
        package.at(checkout / "kalla/kalla.yaml")
    shutil.rmtree(f.parent)
    with pytest.raises(package.PackageError, match="nosuch.yaml is missing"):
        package.at(checkout / "nosuch.yaml")


def numbers(x, path=()):
    if isinstance(x, dict):
        return [n for k, v in x.items() for n in numbers(v, (*path, k))]
    return [path] if not isinstance(x, str) else []


def test_6_no_second_truth():
    said = yaml.safe_load(where.HERE.file.read_text())
    assert numbers(said) == [("first day",)]
    assert numbers({**said, "pumps": 24}) == [("first day",), ("pumps",)]
    assert not re.search(r"\d", "".join(k + v for s in ("company side", "hidden side") for k, v in said[s].items()))


def shown(x, seen=None):
    """Every text and path an object leads to."""
    seen = set() if seen is None else seen
    if id(x) in seen:
        return []
    seen.add(id(x))
    if isinstance(x, (str, Path)):
        return [str(x)]
    if isinstance(x, dict):
        return [s for k, v in x.items() for s in (*shown(k, seen), *shown(v, seen))]
    if isinstance(x, (list, tuple, set)):
        return [s for v in x for s in shown(v, seen)]
    return shown(vars(x), seen) if hasattr(x, "__dict__") else []


def leaks(side, pkg):
    marks = [pkg.label(pkg.people), pkg.label(pkg.plant)]
    return [s for s in shown(side) if any(m in s for m in marks)]


def test_7_hidden_stays_hidden(checkout):
    for f in (ROOT, checkout / "kalla/kalla.yaml"):
        pkg = package.at(f)
        assert leaks(pkg.company, pkg) == [] and leaks(company.load(f).side, pkg) == []
        side = package.CompanySide(pkg.name, pkg.root, pkg.first_day, {**pkg.company.tables, "shortcut": pkg.label(pkg.plant) + "/parts.csv"})
        assert len(leaks(side, pkg)) == 1
        side.more = pkg
        assert len(leaks(side, pkg)) > 1


def test_8_own_rules(checkout, tmp_path):
    k = checkout / "kalla/kalla.yaml"
    assert set(changes.RULES) == set(changes.load().weeks) and changes.load(k).weeks == dict.fromkeys(changes.RULES, 1)
    top = tmp_path / "top"
    shutil.copytree(checkout, top)
    before = shape(life(top / "kalla/kalla.yaml", weeks=4))
    f = top / where.RULES
    f.write_text(f.read_text().replace("core-1-ageing,4", "core-1-ageing,3"))
    assert changes.load(top).weeks["core-1-ageing"] == 3 and shape(life(top / "kalla/kalla.yaml", weeks=4)) == before
