import json
from pathlib import Path

import pytest

from wpc import grapevine, plant, world, worklog

CAST = worklog.load_cast()
SRC = Path(grapevine.__file__).parent


def year(seed=2, hours=24 * 364):
    res = world.run(seed=seed, hours=hours, step_min=60, record_every=24)
    rows, sides = worklog.build_log(res, CAST, seed)
    return res, sides


def test_cast_includes_operators():
    assert {"Erik", "Nadia", "Kent", "Sara", "Pelle"} <= set(CAST)


def test_deterministic_and_files_agree(tmp_path):
    res, sides = year()
    a, la = grapevine.write_week(res, sides, CAST, 10, 2, tmp_path / "a")
    b, lb = grapevine.write_week(res, sides, CAST, 10, 2, tmp_path / "b")
    assert a.read_text() == b.read_text() and la == lb
    truth = json.loads(Path(str(a)[:-3] + ".truth.json").read_text())
    assert len(truth) == sum(1 for l in a.read_text().splitlines() if l.startswith("- "))
    assert all(t["label"] in ("true", "ahead", "false") for t in truth)


def test_noticed_lines_are_active_in_domain():
    res, sides = year()
    for w in range(52):
        faults, lo, hi = grapevine.active(res, w)
        names = plant.load().names
        for l in grapevine.week_lines(res, sides, CAST, w, 2):
            if " noticed " in l["text"]:
                cand = [e for e in faults if e["asset_id"] == l["asset_id"] and grapevine.in_domain(l["person"], e, res.company, lo)]
                assert cand, (w, l)


def test_not_yet_logged_lines_match_the_jobs():
    res, sides = year()
    pelle = maria = 0
    for w in range(52):
        lo, hi = 168.0 * w, 168.0 * (w + 1)
        lines = grapevine.week_lines(res, sides, CAST, w, 2)
        for person in CAST:
            want = sum(1 for s in sides if s["author"] == person and lo <= s["work_h"] < hi and s["logged_h"] >= hi)
            got = sum(1 for l in lines if l["person"] == person and "not logged it yet" in l["text"])
            assert got == want, (w, person)
            pelle += person == "Pelle" and got
            maria += person == "Maria" and got
    assert pelle > maria


def test_false_rumour_share_and_content():
    n = f = 0
    for sd in (1, 2, 3):
        res, sides = year(seed=sd)
        for w in range(52):
            faults, lo, hi = grapevine.active(res, w)
            for l in grapevine.week_lines(res, sides, CAST, w, sd):
                if " heard " in l["text"]:
                    n += 1
                    if l["label"] == "false":
                        f += 1
                        assert l["asset_id"] not in {e["asset_id"] for e in faults}
    assert n >= 200 and abs(f / n - 0.2) <= 0.1, (n, f / n)


def test_ahead_and_attentiveness():
    ahead = 0
    got = {"Maria": 0, "Leif": 0}
    for sd in (1, 2, 3):
        res, sides = year(seed=sd)
        for w in range(52):
            for l in grapevine.week_lines(res, sides, CAST, w, sd):
                ahead += l["label"] == "ahead"
                if l["person"] in got and " noticed " in l["text"]:
                    got[l["person"]] += 1
    assert ahead >= 1
    # Maria (0.95) and Leif (0.3) cover different domains, so compare like with like: same domain, operators
    ops = {"Nadia": 0, "Kent": 0}
    for sd in (1, 2, 3):
        res, sides = year(seed=sd)
        for w in range(52):
            for l in grapevine.week_lines(res, sides, CAST, w, sd):
                if l["person"] in ops and " noticed " in l["text"]:
                    ops[l["person"]] += 1
    assert ops["Nadia"] > ops["Kent"]  # observation_quality 0.9 against 0.6


def test_the_guard():
    with pytest.raises(PermissionError):
        grapevine.read_grapevine("whatever.md")
    for f in SRC.glob("*.py"):
        if f.name not in ("grapevine.py", "nightrun.py"):
            assert "grapevine" not in f.read_text().lower(), f.name
    night = (SRC / "nightrun.py").read_text()
    assert "read_grapevine" not in night and "truth.json" not in night and "read_text" not in night.split("grapevine.write_week")[1].split("\n")[0]
