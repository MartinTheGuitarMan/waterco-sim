import pytest
import copy
from pathlib import Path

from wpc import assets

ORG = Path(__file__).resolve().parent.parent / "org"


def validate(rows):
    """WaterCo's own rules for its plant. The code only asks for a list that can be used (assets.problems)."""
    bad = []
    ids = [r["asset_id"] for r in rows]
    for i in sorted({x for x in ids if ids.count(x) > 1}):
        bad.append(f"duplicate id {i}")
    known = set(ids)
    for r in rows:
        if r["parent_id"] and r["parent_id"] not in known:
            bad.append(f"{r['asset_id']}: missing parent {r['parent_id']}")
    plant = [r for r in rows if r["area"] == "plant" and r["level"] == "asset"]
    rot = [r for r in plant if r["rotating"] == "yes"]
    if len([r for r in rows if r["level"] == "site"]) != 1:
        bad.append("need exactly one site")
    if len([r for r in rows if r["unit"].startswith("line ")]) and \
            len({r["unit"] for r in plant if r["unit"].startswith("line ")}) != 2:
        bad.append("plant needs 2 treatment lines")
    rwp = [r for r in plant if r["asset_type"] == "raw water pump"]
    if len(rwp) != 3 or [r["duty"] for r in rwp].count("standby") != 1:
        bad.append("raw water pumps must be 3 with N+1")
    if len([r for r in plant if r["asset_type"] == "high-lift pump"]) != 4:
        bad.append("need 4 high-lift pumps")
    for ln in ("line 1", "line 2"):
        types = {r["asset_type"] for r in plant if r["unit"] == ln}
        for t in ("backwash pump", "blower", "dosing pump"):
            if t not in types:
                bad.append(f"{ln} lacks {t}")
    if not 15 <= len(rot) <= 20:
        bad.append(f"{len(rot)} critical rotating plant assets, need 15 to 20")
    stations = [r for r in rows if r["level"] == "unit" and r["unit"].startswith("booster station")]
    if not 6 <= len(stations) <= 8:
        bad.append(f"{len(stations)} booster stations, need 6 to 8")
    for st in stations:
        pumps = [r for r in rows if r["parent_id"] == st["asset_id"] and r["asset_type"] == "booster pump"]
        duties = [p["duty"] for p in pumps]
        if not 2 <= len(pumps) <= 3 or "standby" not in duties or "duty" not in duties:
            bad.append(f"{st['asset_id']}: needs 2 or 3 pumps with duty and standby")
    storage = [r for r in rows if r["level"] == "unit" and r["unit"].split(" ")[0] in ("reservoir", "water")]
    if not 2 <= len(storage) <= 3:
        bad.append(f"{len(storage)} reservoirs or towers, need 2 or 3")
    return bad


def test_register_is_valid():
    assert validate(assets.build()) == []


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
    assert any("duplicate" in p for p in validate(dup))
    orphan = copy.deepcopy(rows)
    orphan[5]["parent_id"] = "NOPE"
    assert any("missing parent" in p for p in validate(orphan))
    broken = copy.deepcopy(rows)
    for r in broken:
        if r["asset_type"] == "raw water pump":
            r["duty"] = "duty"
    assert any("N+1" in p for p in validate(broken))
    nostandby = copy.deepcopy(rows)
    for r in nostandby:
        if r["asset_id"].startswith("WC1-NW-BS1-BP"):
            r["duty"] = "duty"
    assert any("BS1" in p for p in validate(nostandby))


def test_criticality_follows_the_ruling():
    rows = assets.build()
    want = {"dosing pump": "A", "telemetry unit": "A", "raw water pump": "B", "high-lift pump": "B",
            "backwash pump": "C", "blower": "C"}
    for r in rows:
        if r["level"] != "asset":
            assert r["criticality"] == ""
        elif r["asset_type"] in want:
            assert r["criticality"] == want[r["asset_type"]], r["asset_id"]
        elif r["asset_type"] == "level transmitter":
            assert r["criticality"] == "A", r["asset_id"]  # workshop 2026-12-21
        else:
            three = r["asset_id"].split("-")[2] in ("BS1", "BS4", "BS7")
            assert r["asset_type"] == "booster pump" and r["criticality"] == ("B" if three else ""), r["asset_id"]
    by = {r["asset_id"]: r for r in rows}
    assert [by[a]["installed"] for a in ("WC1-PL-HL-HLP01", "WC1-PL-HL-HLP03", "WC1-NW-BS7-RTU01")] == ["1994", "1999", "1994"]


def _table(tmp_path, rows):
    p = tmp_path / "c.csv"
    p.write_text("scope,class,source\n" + "".join(f"{s},{c},{src}\n" for s, c, src in rows))
    return p


SEED_ROWS = [(l.split(",")[0], l.split(",")[1], l.split(",")[2]) for l in
             ((assets.package.ROOT / assets.CRITICALITY).read_text().strip().splitlines()[1:])]


def test_table_gives_the_committed_register():
    import csv, io
    rows = assets.build()
    committed = list(csv.DictReader(open((assets.package.ROOT / assets.CRITICALITY).parent / "assets.csv", newline="")))
    assert [(r["asset_id"], r["criticality"]) for r in rows] == [(r["asset_id"], r["criticality"]) for r in committed]


def test_specificity(tmp_path):
    t = _table(tmp_path, SEED_ROWS + [("booster pump", "C", "x"), ("booster pump@BS2", "B", "x"), ("WC1-NW-BS2-BP02", "A", "x")])
    got = {r["asset_id"]: r["criticality"] for r in assets.build(t) if r["asset_type"] == "booster pump"}
    assert got["WC1-NW-BS2-BP02"] == "A" and got["WC1-NW-BS2-BP01"] == "B" and got["WC1-NW-BS3-BP01"] == "C" and got["WC1-NW-BS1-BP01"] == "B"


def test_chats_case(tmp_path):
    t = _table(tmp_path, SEED_ROWS + [("booster pump@BS2", "B", "x")])
    base = {r["asset_id"] for r in assets.build() if not r["criticality"]}
    rows = assets.build(t)
    newly = {r["asset_id"] for r in rows if r["criticality"]} - {r["asset_id"] for r in assets.build() if r["criticality"]}
    assert newly == {a for a in base if a.startswith("WC1-NW-BS2-BP")} and len(newly) == 2


@pytest.mark.parametrize("rows,msg", [([("blower", "D", "x")], "class must be"), ([("blower", "A", "")], "source is empty"),
                                      ([("blower", "A", "x"), ("blower", "B", "x")], "duplicate"),
                                      ([("blowr", "A", "x")], "matches no asset")])
def test_mistakes_are_caught(tmp_path, rows, msg):
    with pytest.raises(ValueError, match=msg):
        assets.build(_table(tmp_path, rows))


def test_open_list():
    o = assets.unclassified(assets.build())
    assert len(o) == 8 and all("-BP" in a for a in o)  # booster pumps at BS2, BS3, BS5, BS6 await action 3
    assert {a.split("-")[2] for a in o} == {"BS2", "BS3", "BS5", "BS6"}
