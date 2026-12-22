import json
import shutil
from pathlib import Path

import pytest

from wpc import incidents

ROOT = Path(__file__).resolve().parent.parent


def repo(tmp_path):
    (tmp_path / "docs").mkdir(parents=True)
    shutil.copy(ROOT / "JOURNAL.md", tmp_path / "JOURNAL.md")
    shutil.copy(ROOT / "docs" / "chronicle.md", tmp_path / "docs" / "chronicle.md")
    return tmp_path


def test_one_per_kind_and_night(tmp_path):
    assert incidents.record(tmp_path, "memory_skip", "2026-12-21", 1) is True
    assert incidents.record(tmp_path, "memory_skip", "2026-12-21", 1) is False
    assert incidents.record(tmp_path, "memory_skip", "2026-12-22", 1) is True
    assert incidents.record(tmp_path, "copilot_down", "2026-12-21", 1, 4) is True
    assert len((tmp_path / "incidents.jsonl").read_text().splitlines()) == 3


def test_both_logs_and_idempotent(tmp_path):
    r = repo(tmp_path / "r")
    incidents.record(tmp_path, "copilot_down", "2026-12-21", 1, 3)
    incidents.record(tmp_path, "memory_skip", "2026-12-22", 2)
    old_chron = (r / "docs" / "chronicle.md").read_text()
    assert incidents.apply(r, tmp_path / "incidents.jsonl") == 2
    j, c = (r / "JOURNAL.md").read_text(), (r / "docs" / "chronicle.md").read_text()
    assert "sim incident, copilot down" in j and "Count: 3" in j and "not a result" in j
    assert c.count("*(sim incident)*") == old_chron.count("*(sim incident)*") + 2 and c.index("2026-12-21 *(sim incident)*") > 0
    assert c.index("*(sim incident)*") < c.index("## 2026-12-20 — Founding")  # above older entries
    assert c.startswith(old_chron.split("\n## ")[0])  # header kept
    assert incidents.apply(r, tmp_path / "incidents.jsonl") == 0
    assert (r / "JOURNAL.md").read_text() == j and (r / "docs" / "chronicle.md").read_text() == c


def test_unknown_kind_and_no_paths(tmp_path):
    with pytest.raises(ValueError):
        incidents.record(tmp_path, "gremlins", "n", 1)
    (tmp_path / "bad.jsonl").write_text(json.dumps(dict(id="x:1", kind="gremlins", night="n", sim_week=0, count=None)) + "\n")
    with pytest.raises(ValueError):
        incidents.apply(repo(tmp_path / "r"), tmp_path / "bad.jsonl")
    r = repo(tmp_path / "r2")
    incidents.record(tmp_path / "o", "night_error", "2026-12-23", 3)
    incidents.apply(r, tmp_path / "o" / "incidents.jsonl")
    assert "/Users/" not in (r / "JOURNAL.md").read_text() and "/Users/" not in (r / "docs" / "chronicle.md").read_text()


def test_no_incidents_no_change(tmp_path):
    r = repo(tmp_path)
    before = ((r / "JOURNAL.md").read_bytes(), (r / "docs" / "chronicle.md").read_bytes())
    assert incidents.apply(r, tmp_path / "missing.jsonl") == 0
    assert ((r / "JOURNAL.md").read_bytes(), (r / "docs" / "chronicle.md").read_bytes()) == before


def test_morning_script_applies_incidents():
    text = (ROOT / "scripts" / "morning.sh").read_text()
    assert "wpc.incidents apply" in text and text.index("wpc.incidents apply") < text.index("status.update_readme")
