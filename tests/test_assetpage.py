"""The asset list as a page (decisions/asset-list-page-acceptance.md). Test numbers follow that list."""
import csv
import functools
import html
import http.server
import inspect
import json
import re
import subprocess
import threading
from collections import Counter

import pytest

from wpc import assetpage, dashboard, register

from . import where
from .test_dashboard import REPO, make
from .test_logpage import CHROME, DOSE, LOGS, P1, browser, crew, weekly

OLD, NEW, GONE = "WC1-PL-IN-RWP01", "WC1-PL-IN-RWP09", "WC1-PL-IN-RWP03"
LINES = [f"{NEW},add,WC1-PL-IN,raw water pump,Raw water pump 9,standby,B,yes,none,10,decisions/d.md",
         f"{OLD},change,,,,,A,,1999,10,decisions/d.md", f"{GONE},remove,,,,,,,,10,decisions/d.md"]


def site(tmp, logs=LOGS, week=None, lines=(), assets=None, extra=None, status=True):
    files = {f"reports/weekly/2027-W{w:02d}.md": weekly(w, t) for w, t in logs.items()}
    rep, repo = make(tmp, extra={**files, **(extra or {})})
    (repo / "decisions/d.md").write_text("# D\n")
    if week:
        (rep / "status.md").write_text(f"**Status:** chapter 1 (baseline) · sim week {week} · maturity: x\n")
    if not status:
        (rep / "status.md").unlink()
    if assets:
        (repo / where.ASSETS).write_text(assets)
    if lines:
        (repo / where.REGISTER).write_text("\n".join([",".join(register.HEADER), *lines]) + "\n")
    dashboard.build(rep, repo, tmp / "site")
    return repo


def read(tmp, name=assetpage.PAGE):
    return (tmp / "site" / name).read_text()


def shown(page):
    """{id: (name, class, {label: value}, the rest)} as a reader sees the lines."""
    out, text = {}, lambda s: html.unescape(re.sub(r"<[^>]+>", "", s))
    for i, body in re.findall(r'<li class="as" id="([^"]*)"[^>]*>(.*?)</p></li>', page, re.S):
        assert i not in out
        cells = {k: html.unescape(v) for k, v in re.findall(r"<dt>(.*?)</dt> <dd>(.*?)</dd>", body)}
        out[i] = (text(re.search(r"<strong>(.*?)</strong>", body)[1]), re.search(r'class="cls[^"]*">([^<]*)<', body)[1], cells, body)
    return out


def listed_at(repo, week):
    with open(repo / where.ASSETS, newline="") as f:
        start = list(csv.DictReader(f))
    entries = {}
    if (repo / where.REGISTER).is_file():
        with open(repo / where.REGISTER, newline="") as f:
            for r in csv.DictReader(f):
                entries.setdefault(r["asset_id"], {})[int(r["from_week"])] = r
    return register.at(start, entries, week)


def check_all(page, rows):
    got = shown(page.split('<span class="gname">Taken off the list')[0])
    want = {i: r for i, r in rows.items() if r["level"] == "asset"}
    assert set(got) == set(want)
    for i, r in want.items():
        name, cls, cells, _ = got[i]
        assert (name, cls) == (r["name"], f"class {r['criticality']}" if r["criticality"] else "not classified yet")
        assert cells == {"Type": r["asset_type"], "Place": rows[r["parent_id"]]["name"], "Duty or standby": r["duty"],
                         "Year installed": r["installed"] or "year not known", "Rotating machine": r["rotating"]}


def test_1_all_of_it_once(tmp_path):
    repo = site(tmp_path, week=10, lines=LINES)
    check_all(read(tmp_path), listed_at(repo, 10))
    # the company's real list and register
    real = (REPO / where.REGISTER).read_text().splitlines()[1:]
    repo = site(tmp_path / "b", week=10)
    for d in {r.rsplit(",", 1)[1] for r in real}:
        (repo / d).write_text("# D\n")
    (repo / where.REGISTER).write_text((REPO / where.REGISTER).read_text())
    dashboard.build(tmp_path / "b/rep", repo, tmp_path / "b/site")
    check_all(read(tmp_path / "b"), listed_at(repo, 10))


def test_2_the_right_week(tmp_path):
    for week in (9, 10, 11):
        site(tmp_path / str(week), week=week, lines=LINES)
        page = read(tmp_path / str(week))
        got, on = shown(page), week >= 10
        assert (NEW in got) == on and (got[OLD][2]["Year installed"] == "1999") == on
        assert ("Taken off the list" in page) == on and ("decisions/d.md" in page) == on and GONE in got
        if on:
            assert "Taken off from sim week 10" in got[GONE][3] and "Added from sim week 10" in got[NEW][3]
            assert "Changed from sim week 10: class A, year installed 1999" in got[OLD][3]
            assert page.index('class="gname">Taken off the list') < page.index(f'id="{GONE}"')
        else:
            assert "On the list from the start" in got[GONE][3]


def test_3_only_what_the_company_knows(tmp_path):
    repo = site(tmp_path, extra={"reports/weekly/2027-W01.truth.json": '{"wear": 99.123}'})
    (repo / "hidden/plant").mkdir(parents=True)
    (repo / "hidden/plant/assets.csv").write_text("asset_id\nWC1-PL-IN-SECRET01\n")
    (repo / "org/truth.csv").write_text("asset_id\nWC1-PL-IN-SECRET02\n")
    dashboard.build(tmp_path / "rep", repo, tmp_path / "site")
    page = read(tmp_path)
    assert "SECRET" not in page and "99.123" not in page
    code = inspect.getsource(assetpage)
    assert not re.search(r"open\(|read_text|walkdown|plant\b import|import.*\bplant\b", code)
    assert "missing" not in page.lower() and "walkdown" not in re.sub(r'href="[^"]*"', "", page).lower()


def test_4_no_spoilers_and_no_people(tmp_path):
    site(tmp_path, week=10, lines=LINES)
    page = re.sub(r"<style>.*?</style>", "", read(tmp_path), flags=re.S)
    assert not any(w in page.lower() for w in dashboard.HIDDEN)
    assert not [p for p in crew() if re.search(rf"\b{p}\b", page)]
    with pytest.raises(ValueError, match=f"{NEW} has a word for something hidden"):
        site(tmp_path / "b", week=10, lines=[LINES[0].replace("Raw water pump 9", "Pump with true wear")])


def test_5_the_numbers_agree(tmp_path):
    logs = {**LOGS, 5: [f"- WO-00020 {OLD} (2027-02-01T08:00): leak; seal", f"- WO-00021 {GONE} (2027-02-01T09:00): leak; seal"]}
    repo = site(tmp_path, logs=logs, week=10, lines=LINES)
    page, front, log = read(tmp_path), read(tmp_path, "index.html"), read(tmp_path, "log.html")
    rows = [r for r in listed_at(repo, 10).values() if r["level"] == "asset"]
    n = Counter(r["criticality"] for r in rows)
    assert f"Now {n['A']} assets in A, {n['B']} in B, {n['C']} in C and {n['']} not yet classified" in front
    assert f"{len(rows)} assets, A {n['A']} · B {n['B']} · C {n['C']}" in page
    subs = re.findall(r'<span class="gname">(.*?)</span> <span class="mono n">(\d+) assets?(.*?)</span>', page)
    on = [s for s in subs if s[0] != "Taken off the list"]
    assert sum(int(s[1]) for s in on) == len(rows)
    for c in "ABC":
        assert sum(int(re.search(rf"· {c} (\d+)", s[2])[1]) for s in on) == n[c]
    mine = sum(int(x) for x in re.findall(r">(\d+) entr(?:y|ies) in the log</a>", page))
    other = re.search(r"(\d+) entr(?:y|ies) in the log (?:is|are) about something", page)
    assert mine + (int(other[1]) if other else 0) == log.count('<li class="e"') == 10


def test_6_the_links_lead_somewhere(tmp_path):
    repo = site(tmp_path, week=10, lines=LINES)
    page, log, front = read(tmp_path), read(tmp_path, "log.html"), read(tmp_path, "index.html")
    assert 'href="assets.html"' in front
    to_log = re.findall(r'href="log\.html#([^"]+)"', page)
    assert to_log and all(f' id="{a}"' in log for a in to_log)
    back = re.findall(r'href="assets\.html#([^"]+)"', log)
    assert set(back) == {P1, DOSE, "WC1-NW-BS2-BP02"} and len(back) == 3 and all(a in shown(page) for a in back)
    links = re.findall(rf'href="{dashboard.REPO_URL}/blob/main/([^"]+)"', page)
    assert links and all((repo / f).is_file() for f in links)
    for i, (_, _, _, body) in shown(page).items():
        assert ("Nothing in the log yet" in body) != (f"log.html#{i}" in body)


def test_8_without_javascript(tmp_path):
    repo = site(tmp_path)
    page = re.sub(r"<script>.*?</script>", "", read(tmp_path), flags=re.S)
    inside = "".join(re.findall(r'<details class="g">.*?</details>', page, re.S))
    assert len(shown(inside)) == sum(r["level"] == "asset" for r in listed_at(repo, 1).values())
    assert 'id="find" role="search" hidden' in page and not re.search(r'<(?:li|details)[^>]*\shidden', page) and "<details class=\"g\" open" not in page
    assert "<script" not in read(tmp_path, "index.html")


def test_9_read_only(tmp_path):
    site(tmp_path, week=10, lines=LINES)
    page = read(tmp_path)
    assert not re.search(r"<form|fetch\(|XMLHttp|import\(|sendBeacon|WebSocket|<link|@import|url\(|\ssrc=|innerHTML|Storage", page)
    outside = {h for h in re.findall(r'href="(?!#)([^"]+)"', page) if not re.match(r"(index|log)\.html", h)}
    assert all(h == dashboard.REPO_URL or h.startswith(dashboard.REPO_URL + "/blob/main/decisions/") for h in outside)


def test_10_accessible(tmp_path):
    site(tmp_path)
    page = read(tmp_path)
    ids = re.findall(r'<(?:input|select|button) id="(\w+)"', page)
    assert len(ids) == 5 and all(f'<label for="{i}">' in page for i in ids) and page.count("<h1") == 1 and 'lang="en"' in page
    inks = set(re.findall(r"[^-]color:(#\w{6})", page))
    assert inks <= {dashboard.TOK[k] for k in ("text", "strong", "muted", "quiet", "water", "A", "C")}
    assert all(dashboard.contrast(c, dashboard.TOK[b]) >= 4.5 for c in inks for b in ("panel", "ground"))
    assert {c for _, c, _, _ in shown(page).values()} <= {"class A", "class B", "class C", "not classified yet"}


def drive(tmp, script, width, hash_=""):
    top = tmp / "site"
    (top / "drive.html").write_text(f"""<body><iframe id=f style="width:{width}px;height:800px;border:0"></iframe><pre id=out></pre><script>
f.onload=function(){{ var w=f.contentWindow,d=w.document,$=function(i){{return d.getElementById(i)}};
 var set=function(i,v){{$(i).value=v;$(i).dispatchEvent(new w.Event('input'))}};
 var shown=function(){{return [].filter.call(d.querySelectorAll('.as'),function(e){{return !e.hidden&&!e.closest('details').hidden&&e.closest('details').open}}).map(function(e){{return e.id}})}};
 var wide=function(){{return [d.documentElement.scrollWidth,d.documentElement.clientWidth]}};
 var r; try {{ r=(function(){{ {script} }})() }} catch(e) {{ r={{error:String(e)}} }} out.textContent='<<'+JSON.stringify(r)+'>>' }};
f.src='assets.html{hash_}'</script></body>""")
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
    repo = site(tmp_path, week=10, lines=LINES)
    r = drive(tmp_path, f"""var r={{closed:shown().length,wide:wide()}};
      set('q','raw water pump 9');r.name=shown();set('q','{OLD.lower()}');r.id=shown();set('q','intake');r.place=shown();set('q','class a');r.cls=shown();
      set('q','dosing pump');r.type=shown();r.open=wide();set('q','walrus');r.none=shown();r.say=$('hits').textContent;$('clear').click();r.clear=shown().length;
      set('place','WC1-PL-IN');r.fplace=shown();set('cls','A');r.both=shown();$('clear').click();set('type','raw water pump');r.ftype=shown();$('clear').click();
      r.controls=[].every.call(d.querySelectorAll('input,select,button'),function(e){{return e.offsetHeight>=44}});return r""", width)
    rows = {i: a for i, a in listed_at(repo, 10).items() if a["level"] == "asset"}
    pick = lambda f: {i for i, a in rows.items() if f(a)}
    assert r["closed"] == r["clear"] == 0 and r["wide"][0] <= r["wide"][1] == width and r["open"][0] <= r["open"][1] and r["controls"]
    assert r["name"] == [NEW] and r["id"] == [OLD]
    assert pick(lambda a: a["parent_id"] == "WC1-PL-IN") | {GONE} == set(r["place"]) == set(r["fplace"])
    assert pick(lambda a: a["criticality"] == "A") <= set(r["cls"]) and set(r["cls"]) - {GONE} == pick(lambda a: a["criticality"] == "A")
    assert set(r["type"]) == pick(lambda a: a["asset_type"] == "dosing pump")
    assert set(r["both"]) - {GONE} == pick(lambda a: a["parent_id"] == "WC1-PL-IN" and a["criticality"] == "A")
    assert set(r["ftype"]) == pick(lambda a: a["asset_type"] == "raw water pump") | {GONE}
    assert r["none"] == [] and "No asset matches" in r["say"]


@browser
def test_7_an_address_for_each_asset(tmp_path):
    site(tmp_path)
    r = drive(tmp_path, f"return [shown().indexOf('{DOSE}')>=0, Math.abs($('{DOSE}').getBoundingClientRect().top)<200, d.querySelectorAll('details[open]').length]", 390, f"#{DOSE}")
    assert r == [True, True, 1]
    assert drive(tmp_path, "return shown().length", 390, "#nosuch") == 0


@browser
def test_11_room_to_grow(tmp_path):
    lines = [f"WC1-PL-IN-X{n:03d},add,WC1-PL-IN,raw water pump,Extra pump {n},standby,B,yes,2001,1,decisions/d.md" for n in range(460)]
    site(tmp_path, lines=lines)
    page = read(tmp_path)
    assert len(shown(page)) >= 500 and len(page.encode()) < 1e6
    r = drive(tmp_path, """var n=w.performance.getEntriesByType('navigation')[0],t=w.performance.now();set('q','extra');d.body.offsetHeight;var s=w.performance.now()-t;
      return {ready:n.domContentLoadedEventEnd-n.responseStart,search:s,hits:shown().length,wide:wide()}""", 390)
    assert r["hits"] == 460 and r["ready"] < 1000 and r["search"] < 100 and r["wide"][0] <= r["wide"][1], r


def test_12_an_empty_start(tmp_path):
    repo = site(tmp_path / "a")   # no register
    check_all(read(tmp_path / "a"), listed_at(repo, 1))
    site(tmp_path / "b", status=False)
    assert not (tmp_path / "b/site" / assetpage.PAGE).exists() and "assets.html" not in read(tmp_path / "b", "index.html") + read(tmp_path / "b", "log.html")
    other = ("asset_id,parent_id,level,site,area,unit,asset_type,name,duty,criticality,rotating,installed\n"
             "ZZ,,site,ZZ,,,site,Elsewhere,n/a,,no,\nZZ-A,ZZ,area,ZZ,a,,area,Works,n/a,,no,\nZZ-A-U,ZZ-A,unit,ZZ,a,u,unit,Shed,n/a,,no,\n"
             "ZZ-A-U-P1,ZZ-A-U,asset,ZZ,a,u,pump,Only pump,duty,,yes,\n")
    site(tmp_path / "c", assets=other)
    assert list(shown(read(tmp_path / "c"))) == ["ZZ-A-U-P1"] and "1 asset, A 0 · B 0 · C 0 · not classified yet 1" in read(tmp_path / "c")


def test_13_only_the_links_are_new(tmp_path):
    site(tmp_path, week=10, lines=LINES)
    assert read(tmp_path, "index.html").count("assets.html") == 1
    assert read(tmp_path, "log.html").count("assets.html") == 3
