"""The maintenance log as a page (decisions/log-reader-acceptance.md). Test numbers follow that list."""
import functools
import html
import http.server
import json
import re
import shutil
import subprocess
import threading
from collections import Counter
from pathlib import Path

import pytest

from wpc import changes, company, dashboard, kpi, logpage, nightrun, report, reportspush, worklog

from . import where
from .test_company import firm
from .test_dashboard import make

CAST = worklog.load_cast()
P1, P2, DOSE, ODD = "WC1-NW-BS2-BP01", "WC1-NW-BS2-BP02", "WC1-PL-L1-DOS01", "WC1-NW-BS9-BP09"
PM = "routine PM: inspected, lubricated, checked alignment and vibration; grease"
LOGS = {1: [f"- WO-00001 {P1} (Pelle, 2027-01-05T15:18): PM done; grease", f"- WO-00002 {DOSE} (Linda, 2027-01-06T10:00): {PM}",
            f"- WO-00003 {P1} (Leif, 2027-01-07T09:30): leaking; seal replaced"],
        2: [f"- WO-00005 {P1} (Leif, 2027-01-13T08:00): high vibration & a <b>noise</b>; fixed; none", f"- WO-00006 {P2} (Amir, 2027-01-14T08:00): reported; nothing found"],
        3: [],
        4: [f"- WO-00007 {DOSE} (2027-01-26T08:00): low flow; blocked replaced", f"- WO-00008 {DOSE} (Maria, 2027-01-27T08:00): fixed; zebra kit",
            f"- WO-00009 {ODD} (2027-01-28T08:00): ordered check: does it start, it started, nothing found in the strainer"]}
BY_HAND = {1: (2, 1, 0), 2: (0, 1, 1), 3: (0, 0, 0), 4: (1, 2, 0)}


def weekly(week, lines, count=None):
    return (f"# Shift report, sim week {week}\n\n2027-01-04 to 2027-01-10\n\n## Supply\n- Delivered share of demand: 99.10 %\n\n## Pumps out of service\n- {P2}: tripped 2027-01-09T03:33\n\n"
            f"## Maintenance log, entries written this week: {len(lines) if count is None else count}\n" + "\n".join(lines or ["- none"]) +
            "\n\n## On-call decisions\n- 2027-01-09T03:33, Sara on call, WC1-NW-BS2-BP02: wait for the morning. A standby runs.\n\n## Doc lint\n- no drift found\n")


def site(tmp, logs=LOGS, since=None, extra=None):
    files = {f"reports/weekly/2027-W{w:02d}.md": t if isinstance(t, str) else weekly(w, t) for w, t in logs.items()}
    rep, repo = make(tmp, extra={**files, **(extra or {})})
    if since:
        (repo / "decisions/a.md").write_text("# A\n")
        (repo / where.RULES).write_text(f"name,week,decision\n{report.SIGNED},{since},decisions/a.md\n")
    dashboard.build(rep, repo, tmp / "site")
    return (tmp / "site/log.html").read_text()


def entries(page):
    """[(number, asset, text, the line under it)] as a reader sees them."""
    text = lambda s: html.unescape(re.sub(r"<[^>]+>", "", s))
    return [(re.search(r"WO-\d+", meta)[0], a, text(said), text(meta)) for a, said, meta in
            re.findall(r'<li class="e" data-a="([^"]*)".*?<p class="said">(.*?)</p><p class="meta mono">(.*?)</p>', page, re.S)]


def test_1_all_of_it_once(tmp_path):
    got = entries(site(tmp_path))
    want = [(l.split()[1], l.split()[2], l.split("): ", 1)[1]) for ls in LOGS.values() for l in ls]
    assert [g[:3] for g in got] == want[::-1]   # newest first
    assert "2027-01-13 08:00" in next(g[3] for g in got if g[0] == "WO-00005") and "<b>noise" not in site(tmp_path / "b")


def test_2_only_published_files(tmp_path):
    page = site(tmp_path, extra={"reports/weekly/2027-W01.truth.json": '{"wear": 99.123}', "reports/grapevine/2027-W02.md": "# G\n\n## Amir\n- a loose secret\n", "log.csv": "WO-77777,x\n", "state.json": '{"seed": 11}'})
    assert not any(w in page for w in ("99.123", "loose secret", "77777", "seed"))


def test_3_no_spoilers(tmp_path):
    page = re.sub(r"<style>.*?</style>", "", site(tmp_path), flags=re.S)
    assert not any(w in page.lower() for w in (*dashboard.HIDDEN, "tripped", "on call", "on-call", "wait for the morning", "missing", "gap", "wo-00004"))
    with pytest.raises(ValueError, match="sim week 1: WO-00001 has a word for something hidden"):
        site(tmp_path / "b", {1: [f"- WO-00001 {P1} (2027-01-05T15:18): checked the true wear"]})


def crew():
    return {p for p in company.load().crew}


def test_4_no_names_unless_signed(tmp_path):
    for n, since in enumerate((None, 9)):
        page = site(tmp_path / str(n), since=since)
        assert not [p for p in crew() if re.search(rf"\b{p}\b", page)]
    page = site(tmp_path / "c", since=4)
    assert re.findall(r"signed (\w+)", page) == ["Maria"] and [p for p in crew() if re.search(rf"\b{p}\b", page)] == ["Maria"]
    assert "signed Maria" in next(e[3] for e in entries(page) if e[0] == "WO-00008")


def test_5_never_per_person(tmp_path):
    page = site(tmp_path, since=1)
    assert "signed Leif" in page
    controls = re.search(r'<div id="find".*?</p></div>', page, re.S)[0]
    charts = page[:page.index('id="title"')]
    assert not any(p in controls or p in charts for p in crew()) and "signed" not in logpage.SCRIPT and "who" not in logpage.SCRIPT
    assert "running again" not in page and "repair time" not in page and "MTTR" not in page


def test_6_the_pictures_add_up(tmp_path):
    page = site(tmp_path)
    rows = {w: tuple(map(int, re.findall(r"<td>(\d+)</td>", r))) for w, r in re.findall(r'<tr><th scope="row">(\w+)</th>(.*?)</tr>', page)}
    assert {int(w): r[:3] for w, r in rows.items() if w != "All"} == BY_HAND and all(sum(r[:3]) == r[3] for r in rows.values())
    assert rows["All"] == (3, 4, 1, 8) and len(entries(page)) == 8
    for w, (a, b, c) in BY_HAND.items():
        assert page.count(f"eek {w}: {a} planned work, {b} repairs, {c} nothing found") == 2   # the picture's text and the one shown on the column
    assert re.findall(r'class="mono id">([^<]+)</span>.*?<strong>(\d+)', page) == [(P1, "2"), (DOSE, "2")]


def test_6_the_words_are_the_ones_people_write():
    """Every text the sim can write for a PM, a check and a repair is counted as what it was."""
    import random
    names = {P1: "Station 2 booster pump 1"}
    for t in worklog.KNOW:
        for q in (0.1, 0.5, 0.9):
            for s in range(12):
                e, _ = worklog.human_entry(dict(type=t, asset_id=P1, what="does it start", said="it started"), "x", {"x": dict(log_quality=q)}, random.Random(s), names)
                text = "; ".join(e[k] for k in ("symptom", "cause", "fix", "spares") if e[k])
                assert logpage.kind(text) == {"pm": logpage.PLANNED, "check": logpage.NOTHING, logpage.checks.JOB: logpage.PLANNED}.get(t, logpage.REPAIR), text


CHROME = next((c for c in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", shutil.which("google-chrome"), shutil.which("chromium")) if c and Path(c).exists()), None)
browser = pytest.mark.skipif(CHROME is None, reason="no Chrome here")


def drive(tmp, script, width, hash_=""):
    """Run a script against the page in a frame of this width; it returns what the reader would see."""
    top = tmp / "site"
    (top / "drive.html").write_text(f"""<body><iframe id=f style="width:{width}px;height:800px;border:0"></iframe><pre id=out></pre><script>
f.onload=function(){{ var w=f.contentWindow,d=w.document,$=function(i){{return d.getElementById(i)}};
 var set=function(i,v){{$(i).value=v;$(i).dispatchEvent(new w.Event(i=='pump'?'change':'input'))}};
 var shown=function(){{return [].filter.call(d.querySelectorAll('.e'),function(e){{return e.offsetParent!==null}}).map(function(e){{return e.querySelector('.meta').textContent.slice(0,8)}})}};
 var r; try {{ r=(function(){{ {script} }})() }} catch(e) {{ r={{error:String(e)}} }} out.textContent='<<'+JSON.stringify(r)+'>>' }};
f.src='log.html{hash_}'</script></body>""")
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(type("Q", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None}), directory=str(top)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        out = subprocess.run([CHROME, "--headless", "--hide-scrollbars", "--disable-gpu", "--no-first-run", f"--user-data-dir={tmp / 'chrome'}", f"--window-size={max(500, width)},900", "--virtual-time-budget=4000", "--dump-dom",
                              f"http://127.0.0.1:{srv.server_port}/drive.html"], capture_output=True, text=True, timeout=60).stdout
    finally:
        srv.shutdown()
    return json.loads(html.unescape(re.search(r'id="out">&lt;&lt;(.*?)&gt;&gt;</pre>', out, re.S)[1]))


@browser
@pytest.mark.parametrize("width", (390, 1280))
def test_7_search(tmp_path, width):
    site(tmp_path)
    r = drive(tmp_path, f"""var r={{all:shown().length,wide:[d.documentElement.scrollWidth,d.documentElement.clientWidth]}};
      set('pump','{P1}');r.pump=shown();r.title=$('title').textContent;r.hash=w.location.hash;$('clear').click();r.clear=shown().length+w.location.hash;
      set('station',[].find.call($('station').options,function(o){{return /2/.test(o.text)}}).value);r.station=shown();$('clear').click();
      set('from','2027-01-07');set('to','2027-01-14');r.dates=shown();$('clear').click();
      set('q','ZEBRA');r.word=shown();r.said=$('hits').textContent;set('q','noise vibration');r.words=shown();set('q','walrus');r.none=shown();r.say=$('hits').textContent;
      r.controls=[].every.call(d.querySelectorAll('input,select,button'),function(e){{return e.offsetHeight>=44}});return r""", width)
    assert r["all"] == 8 and r["wide"][0] <= r["wide"][1] == width
    assert r["pump"] == ["WO-00005", "WO-00003", "WO-00001"] and "History: " in r["title"] and r["hash"] == f"#{P1}" and r["clear"] == "8"
    assert r["station"] == ["WO-00006", "WO-00005", "WO-00003", "WO-00001"] and r["dates"] == ["WO-00006", "WO-00005", "WO-00003"]
    assert r["word"] == ["WO-00008"] and r["said"] == "1 entry" and r["words"] == ["WO-00005"] and r["none"] == [] and "No entry matches" in r["say"] and r["controls"]


@browser
def test_7_an_address_for_each_pump(tmp_path):
    site(tmp_path)
    assert drive(tmp_path, "return [shown(),$('pump').value]", 390, f"#{DOSE}") == [["WO-00008", "WO-00007", "WO-00002"], DOSE]
    assert drive(tmp_path, "return shown().length", 390, "#nosuch") == 8


def test_8_without_javascript(tmp_path):
    page = re.sub(r"<script>.*?</script>", "", site(tmp_path), flags=re.S)
    assert len(entries(page)) == 8 and 'id="find" role="search" hidden' in page and "<svg" in page and not re.search(r'<li class="e"[^>]*hidden', page)
    assert all(page.count(f' id="{a}"') == 1 for a in (P1, P2, DOSE, ODD))
    front = (tmp_path / "site/index.html").read_text()
    assert "<script" not in front and 'href="log.html"' in front
    rep, repo = make(tmp_path / "b")
    dashboard.build(rep, repo, tmp_path / "b/site")   # no weekly report yet
    assert "log.html" not in (tmp_path / "b/site/index.html").read_text() and not (tmp_path / "b/site/log.html").exists()


def test_9_read_only(tmp_path):
    page = site(tmp_path)
    assert not re.search(r"<form|fetch\(|XMLHttp|import\(|sendBeacon|WebSocket|<link|@import|url\((?!#)|\ssrc=|innerHTML|Storage", page)
    assert set(re.findall(r'href="(?!#|assets\.html#)([^"]+)"', page)) == {"index.html", dashboard.REPO_URL}
    assert not any(rx.search(page) for _, rx in reportspush.LEAKS)


def test_10_accessible(tmp_path):
    page = site(tmp_path)
    ids = re.findall(r'<(?:input|select|button) id="(\w+)"', page)
    assert len(ids) == 6 and all(f'<label for="{i}">' in page for i in ids) and page.count("<h1") == 1 and 'lang="en"' in page
    assert all('aria-hidden="true"' in s or ('role="img"' in s and "aria-label=" in s) for s in re.findall(r"<svg[^>]*>", page))
    T = dashboard.TOK
    assert all(dashboard.contrast(T[a], T[b]) >= 4.5 for a in ("text", "strong", "muted", "water") for b in ("panel", "ground"))
    assert all(dashboard.contrast(c, T["panel"]) >= 3 for c in logpage.COLOUR.values()) and all(f'fill="url(#p{n})"' in page for n in range(3))
    inks = set(re.findall(r"[^-]color:(#\w{6})", page)) | set(re.findall(r"text(?:\.cap)?\{fill:(#\w{6})", page))
    assert inks <= {T[k] for k in ("text", "strong", "muted", "water")}


@browser
def test_11_a_year(tmp_path):
    said = ["PM done; grease", PM, "low flow and high differential pressure on station 4 booster pump 1; cleaned the suction strainer and flushed the line; none"]
    logs = {w: [f"- WO-{(w - 1) * 20 + i:05d} {(P1, P2, DOSE)[i % 3]} (2027-{(w - 1) // 5 + 1:02d}-{i + 1:02d}T08:00): {said[i % 3]}" for i in range(20)] for w in range(1, 51)}
    page = site(tmp_path, logs)
    assert len(entries(page)) == 1000 and len(page.encode()) < 1e6
    r = drive(tmp_path, """var n=w.performance.getEntriesByType('navigation')[0],t=w.performance.now();set('q','strainer');d.body.offsetHeight;var s=w.performance.now()-t;
      return {ready:n.domContentLoadedEventEnd-n.responseStart,search:s,hits:shown().length,wide:[d.documentElement.scrollWidth,d.documentElement.clientWidth]}""", 390)
    assert r["hits"] == 300 and r["ready"] < 1000 and r["search"] < 100 and r["wide"][0] <= r["wide"][1], r


@pytest.mark.parametrize("logs,say", [
    ({1: [f"- WO-00001 {P1}: PM done"]}, "2027-W01.md: cannot read this line of the log"), ({1: ["a note somebody left"]}, "2027-W01.md: cannot read"),
    ({1: LOGS[1], 2: [LOGS[1][0]]}, "2027-W02.md: WO-00001 is in 2027-W01.md too"), ({1: weekly(1, LOGS[1], 4)}, "2027-W01.md: says 4 log entries and has 3"), ({1: weekly(1, [], 2)}, "says 2 log entries and has 0"),
    ({1: "# Shift report, sim week 1\n\nnothing\n"}, "2027-W01.md: no sim week, or no maintenance log"), ({1: LOGS[1], 2: weekly(1, [])}, "2027-W02.md: sim week 1 is there twice"),
    ({1: [f"- WO-00001 {P1} (2027-01-05T15:18): see /" + "Users/x"]}, "2027-W01.md: refused, contains a home path"),
    ({1: [f"- WO-00001 {P1} (2027-01-05T15:18, corrects WO-00009): seal"]}, "2027-W01.md: WO-00001 corrects WO-00009, which is not in the log")])
def test_12_unreadable_input_is_not_hidden(tmp_path, logs, say):
    with pytest.raises(ValueError, match=re.escape(say)):
        site(tmp_path, logs)
    assert not (tmp_path / "site").exists()


def test_corrections_and_copilot_have_a_place(tmp_path):
    page = site(tmp_path, {1: LOGS[1], 2: [f"- WO-00004 {P1} (2027-01-12T08:00, corrects WO-00003): it was the gasket", f"- WO-00005 {P2} (2027-01-12T09:00, written by Copilot): leaking; seal"]})
    under = re.search(r'WO-00003 .*?<ul class="under">(.*?)</ul>', page, re.S)[1]
    assert "it was the gasket" in under and "corrects WO-00003" in under and "seal replaced" in page and page.count("written by Copilot") == 1
    assert len(entries(page)) == 5 and "week 2: 0 planned work, 1 repairs" in page   # the correction is no new repair


def signers(tmp, say):
    root = firm(tmp, add=say)
    f = root / where.RULES
    f.write_text(re.sub(r",\d+,", ",1,", f.read_text()))
    return root


def test_13_the_report_follows(tmp_path):
    weeks, texts = 5, {}
    for name, say, rule in (("old", "", False), ("none", "", True), ("two", "signs their log entries,Leif; Linda,3,\nsigns their log entries,nobody,5,\n", True)):
        root = signers(tmp_path / name, say)
        if not rule:
            f = root / where.RULES
            f.write_text(f.read_text().replace(f"{report.SIGNED},1,", f"{report.SIGNED},50,"))
        for n in range(weeks):
            assert nightrun.run_night(root, tmp_path / name / "o", f"n{n}", free=lambda: 0.9, cast=CAST)["ran"]
        texts[name] = [p.read_text() for p in sorted((tmp_path / name / "o/reports/weekly").glob("*.md"))]
    names = lambda text: re.findall(r"^- WO-\d+ \S+ \((\w+), ", text, re.M)
    bare = lambda text: re.sub(r"^(- WO-\d+ \S+ \()\w+, ", r"\1", text, flags=re.M)
    assert all(names(t) for t in texts["old"]) and not any(names(t) for t in texts["none"])
    assert [bare(t) for t in texts["old"]] == texts["none"] == [bare(t) for t in texts["two"]]
    for w, (old, two) in enumerate(zip(texts["old"], texts["two"]), 1):
        assert names(two) == [p for p in names(old) if w in (3, 4) and p in ("Leif", "Linda")]
    assert any(names(t) for t in texts["two"])


@pytest.mark.parametrize("say,why", [("signs their log entries,Bertil,3,\n", "Bertil signs in week 3 but is not at work"), ("signs their log entries,,3,\n", "must be names")])
def test_13_a_wrong_name_is_refused(tmp_path, say, why):
    with pytest.raises(company.CompanyError, match=why):
        company.load(firm(tmp_path, add=say))


def test_14_finished_weeks_stay():
    assert changes.load().weeks[report.SIGNED] >= 9
