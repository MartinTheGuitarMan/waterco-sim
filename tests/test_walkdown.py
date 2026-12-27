import csv
import re
from pathlib import Path

import pytest

from wpc import assets, plant, walkdown

ORG = Path(__file__).resolve().parent.parent / "org"
EXPECTED_TYPES = {"flocculation mixer", "filter", "filter valve", "valve actuator", "clear water tank", "chlorine contact tank",
                  "turbidity analyser", "residual chlorine analyser", "ph analyser", "flow meter", "pressure transmitter",
                  "transformer", "switchgear", "motor control centre", "variable-speed drive", "backup generator",
                  "generator fuel system", "air compressor", "sludge pump", "sampling pump", "station heating",
                  "network valve group"}


def validate_true(rows):
    bad = []
    ids = [r["asset_id"] for r in rows]
    for i in sorted({x for x in ids if ids.count(x) > 1}):
        bad.append(f"duplicate id {i}")
    known = set(ids)
    for r in rows:
        if r["parent_id"] and r["parent_id"] not in known:
            bad.append(f"{r['asset_id']}: missing parent {r['parent_id']}")
        if r["asset_type"] == "network valve group" and not (r["count"].isdigit() and int(r["count"]) >= 2):
            bad.append(f"{r['asset_id']}: a valve group needs a count of at least 2")
        if r["asset_type"] != "network valve group" and r["count"]:
            bad.append(f"{r['asset_id']}: only valve groups carry a count")
    by_unit = {}
    for r in rows:
        if r["level"] == "asset" and r["duty"] in ("duty", "standby"):
            by_unit.setdefault((r["parent_id"], r["asset_type"]), []).append(r["duty"])
    for (u_, t), d in by_unit.items():
        if "standby" in d and "duty" not in d:
            bad.append(f"{u_} {t}: a standby without a duty")
    return bad


def test_starting_list_is_pinned():  # 1
    rows = assets.build()
    committed = list(csv.DictReader(open(ORG / "assets.csv", newline="")))
    assert len(rows) == 61 == len(committed)
    assert [{k: r[k] for k in assets.FIELDS} for r in rows] == committed
    assert [r["installed"] for r in rows if r["asset_id"] in ("WC1-PL-HL-HLP01", "WC1-NW-BS7-RTU01")] == ["1994", "1994"]
    assert sum(r["level"] == "asset" for r in rows) == 44


def test_true_plant_is_sound():  # 2
    t = plant.true_plant()
    assert validate_true(t) == []
    levels = {r["asset_id"]: r["level"] for r in t}
    for r in t:
        if r["parent_id"]:
            assert levels[r["parent_id"]] in ("site", "area", "unit")
    assert all(r["site"] == "WC1" for r in t)


def test_expected_types_present():  # 3
    types = {r["asset_type"] for r in plant.true_plant()}
    assert EXPECTED_TYPES <= types and "uv reactor" not in types  # UV: allowed to be absent


def test_valves_are_groups_with_a_count():  # 4
    t = plant.true_plant()
    groups = [r for r in t if r["asset_type"] == "network valve group"]
    assert len(groups) == 4 and all(int(g["count"]) >= 2 for g in groups) and not any("valve" == r["asset_type"] for r in t)
    c = walkdown.compare()
    assert c["true_weight"] == c["true_assets"] - 4 + sum(int(g["count"]) for g in groups)


def test_counts_add_up():  # 5
    c = walkdown.compare()
    listed = {r["asset_id"] for r in assets.build() if r["level"] == "asset"}
    true = {r["asset_id"] for r in plant.true_plant() if r["level"] == "asset"}
    found = {r["asset_id"] for r in c["found"]}
    assert found == true - listed and {r["asset_id"] for r in c["missing"]} == listed - true
    assert set(c["present"]) == listed & true
    assert len(c["present"]) + len(c["missing"]) == len(listed) and len(c["present"]) + len(c["found"]) == len(true)
    assert {r["asset_id"] for r in c["unknown"]} <= found and all(not r["installed"] for r in c["unknown"])
    txt = walkdown.report(c)
    assert f"| **all** | {len(c['found'])} | {len(c['missing'])} | {len(c['unknown'])} |" in txt


def test_completeness_number_and_planted_gap():  # 6
    c = walkdown.compare()
    assert c["completeness"] == round(100 * c["listed_weight"] / c["true_weight"], 1)
    t = plant.true_plant()
    drop = next(r for r in t if r["asset_id"] == "WC1-PL-CW-CL01")  # remove one found asset: the true total falls by one
    c2 = walkdown.compare(true=[r for r in t if r is not drop])
    assert c2["true_weight"] == c["true_weight"] - 1 and c2["listed_weight"] / c2["true_weight"] > c["listed_weight"] / c["true_weight"]
    assert f"{c['completeness']} %" in walkdown.report(c)


def test_seeded_surprises_appear():  # 7
    c = walkdown.compare()
    by = {r["asset_id"]: r for r in c["found"]}
    assert [r["asset_id"] for r in c["missing"]] == ["WC1-PL-L2-DOS03"]
    assert by["WC1-NW-STORE-SP01"]["status"] == "spare in store"
    assert by["WC1-PL-IN-UPS01"]["note"].startswith("nobody remembers") and not by["WC1-PL-IN-UPS01"]["installed"]
    pi = by["WC1-PL-HL-SBC01"]
    assert pi["status"] == "unapproved" and "Viktor Nyberg" in pi["note"] and "IT/OT" in pi["note"] and pi["unit"] == "high-lift"
    assert "Viktor Nyberg" in (ORG / "characters.md").read_text()


def test_new_assets_start_unclassified():  # 8
    t = plant.true_plant()
    start = {r["asset_id"]: r["criticality"] for r in assets.build()}
    c = walkdown.compare(true=t)
    assert all(r["criticality"] == "" for r in c["found"])
    open_ = set(assets.unclassified(t))
    assert open_ == {r["asset_id"] for r in c["found"]} | {a for a, k in start.items() if "-BP" in a and k == ""}
    assert len(open_) == len(c["found"]) + 8
    for r in t:
        if r["asset_id"] in start:
            assert r["criticality"] == start[r["asset_id"]]
    assert sum(1 for r in t if r["criticality"]) == 35  # 36 classified minus the scrapped dosing pump


def test_deterministic_and_clean():  # 9
    assert walkdown.report() == walkdown.report()
    assert plant.true_plant() == plant.true_plant()
    txt = walkdown.report()
    assert not re.search(r"/Users/|/home/|@[\w-]+\.\w+", txt)


def test_planted_bad_output_is_caught():  # 10
    t = plant.true_plant()
    assert any("duplicate" in p for p in validate_true(t + [dict(t[-1])]))
    assert any("missing parent" in p for p in validate_true(t + [dict(t[-1], asset_id="X1", parent_id="NOPE")]))
    g = next(r for r in t if r["asset_type"] == "network valve group")
    assert any("count" in p for p in validate_true([dict(r, count="") if r is g else r for r in t]))
    listed = assets.build()
    both = [dict(r, count="", status="", note="") for r in listed] + []
    # an asset that is both listed and found (same id twice) is a duplicate
    assert any("duplicate" in p for p in validate_true(both + [dict(both[5])]))
