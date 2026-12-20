import copy
from pathlib import Path

from wpc import assets

ORG = Path(__file__).resolve().parent.parent / "org"


def test_register_is_valid():
    assert assets.validate(assets.build()) == []


def test_counts():
    rows = assets.build()
    plant = [r for r in rows if r["area"] == "plant" and r["level"] == "asset"]
    assert len([r for r in plant if r["asset_type"] == "raw water pump"]) == 3
    assert len([r for r in plant if r["asset_type"] == "high-lift pump"]) == 4
    assert 15 <= len([r for r in plant if r["rotating"] == "yes"]) <= 20
    assert len([r for r in rows if r["level"] == "site"]) == 1


def test_dropdown_is_exactly_the_assets_once():
    rows = assets.build()
    d = assets.dropdown(rows)
    assert len(d) == len(set(d))
    assert set(d) == {r["asset_id"] for r in rows if r["level"] == "asset"}


def test_deterministic_and_committed_files_match(tmp_path):
    assets.write(tmp_path)
    for name in ("assets.csv", "asset-dropdown.txt"):
        assert (tmp_path / name).read_text() == (ORG / name).read_text()


def test_planted_bad_registers_are_caught():
    rows = assets.build()
    dup = copy.deepcopy(rows) + [copy.deepcopy(rows[-1])]
    assert any("duplicate" in p for p in assets.validate(dup))
    orphan = copy.deepcopy(rows)
    orphan[5]["parent_id"] = "NOPE"
    assert any("missing parent" in p for p in assets.validate(orphan))
    broken = copy.deepcopy(rows)
    for r in broken:
        if r["asset_type"] == "raw water pump":
            r["duty"] = "duty"
    assert any("N+1" in p for p in assets.validate(broken))
    nostandby = copy.deepcopy(rows)
    for r in nostandby:
        if r["asset_id"].startswith("WC1-NW-BS1-BP"):
            r["duty"] = "duty"
    assert any("BS1" in p for p in assets.validate(nostandby))
