import re
import shutil
from pathlib import Path

import pytest

from wpc import dashboard

REPO = Path(__file__).resolve().parent.parent


def kpi(week, mttr="n/a", cost="8,250.0", truth="2,925.0"):
    return (f"# KPIs, sim week {week}\n\n| KPI | From the truth | From the log |\n|---|---|---|\n"
            f"| MTBF, fleet (hours) | n/a | n/a |\n| MTTR (hours) | n/a | {mttr} |\n"
            f"| Labour cost (SEK) | {truth} | 7,800.0 |\n| Maintenance cost, total (SEK) | 3,375.0 | {cost} |\n")


GRAPE = ("# Grapevine, sim week 1\n\nGround truth is behind this. Not for detection arms or agents.\n\n## Amir\n"
         "- Amir noticed station 3 booster pump 2 is leaking\n- Amir heard the coffee machine is haunted [shareable]\n")


def make(tmp, weeks=(1,), grape=GRAPE, chron=None, extra=None):
    rep, repo = tmp / "rep", tmp / "repo"
    (rep / "reports/kpi").mkdir(parents=True)
    (rep / "reports/grapevine").mkdir(parents=True)
    (rep / "status.md").write_text(f"**Status:** chapter 1 (baseline) · sim week {max(weeks) if weeks else 1} · maturity: x\n")
    for w in weeks:
        (rep / f"reports/kpi/2027-W{w:02d}.md").write_text(kpi(w, mttr=str(2.0 + w), cost=str(1000 * w + 234.5)))
    (rep / "reports/grapevine/2027-W01.md").write_text(grape)
    for d in ("org", "docs", "decisions"):
        (repo / d).mkdir(parents=True)
    for f in ("org/assets.csv", "org/maturity.json", "org/characters.md"):
        shutil.copy(REPO / f, repo / f)
    (repo / "docs/chronicle.md").write_text(chron or "# C\n\n## 2026-12-20 — Founding\nThe board adopts it.\n")
    (repo / "decisions/2026-12-21-a.md").write_text("# 2026-12-21 — A decision\n\nbody\n")
    for name, txt in (extra or {}).items():
        (rep / name).parent.mkdir(parents=True, exist_ok=True)
        (rep / name).write_text(txt)
    return rep, repo


def page(tmp, **kw):
    rep, repo = make(tmp, **kw)
    dashboard.build(rep, repo, tmp / "site")
    return (tmp / "site/index.html").read_text()


def test_only_listed_files_are_read(tmp_path):  # 1
    rep, repo = make(tmp_path, extra={"reports/grapevine/2027-W01.truth.json": '{"wear": 99.123}', "data/series.csv": "t,v\n1,777.5\n",
                                      "locked/seed-101.md": "locked 424242"})
    m = dashboard.build_model(rep, repo)
    assert not any("truth" in u or "series" in u or "seed-101" in u for u in m["used"])
    out = dashboard.render(m)
    assert "99.123" not in out and "777.5" not in out and "424242" not in out


def test_no_invented_numbers(tmp_path):  # 2
    a = page(tmp_path / "a", weeks=(1,))
    b = page(tmp_path / "b", weeks=(1, 2))
    assert a != b and "1,234" in a and "2,234" in b
    (tmp_path / "c").mkdir()
    rep = tmp_path / "c" / "rep"; rep.mkdir()
    m = dashboard.build_model(rep, make(tmp_path / "d")[1])
    empty = dashboard.render(m)
    assert "no data yet" in empty and "NO DATA YET" in empty
    body = re.sub(r"<style>.*?</style>|<svg.*?</svg>|\d{4}-\d{2}-\d{2}|2020|class=\"[^\"]*\"|viewBox=\"[^\"]*\"|style=\"[^\"]*\"|Now \d+ assets in A.*?classified|\d+ assets in the register", "", empty, flags=re.S)
    assert not re.search(r"\d{2,}", re.sub(r"https?://\S+", "", body.replace("Chapter 1", "").replace("chapter 2", "").replace("v0", "")))


def test_kpi_cards_use_the_log_and_sparklines_need_four_weeks(tmp_path):  # 3
    p = page(tmp_path / "a", weeks=(1,))
    assert "2,925" not in p and "7,800" not in p and "3,375" not in p  # the truth column and unrelated cells
    assert "no data yet" in p and "<polyline" not in p
    q = page(tmp_path / "b", weeks=(1, 2, 3, 4))
    assert "<polyline" in q and re.search(r'aria-label="Maintenance cost by week: week 1: 1,234[^"]*week 4: 4,234', q)


def test_no_spoilers(tmp_path):  # 4
    p = page(tmp_path / "a")
    assert "Ground truth is behind this" not in p and "leaking" not in p
    assert "coffee machine is haunted" in p and "Amir, " in p
    q = page(tmp_path / "b", grape=GRAPE.replace(" [shareable]", ""))
    assert "No quote has been cleared" in q and "haunted" not in q
    r = page(tmp_path / "c", chron="# C\n\n## 2026-12-20 — Founding\nOk.\n\n## 2026-12-22 — Leak\nTrue wear of pump 2 is 40 %. Morale is low.\n")
    assert "True wear" not in r and "Morale" not in r and "Founding" in r
    low = p.lower()
    for w in dashboard.HIDDEN:
        assert w not in low.replace("hidden states stay hidden", "").replace("simulated ground truth", "")


def test_plant_map_nodes_and_classes(tmp_path):  # 5
    p = page(tmp_path)
    for name in ["Intake", "Line 1", "Line 2", "High-lift hall", "Reservoir 1", "Reservoir 2", "Water tower 3"] + [f"Station BS{i}" for i in range(1, 8)]:
        assert f">{name}</text>" in p
    assert len(re.findall(r">(class [ABC]|pending)", p)) >= 14
    assert p.count('stroke-dasharray="5 4"') == 4  # BS2, BS3, BS5, BS6 pending (single-standby stations)
    import csv
    rows = [r for r in csv.DictReader(open(REPO / "org/assets.csv")) if r["level"] == "asset"]
    n = {c: sum(r["criticality"] == c for r in rows) for c in "ABC"}
    pend = sum(not r["criticality"] for r in rows)
    assert f"{n['A']} assets in A, {n['B']} in B, {n['C']} in C and {pend} not yet classified" in p


def test_maturity_radar(tmp_path):  # 6
    p = page(tmp_path)
    assert re.search(r'<svg[^>]*role="img"[^>]*aria-label="Smart Maintenance maturity[^"]*Data-driven decisions 1, Human capital 2, Internal integration 1, External integration 1', p)
    assert "Bokrantz et al. (2020)" in p


def test_chronicle_and_decisions(tmp_path):  # 7
    chron = "# C\n\n## 2026-12-20 — Founding\nFirst.\n\n## 2027-01-10 — Later\nSecond.\n"
    rep, repo = make(tmp_path, chron=chron)
    (repo / "decisions/2026-12-22-b.md").write_text("# 2026-12-22: B decision\n")
    p = (dashboard.build(rep, repo, tmp_path / "s") and (tmp_path / "s/index.html").read_text())
    assert p.index("Later") < p.index("Founding") and p.index("B decision") < p.index("A decision")


def test_accessibility_and_phone(tmp_path):  # 8
    p = page(tmp_path)
    assert p.count("<h1") == 1 and '<html lang="en"' in p and 'name="viewport"' in p
    for svg in re.findall(r"<svg[^>]*>", p):
        assert 'role="img"' in svg and "aria-label=" in svg, svg
    assert "prefers-reduced-motion:reduce" in p and "flex-wrap:wrap" in p and "auto-fit" in p and "<script" not in p
    for fg, bg in dashboard.PAIRS:
        assert dashboard.contrast(dashboard.TOK[fg], dashboard.TOK[bg]) >= 4.5, (fg, bg)


def test_clean_and_deterministic(tmp_path):  # 9
    a, b = page(tmp_path / "a"), page(tmp_path / "b")
    assert a == b
    assert "MOCK-UP" not in a and "/Users/" not in a and not re.search(r"[\w.]+@[\w-]+\.\w+", a)
    urls = set(re.findall(r"""(?:href|src)=["'](https?://[^"']+)""", a))
    assert all(u.startswith(dashboard.REPO_URL) for u in urls) and not re.search(r"url\(|@import|<link", a)


def test_planted_bad_input_is_refused(tmp_path):  # 10
    with pytest.raises(ValueError, match="chronicle.md.*home path"):
        page(tmp_path / "a", chron="# C\n\n## 2026-12-20 — X\nSee /" + "Users/" + "someone/x.\n")
    with pytest.raises(ValueError, match="email"):
        page(tmp_path / "b", chron="# C\n\n## 2026-12-20 — X\nWrite to a.b@" + "example.com\n")
    rep, repo = make(tmp_path / "c")
    (repo / "decisions/2026-12-22-bad.md").write_text("# 2026-12-22 — Look in /" + "Users/" + "x\n")
    with pytest.raises(ValueError, match="heading"):
        dashboard.build(rep, repo, tmp_path / "c" / "s")


def test_company_and_sim_are_kept_apart(tmp_path):  # 11 (amendment 1)
    chron = ("# C\n\n## 2026-12-20 — Founding\nThe board adopts it.\n\n"
             "## 2027-01-12 — Historian restarted *(sim incident)*\nThe server room lost power.\n")
    rep, repo = make(tmp_path, chron=chron)
    (repo / "decisions/2026-12-22-b.md").write_text('# 2026-12-22: Thing, what "done" means (set before the code)\n')
    (repo / "decisions/2026-12-23-c.md").write_text("# 2026-12-23 — Listed sim decision\n")
    (repo / "decisions/sim-layer.txt").write_text("# comment\n2026-12-23-c.md\n")
    dashboard.build(rep, repo, tmp_path / "s")
    p = (tmp_path / "s/index.html").read_text()
    company, sim = p.split("Behind the matrix")[0], p.split("Behind the matrix")[1]
    assert "Founding" in company and "A decision" in company and "Historian restarted" not in company
    assert "what &quot;done&quot; means" not in company and "Listed sim decision" not in company
    assert "Historian restarted" in sim and "Listed sim decision" in sim and "what &quot;done&quot; means" in sim and "A decision" not in sim


def test_long_lists_fold_into_show_more(tmp_path):  # amendment 1: five shown, the rest inside a native <details>, no JavaScript
    rep, repo = make(tmp_path)
    for i in range(15):
        (repo / f"decisions/2026-12-{10 + i:02d}-s{i}.md").write_text(f'# 2026-12-{10 + i:02d}: S{i}, what "done" means (set before the code)\n')
        (repo / f"decisions/2026-11-{10 + i:02d}-c{i}.md").write_text(f"# 2026-11-{10 + i:02d} — C{i}\n")
    dashboard.build(rep, repo, tmp_path / "s")
    p = (tmp_path / "s/index.html").read_text()
    assert p.count("<details>") == 2 and "Show 10 more" in p and "Show 11 more" in p  # company: 16 (15 + A decision), sim: 15
    assert "<script" not in p
    company, sim = p.split("Behind the matrix")
    assert "C0" in company and "S0" in sim and "S14" in sim  # nothing is cut, only folded


def test_walkdown_line(tmp_path):  # 13 (amendment 3)
    import csv
    from wpc import walkdown
    total = sum(r["level"] == "asset" for r in csv.DictReader(open(REPO / "org/assets.csv")))
    c = walkdown.compare()
    after, pct = str(c["true_weight"]), f"{c['completeness']} %"

    def at(week, reported=False):
        d = tmp_path / f"w{week}{reported}"
        rep, repo = make(d, weeks=(week,))
        if reported:
            (repo / "reports").mkdir(exist_ok=True)
            (repo / "reports/walkdown-x.md").write_text("# Asset walkdown report\n")
        dashboard.build(rep, repo, d / "s")
        return (d / "s/index.html").read_text()
    for w, phrase in ((1, "A walkdown is planned for sim week 2"), (2, "walkdown in progress (sim week 2)"),
                         (3, "walkdown in progress (sim week 3)")):
        p = at(w)
        assert f"{total} assets in the register." in p and phrase in p
        assert after not in p.split("Classes:")[0].split("The plant, by criticality")[1] and pct not in p
    p3 = at(3, reported=True)
    assert f"{total} assets in the register before the walkdown, {after} items after" in p3 and pct in p3


def test_cards_show_the_log_as_written_not_the_copilot_arm():  # 14 (amendment 4)
    two = ("# KPIs\n\n## Log as written\n\n| KPI | From the log |\n|---|---|\n| Maintenance cost, total (SEK) | 15,900.0 |\n\n"
           "## With the local Copilot\n\n| KPI | From the log |\n|---|---|\n| Maintenance cost, total (SEK) | 21,650.0 |\n")
    assert dashboard.parse_kpi(two) == {"Maintenance cost, total (SEK)": 15900.0}


def test_mttr_card_says_why_it_has_no_number(tmp_path):  # 15 (amendment 4)
    rep, repo = make(tmp_path)
    (rep / "reports/kpi/2027-W01.md").write_text(kpi(1, mttr="not measurable from the log yet (one time field)"))
    dashboard.build(rep, repo, tmp_path / "s")
    card = (tmp_path / "s/index.html").read_text().split(">MTTR</p>")[1].split('<div class="card">')[0]
    assert "not measurable from the log yet" in card and "no failures" not in card
