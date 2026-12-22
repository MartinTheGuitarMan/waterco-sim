"""The level pilot (docs/success-criteria-pilot-levels.md, section 8). Test numbers follow that list."""
import copy
import re
from pathlib import Path

import numpy as np
import pytest

from wpc import attribute, frontend, night, pilot, pilotscore, pilotsim, pilotverdict, reference, sim, worklog

SRC = Path(pilot.__file__).parent
COND = sim.CONDITIONS.index((0.20, 3))
VERSIONS = [(w, k) for w in ("company", "lab") for k in ("worn", "healthy")]


@pytest.fixture(scope="module")
def runs():
    return pilotsim.simulate(41, COND)


def test_1_without_company_and_repair_it_is_the_study_simulator():
    old, twin = sim.simulate(21, 2)
    new = pilotsim.simulate(21, 2, days=sim.DAYS, repair=False)
    for a, b in ((old, new["lab", "worn"]), (twin, new["lab", "healthy"])):
        assert a["levels_sha256"] == b["levels_sha256"] and a["runs"] == b["runs"]


def test_2_balance_determinism_and_twins(runs):
    again = pilotsim.simulate(41, COND)
    for v in VERSIONS:
        assert runs[v]["balance"] < sim.BALANCE_LIMIT and runs[v]["levels_sha256"] == again[v]["levels_sha256"]
    for w in ("company", "lab"):
        a, b = runs[w, "worn"], runs[w, "healthy"]
        n = int(a["wear"]["first"]["onset_day"] * 1440)
        assert np.array_equal(a["reservoir"][:n], b["reservoir"][:n], equal_nan=True) and not np.array_equal(a["reservoir"], b["reservoir"], equal_nan=True)
    assert runs["company", "worn"]["wear"] == runs["lab", "worn"]["wear"] and runs["company", "worn"]["plant"] == runs["lab", "worn"]["plant"]


@pytest.mark.parametrize("second", (0, 1))
def test_3_repair_resets_to_the_residual_and_second_wear_starts_on_time(second):
    w = {"first": {"pump": 0, "onset_day": 10.0}, "repair_day": 40.0, "residual": 0.02, "second": {"pump": second, "onset_day": 70.0},
         "final": 0.2, "ramp_days": 3}
    n = 100 * 8640
    d = pilotsim.wear_rows(w, n)
    at = lambda pump, day: d[pump, int(day * 8640)]
    assert at(0, 9.9) == 0 and at(0, 39.9) == pytest.approx(0.2) and at(0, 40.1) == at(0, 69.9) == 0.02
    base = 0.02 if second == 0 else 0.0
    assert at(second, 69.9) == base and at(second, 71.5) == pytest.approx(base + (0.2 - base) / 2, abs=1e-3) and at(second, 99) == pytest.approx(0.2)
    assert at(1, 39) == 0


def test_3_the_worn_pump_really_loses_flow_and_gets_it_back(runs):
    r = runs["lab", "worn"]
    w = r["wear"]
    loss = lambda a, b: np.mean([x["flow_loss"] for x in r["runs"] if x["pump"] == w["first"]["pump"] and a <= x["start_s"] / 86400 < b])
    assert loss(w["first"]["onset_day"] + 4, w["repair_day"] - 1) > 0.1 and loss(w["repair_day"] + 1, w["second"]["onset_day"]) < 0.03


def test_4_link_loss_blanks_both_levels_and_nothing_else(monkeypatch, runs):
    r = runs["company", "worn"]
    mask = np.zeros(len(r["reservoir"]), bool)
    for o in r["link"]:
        mask[o["start_min"]:o["start_min"] + o["minutes"]] = True
        assert 30 <= o["minutes"] <= 1440
    assert mask.any() and np.isnan(r["reservoir"][mask]).all() and np.isnan(r["source"][mask]).all()
    monkeypatch.setattr(pilotsim, "draw_link", lambda rng, days: [])
    open_ = pilotsim.simulate(41, COND)["company", "worn"]
    for tank in ("reservoir", "source"):
        assert np.array_equal(r[tank][~mask], open_[tank][~mask], equal_nan=True) and np.array_equal(r[tank + "_true"], open_[tank + "_true"])
    assert runs["lab", "worn"]["link"] == []


def test_5_arm_l_is_study_1bs_code():
    r, _ = sim.simulate(21, 4)
    runs_, labels = pilot.read_levels(r["reservoir"], r["source"], r["plant"].area_reservoir, r["plant"].area_source)
    old_runs = frontend.analyse(r["reservoir"], r["source"], r["plant"].area_reservoir, r["plant"].area_source)
    old_labels = attribute.attribute(old_runs)
    series = reference.deficits(old_runs, old_labels, reference.build(old_runs, old_labels, "light"))
    episodes = reference.alarms(series, 0.05, 5)
    got = pilot.arm_l(runs_, labels)
    assert episodes and repr(got["episodes"]) == repr(episodes) and repr(got["series"]) == repr(series)


def test_6_arm_r_restarts_when_logged_and_ignores_routine_pm(runs):
    r = runs["company", "worn"]
    rs, labels = pilot.read_levels(r["reservoir"], r["source"], r["plant"].area_reservoir, r["plant"].area_source)
    pm = {"fix": worklog.KNOW["pm"]["fix"], "time_min": 50_000}
    assert repr(pilot.arm_r(rs, labels, [pm])["episodes"]) == repr(pilot.arm_l(rs, labels)["episodes"])
    at = 100_000
    out = pilot.arm_r(rs, labels, [pm, {"fix": pilotsim.WEAR_FIX, "time_min": at}])
    assert [s["from_min"] for s in out["segments"]] == [0, at]
    assert not [m for _, m, _ in out["series"] if at <= m < at + 14 * 1440] and [m for _, m, _ in out["series"] if m > at + 21 * 1440]
    log = pilotsim.draw_log(np.random.default_rng(3), 140, r["wear"], worklog.load_cast())
    assert log["repair"]["time_min"] > r["wear"]["repair_day"] * 1440   # dated when written, after the work


def fake(swap_from: float, days=60):
    """Matched runs, four a day, two pumps in turn; the labels are the other way round from a day on."""
    out = []
    for i in range(days * 4):
        t, pump = i * 360, i % 2
        d = {"start_min": t, "stop_min": t + 120}
        out.append((d, {"start_s": t * 60, "stop_s": (t + 120) * 60, "pump": pump}, pump ^ (t / 1440 >= swap_from)))
    return out


def test_7_a_planted_slip_is_counted_and_makes_the_right_pump_wrong():
    pairs, link = fake(30), [{"start_min": 30 * 1440 - 200, "minutes": 190}, {"start_min": 45 * 1440, "minutes": 60}]
    pumps = pilotscore.label_map(pairs)
    assert pumps == {0: 0, 1: 1}
    assert pilotscore.slips(pairs, pumps, link) == {"outages": 2, "judged": 2, "slips": 1}
    wear = {"first": {"pump": 0, "onset_day": 35.0}, "repair_day": 65.0, "second": {"pump": 1, "onset_day": 90.0}}
    ref = {0: {"end_day": 14}, 1: {"end_day": 14}}
    arm = lambda lab: {"segments": [{"from_min": 0, "to_min": None, "reference": ref}], "series": [],
                       "episodes": [{"label": lab, "start_min": 40 * 1440, "stop_min": 41 * 1440}]}
    ok, wrong = pilotscore.judge(arm(0), pumps, wear, 120), pilotscore.judge(arm(1), pumps, wear, 120)
    assert ok["first"]["detected"] and ok["first"]["first_right"] and ok["false"] == 0 and ok["first"]["lead"] == 25
    assert not wrong["first"]["detected"] and wrong["first"]["first_right"] is False and wrong["first"]["station"] and wrong["false"] == 1


def test_stale_alarm_and_alarm_open_at_the_second_onset():
    wear = {"first": {"pump": 0, "onset_day": 30.0}, "repair_day": 60.0, "second": {"pump": 0, "onset_day": 90.0}}
    seg = [{"from_min": 0, "to_min": None, "reference": {0: {"end_day": 14}, 1: {"end_day": 14}}}]
    series = [(0, day * 1440, 0.1) for day in range(20, 120)]
    run = lambda stop: pilotscore.judge({"segments": seg, "series": series, "episodes": [{"label": 0, "start_min": 35 * 1440, "stop_min": stop * 1440}]},
                                        {0: 0, 1: 1}, wear, 120)
    assert run(61)["false"] == 0 and not run(61)["stale"]
    assert run(100)["false"] == 1 and run(100)["stale"] and not run(100)["second"]["detected"]
    two = [{**seg[0], "to_min": 61 * 1440}, {**seg[0], "from_min": 61 * 1440}]   # arm R started over a day after the repair
    r = pilotscore.judge({"segments": two, "series": [x for x in series if x[1] < 61 * 1440],
                          "episodes": [{"label": 0, "start_min": 35 * 1440, "stop_min": 60 * 1440}]}, {0: 0, 1: 1}, wear, 120)
    assert r["false"] == 0 and not r["stale"]


def test_8_the_analysis_imports_neither_simulator_nor_truth():
    seen, todo = set(), ["pilot"]
    while todo:
        name = todo.pop()
        if name in seen:
            continue
        seen.add(name)
        text = (SRC / f"{name}.py").read_text()
        for m in re.finditer(r"^\s*from (?:wpc|\.) import (.+)$", text, re.M):
            todo += [x.strip() for x in m.group(1).split(",")]
    assert "frontend" in seen and not seen & {"sim", "pilotsim", "world", "pilotscore", "score", "armscore"}
    assert "truth" not in re.sub(r'""".*?"""', "", (SRC / "pilot.py").read_text(), flags=re.S)


def test_9_locked_seeds_are_refused_without_the_flag(tmp_path):
    line = "pilot-401 401 wpc.pilotscore"
    with pytest.raises(night.QueueError, match="locked"):
        night.parse_queue(line)
    assert night.parse_queue(line, allow_locked=True)[0].seed == 401 and night.parse_queue("p 41 wpc.pilotscore")[0].seed == 41
    for seed in ("401", "430", "77"):
        with pytest.raises(SystemExit):
            pilotscore.main(["--seed", seed, "--out", str(tmp_path / "x")])
    assert not (tmp_path / "x").exists()


def rows(company=None, lab=None, n=10):
    """Perfect rows for every condition; `company` and `lab` change what a run's first and second wear look like."""
    good = {"detected": True, "delay": 3.0, "station": True, "station_delay": 3.0, "first_right": True, "lead": 30.0, "station_lead": 30.0}
    out = []
    for seed in range(n):
        for d, ramp in sim.CONDITIONS:
            for where, change in (("company", company or {}), ("lab", lab or {})):
                arm = {"months": 8.0, "false": change.get("false", 0), "references": 2, "stale": False,
                       "first": {**good, **change.get("first", {})}, "second": {**good, **change.get("second", {})}}
                base = {"seed": seed, "d": d, "ramp": ramp, "where": where, "slips": {"outages": 1, "judged": 1, "slips": 0}, "link_hours": float(seed),
                        "redraws": 0, "front_end": {"true": 9, "detected": 9, "matched": 9, "right": 9, "flow_error": 0.01}}
                out.append({**base, "kind": "worn", "arms": {"L": arm, "R": copy.deepcopy(arm)}})
                h = {k: arm[k] for k in ("months", "false", "references")}
                out.append({**base, "kind": "healthy", "arms": {"L": h, "R": h}})
    return out


MISS = {"detected": False, "delay": None, "lead": None}
WRONG = {"first_right": False}
NONE = {**MISS, "station": False, "station_delay": None, "first_right": None}


@pytest.mark.parametrize("company,lab,word", [
    ({}, {}, "holds"),
    ({"second": MISS}, {}, "until repair"),
    ({"first": WRONG}, {}, "not the pump"),
    ({"first": {**MISS, **WRONG}}, {}, "not the pump"),
    ({"first": NONE}, {}, "does not hold"),
    ({"false": 5}, {}, "does not hold"),
    ({"false": 5}, {"first": WRONG}, "not decided"),
    ({"first": {"delay": 20.0, "station_delay": 20.0}}, {}, "not shown"),
])
def test_verdict_words(company, lab, word):
    r = rows(company, lab)
    v = pilotverdict.decide(r)
    assert v["word"] == word
    text = pilotverdict.report(v, r, smoke=False)
    assert pilotverdict.WORDS[word] in text and "not a verdict" in pilotverdict.report(v, r, smoke=True)


def test_log_helps_rule():
    r = rows({"second": MISS})
    for x in r:
        if x["kind"] == "worn":
            x["arms"]["R"]["second"]["detected"] = True
    assert pilotverdict.decide(r)["p4"] == "supported"
    for x in r:
        x["arms"]["R"]["false"] = 1
    assert pilotverdict.decide(r)["p4"] == "inconclusive"
    r = rows()
    for x in r:
        if x["kind"] == "worn":
            x["arms"]["R"]["second"]["detected"] = False
    assert pilotverdict.decide(r)["p4"] == "falsified"
