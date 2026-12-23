import hashlib
from datetime import timedelta
from pathlib import Path

from wpc import company, report, world, worklog

CAST = worklog.load_cast()
PUMP = "WC1-PL-HL-HLP01"

ROOT = Path(__file__).resolve().parent.parent


def run3(seed=2, **kw):
    res = world.run(seed=seed, hours=24 * 21, step_min=60, **kw)
    rows, sides = worklog.build_log(res, CAST, seed)
    return res, rows, sides


def text_for(res, rows, sides, week, tmp_path, **kw):
    path, f = report.write_weekly(res, rows, sides, week, tmp_path / "weekly", tmp_path, **kw)
    return path.read_text(), f


def test_deterministic_and_week_window(tmp_path):
    res, rows, sides = run3()
    a, f = text_for(res, rows, sides, 1, tmp_path)
    b, _ = text_for(res, rows, sides, 1, tmp_path)
    assert a == b
    inweek = [r for r, s in zip(rows, sides) if 168 <= s["logged_h"] < 336]
    assert len(f["logged"]) == len(inweek) == report.parse(a)["listed"]
    for r, s in zip(rows, sides):
        if not 168 <= s["logged_h"] < 336:
            assert r["entry_id"] not in a


def test_numbers_match_the_run_and_tampering_is_rejected(tmp_path):
    res, rows, sides = run3()
    text, f = text_for(res, rows, sides, 0, tmp_path)
    assert report.verify(text, f) == []
    bad = text.replace("Delivered share of demand: ", "Delivered share of demand: 1")
    assert report.verify(bad, f)
    bad2 = text.replace("Lowest storage level: ", "Lowest storage level: 9")
    assert report.verify(bad2, f)


def test_trips_are_listed_and_hidden_faults_are_not(tmp_path):
    for sd in range(1, 80):
        res = world.run(seed=sd, hours=24 * 60, step_min=60)
        trips = [e for e in res.truth if e["fail_h"] is not None and e["fail_h"] < 24 * 56]
        if trips:
            break
    rows, sides = worklog.build_log(res, CAST, sd)
    for w in range(8):
        text, f = text_for(res, rows, sides, w, tmp_path)
        want = [e for e in res.truth if e["fail_h"] is not None and 168 * w <= e["fail_h"] < 168 * (w + 1)]
        assert len(f["trips"]) == len(want)
        for e in want:
            assert e["asset_id"] in text
    # a run whose only fault is a non-tripping seal on one pump that is never repaired or logged
    for sd in range(1, 300):
        res = world.run(seed=sd, hours=24 * 21, step_min=60, reactive_repair=False, fault_assets={PUMP})
        if res.truth and res.truth[0]["type"] == "seal" and res.truth[0]["onset_h"] < 24 * 6:
            break
    else:
        raise AssertionError("no seed")
    rows, sides = worklog.build_log(res, CAST, sd)
    onset = res.truth[0]["onset_h"]
    for w in range(3):
        text, _ = text_for(res, rows, sides, w, tmp_path)
        if not any(r["asset_id"] == PUMP for r in rows):
            assert PUMP not in text and "seal" not in text.lower()
        assert (res.start + timedelta(hours=onset)).isoformat(timespec="minutes") not in text
        assert "onset" not in text.lower()


def test_reminders(tmp_path):
    assert report.reminders(1, 0, 0, False) == []
    assert report.reminders(2, 0, 0, False) == [report.T3[0]]
    assert report.reminders(4, 3, 0, False) == [report.T4[0]]
    assert report.reminders(1, 0, 0, True) == [report.T3[0]]
    steps = [report.reminders(9, 0, 9, False, skipped3=k)[0] for k in range(6)]
    assert len(set(steps[:4])) == 4 and steps[4] == steps[5] == steps[3]
    (tmp_path / "org").mkdir()
    for f in (company.FACTS_FILE, company.CREW_FILE, company.SPARES_FILE):
        (tmp_path / f).write_text((ROOT / f).read_text().replace("tier 3 meetings,2,", "tier 3 meetings,5,"))
    assert report.reminders(2, 0, 0, False, co=company.load(tmp_path)) == []


def test_inbox_flag_and_config_in_the_report(tmp_path):
    res, rows, sides = run3()
    (tmp_path / "inbox").mkdir()
    (tmp_path / "inbox" / "x.md").write_text("# Pump 2 stop\nAbove mandate: yes\n")
    text, _ = text_for(res, rows, sides, 0, tmp_path)
    assert report.T3[0] in text
    (tmp_path / "inbox" / "x.md").write_text("# Pump 2 stop\n")
    text, _ = text_for(res, rows, sides, 0, tmp_path)
    assert "Tier 3" not in text


def digest(root):
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(root).rglob("*.md"))}


def test_lint_flags_and_changes_nothing(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "README.md").write_text("<!-- status:start -->\nchapter 2 and more\n<!-- status:end -->\n[ok](docs/a.md) [dead](docs/gone.md)\n")
    (tmp_path / "docs" / "a.md").write_text("[up](../README.md) [web](https://example.org)\n")
    before = digest(tmp_path)
    bad = report.lint_docs(tmp_path, 1)
    assert any("dead link docs/gone.md" in x for x in bad) and any("chapter 2" in x for x in bad)
    assert not any("a.md" in x and "dead" in x for x in bad)
    assert digest(tmp_path) == before


def test_real_repo_status_block_matches_chapter():
    root = Path(__file__).resolve().parent.parent
    assert not [x for x in report.lint_docs(root, 1) if "status block" in x]


def test_source_does_not_mention_the_informal_channel():
    assert "grape" not in Path(report.__file__).read_text().lower()


def test_walkdown_line_while_it_runs(tmp_path):  # 8 (amendment 2026-12-22)
    assert report.walkdown_note(0, tmp_path) is None
    assert report.walkdown_note(1, tmp_path) == report.walkdown_note(2, tmp_path) == "Asset walkdown under way, report in week 3."
    assert "outstanding" in report.walkdown_note(3, tmp_path)
    res = world.run(seed=1, hours=24 * 14, step_min=60, record_every=1)
    path, _ = report.write_weekly(res, [], [], 1, tmp_path / "out", tmp_path)
    assert "\nAsset walkdown under way, report in week 3.\n" in path.read_text()
    (tmp_path / "reports").mkdir()
    (tmp_path / "reports/walkdown-2027-01-18.md").write_text("# Asset walkdown report\n")
    assert report.walkdown_note(2, tmp_path) is None
