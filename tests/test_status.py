import json
import shutil
from pathlib import Path

import pytest

from wpc import report, status

REAL = Path(__file__).resolve().parent.parent


def tree(tmp_path, readme):
    for d in ("org", "decisions", "inbox"):
        (tmp_path / d).mkdir()
    shutil.copy(REAL / "org" / "maturity.json", tmp_path / "org" / "maturity.json")
    for n in ("2026-12-18-a-thing.md", "2026-12-19-b-thing.md", "2026-12-20-c-thing.md", "2026-12-20-d-thing.md"):
        (tmp_path / "decisions" / n).write_text("x")
    (tmp_path / "inbox" / ".gitkeep").write_text("")
    (tmp_path / "inbox" / "one.md").write_text("x")
    (tmp_path / "README.md").write_text(readme)
    return tmp_path


GOOD = "# T\nintro [link](decisions/2026-12-20-c-thing.md)\n<!-- status:start -->\nold\n<!-- status:end -->\nafter text\n"


def test_only_the_block_changes_and_it_is_idempotent(tmp_path):
    tree(tmp_path, GOOD)
    status.update_readme(tmp_path, 3)
    a = (tmp_path / "README.md").read_text()
    assert a.startswith("# T\nintro [link](decisions/2026-12-20-c-thing.md)\n<!-- status:start -->")
    assert a.endswith("<!-- status:end -->\nafter text\n")
    status.update_readme(tmp_path, 3)
    assert (tmp_path / "README.md").read_text() == a


@pytest.mark.parametrize("bad", ["no markers\n", "<!-- status:start -->\n<!-- status:start -->\n<!-- status:end -->\n",
                                 "<!-- status:end -->\n<!-- status:start -->\n"])
def test_bad_markers_are_refused_and_nothing_is_written(tmp_path, bad):
    tree(tmp_path, bad)
    with pytest.raises(ValueError):
        status.update_readme(tmp_path, 1)
    assert (tmp_path / "README.md").read_text() == bad


def test_block_matches_its_sources(tmp_path):
    tree(tmp_path, GOOD)
    text = status.update_readme(tmp_path, 7)
    m = json.loads((tmp_path / "org" / "maturity.json").read_text())
    assert f"chapter {m['chapter']}" in text and "sim week 7" in text
    for d in status.DIMS:
        assert f"{d} {m[d]}" in text
    assert "d-thing" in text and "c-thing" in text and "b-thing" in text and "a-thing" not in text
    assert "1 item in" in text
    assert report.lint_docs(tmp_path, m["chapter"]) == []


def test_not_started(tmp_path):
    tree(tmp_path, GOOD)
    assert "simulation not started yet" in status.update_readme(tmp_path, None)


def test_real_readme_differs_only_between_markers(tmp_path):
    before = (REAL / "README.md").read_text()
    new = status.update_readme(REAL, None, write=False)
    a, b = before.index(status.START), before.index(status.END)
    assert new[:a + len(status.START)] == before[:a + len(status.START)]
    assert new[new.index(status.END):] == before[b:]


def test_built_so_far_lists_the_check_reports(tmp_path):
    tree(tmp_path, GOOD)
    (tmp_path / "reports").mkdir()
    (tmp_path / "reports" / "a-check.md").write_text("# Alpha check, step 1 (2026-12-20)\ntext\n")
    t = status.update_readme(tmp_path, None)
    assert "[Alpha check, step 1](reports/a-check.md)" in t
    (tmp_path / "reports" / "b-check.md").write_text("# Beta check\n")
    assert "[Beta check](reports/b-check.md)" in status.update_readme(tmp_path, None)
    (tmp_path / "reports" / "b-check.md").unlink()
    t = status.update_readme(tmp_path, None)
    assert "Beta" not in t and "Alpha" in t
    assert report.lint_docs(tmp_path, 1) == []
