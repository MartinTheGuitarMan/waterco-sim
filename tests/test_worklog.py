import copy
import random
import statistics
from pathlib import Path

from wpc import company, assets, plant, world, worklog

ORG = Path(__file__).resolve().parent.parent / "org"
DROP = (ORG / "asset-dropdown.txt").read_text().split()
CAST = worklog.load_cast()
NAMES = plant.load().names


def many(author, n=600, copilot=None, accept_all=False, cast=CAST, seed=1):
    rng = random.Random(seed)
    rows, sides = [], []
    for i in range(n):
        ev = dict(type=rng.choice(worklog.TYPES), asset_id="WC1-PL-HL-HLP01", onset_h=100.0 + i, work_h=200.0 + 5 * i, idx=i)
        r, s = worklog.write_entry(ev, author, cast, rng, NAMES, copilot, accept_all, i, None)
        s["onset_h"] = ev["onset_h"]
        rows.append(r)
        sides.append(s)
    return rows, sides


def sim_log(seed=3, copilot=None, **kw):
    res = world.run(seed=seed, hours=24 * 120, step_min=60, record_every=24)
    return res, *worklog.build_log(res, CAST, seed, copilot, **kw)


def test_cast_comes_from_the_file():
    assert CAST["Maria"]["log_quality"] == 0.95 and CAST["Pelle"]["log_delay"] == 0.9 and CAST["Jocke"]["ai_trust"] == 0.2


def test_fields_dropdown_and_links_to_faults():
    res, rows, sides = sim_log()
    assert rows and worklog.validate_log(rows, DROP) == []
    assert all(set(r) - {"_onset_h"} == set(company.LOG_COLUMNS) for r in rows)
    assert worklog.validate_timing(sides) == []
    corr = [s for s in sides if s["kind"] == "corrective"]
    repaired = [e for e in res.truth if e["repair_h"] is not None and e["repair_h"] <= res.t[-1]]
    assert len(corr) == len(repaired)
    for s in corr:
        e = res.truth[s["event_idx"]]
        assert e["asset_id"] and s["true_cause"] == e["type"] and s["work_h"] > e["onset_h"]


def test_seeded():
    _, a, sa = sim_log(seed=3)
    _, b, sb = sim_log(seed=3)
    _, c, _ = sim_log(seed=4)
    assert a == b and sa == sb and a != c


def test_quality_follows_the_cast():
    mar, _ = many("Maria")
    lei, _ = many("Leif")
    assert worklog.completeness(mar) - worklog.completeness(lei) >= 0.3
    size = lambda rows: statistics.median(len(r["symptom"] + r["cause"] + r["fix"]) for r in rows)
    assert size(lei) <= size(mar) / 2


def test_delay_follows_the_cast():
    _, pelle = many("Pelle")
    _, sara = many("Sara")
    d = lambda sides: statistics.median(s["logged_h"] - s["work_h"] for s in sides)
    assert d(pelle) >= 24 and d(sara) <= 6


def test_copilot_raises_completeness():
    base, _ = many("Leif")
    helped, _ = many("Leif", copilot=worklog.Copilot(0.0, 5), accept_all=True)
    assert worklog.completeness(helped) - worklog.completeness(base) >= 0.3


def test_creativity_is_measurable():
    for rate in (0.0, 0.3):
        _, sides = many("Leif", n=900, copilot=worklog.Copilot(rate, 11), accept_all=True)
        prop = [s for s in sides if s["cause_proposed"]]
        assert len(prop) >= 200
        share = sum(s["invented"] for s in prop) / len(prop)
        assert abs(share - rate) <= 0.1, (rate, share)
        if rate == 0.0:
            assert share == 0.0


def test_trust_is_respected():
    def acc(a):
        _, sides = many(a, n=900, copilot=worklog.Copilot(0.1, 2))
        off = [s for s in sides if s["offered"]]
        assert len(off) >= 40
        return sum(s["accepted"] for s in off) / len(off)
    assert acc("Viktor") >= 0.7 and acc("Maria") <= 0.2


def test_changing_the_cast_file_changes_behaviour(tmp_path):
    f = tmp_path / "c.md"
    f.write_text(company.load().side.path("who they are").read_text().replace("log_quality 0.3 (writes", "log_quality 0.99 (writes"))
    cast = worklog.load_cast(f)
    assert cast["Leif"]["log_quality"] == 0.99
    base, _ = many("Leif")
    changed, _ = many("Leif", cast=cast)
    assert worklog.completeness(changed) - worklog.completeness(base) >= 0.2


def test_validators_catch_planted_bad_logs():
    _, rows, sides = sim_log()
    bad = copy.deepcopy(rows)
    bad[0]["asset_id"] = "WC1-XX-NOPE"
    assert any("dropdown" in p for p in worklog.validate_log(bad, DROP))
    empty = copy.deepcopy(rows)
    for k in worklog.CONTENT:
        empty[1][k] = ""
    assert any("empty" in p for p in worklog.validate_log(empty, DROP))
    seventh = copy.deepcopy(rows)
    seventh[2]["extra"] = "x"
    assert any("extra" in p for p in worklog.validate_log(seventh, DROP))
    early = copy.deepcopy(sides)
    c = next(s for s in early if s["kind"] == "corrective")
    c["work_h"] = c["onset_h"] - 1
    assert any("not after" in p for p in worklog.validate_timing(early))
