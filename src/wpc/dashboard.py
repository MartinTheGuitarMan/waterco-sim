"""Build the public dashboard (v0): one static page from the reports branch and the public company files.

`python -m wpc.dashboard --reports DIR --repo DIR --out site` (decisions/2026-12-21-public-dashboard-v0.md,
docs/dashboard-design.md, checks in decisions/2026-12-21-dashboard-acceptance.md).
Only listed files are read. No sample values: what is missing says so. Hidden states never appear.
"""
import argparse
import csv
import html
import json
import re
import sys
from pathlib import Path

from . import assetpage, company, graphview, logpage, register, reportspush, walkdown

REPO_URL = "https://github.com/MartinTheGuitarMan/waterco-sim"
HIDDEN = ("ground truth", "morale", "true wear", "floor credibility", "locked seed")
TOK = {"ground": "#081219", "panel": "#0F1E29", "border": "#1E3442", "text": "#E6EEF3", "strong": "#F2F7FA",
       "muted": "#A9BCC8", "quiet": "#8FA6B5", "water": "#7FD6F2", "A": "#FFB06B", "C": "#9DB2C0", "pending": "#5E7684",
       "live": "#5EE0A0", "extra": "#C9A7FF"}
PAIRS = [("text", "panel"), ("strong", "panel"), ("muted", "panel"), ("quiet", "panel"), ("water", "panel"),
         ("A", "panel"), ("C", "panel"), ("live", "panel"), ("extra", "panel"), ("text", "ground"), ("muted", "ground")]
MAIN_TYPE = {"intake": "raw water pump", "line": "dosing pump", "high-lift": "high-lift pump",
             "reservoir": "level transmitter", "water tower": "level transmitter", "booster station": "booster pump"}
LOG_LINK = f'<p><a href="{logpage.PAGE}">Read the whole maintenance log</a>: search it, or see the history of one pump.</p>'
LIST_LINK = f'<p><a href="{assetpage.PAGE}">See the asset list</a>: everything WaterCo has listed, place by place.</p>'
GRAPH_LINK = '<p><a href="graph.html">See the graphs: why did it fail again?</a> A demo life of one pump, not WaterCo\'s own.</p>'
REGISTER = "org/register.csv"   # the page is WaterCo's, and so are the files it names
E_ = html.escape


def lum(hexc):
    c = [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _read(path, used):
    """Read an input file, refuse it if it leaks a path, an email or a token."""
    p = Path(path)
    t = p.read_text()
    why = reportspush.leak(p)
    if why:
        raise ValueError(f"{p.name}: refused, contains a {why}")
    used.append(p.name)
    return t


def _clean(text):
    return not any(h in text.lower() for h in HIDDEN)


def parse_status(t):
    m = re.search(r"chapter (\d+) \(([^)]*)\) · sim week (\d+)", t or "")
    return {"chapter": int(m.group(1)), "name": m.group(2), "week": int(m.group(3))} if m else None


def parse_kpi(t):
    """{row label: log value or None} from the first KPI table, the log as written; the truth column is never read."""
    out = {}
    for line in t.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) in (2, 3) and cells[0] not in ("KPI", "---", "") and cells[0] not in out and not set(cells[0]) <= set("-"):
            v = cells[-1].replace(",", "")  # the log column is always the last one
            try:
                out[cells[0]] = float(v)
            except ValueError:
                out[cells[0]] = None
    return out


def parse_stops(t):
    """How many stops lie behind the MTTR, as the first KPI table says it; None while the log cannot measure it."""
    m = re.search(r"^\| MTTR, stops measured \|(?:[^|]*\|)? ([^|]+) \|$", t, re.M)
    return m.group(1) if m else None


def parse_chronicle(t):
    items = []
    for m in re.finditer(r"^## (\d{4}-\d{2}-\d{2}) — (.+?)\n(.*?)(?=^## |\Z)", t, re.S | re.M):
        items.append({"date": m.group(1), "title": m.group(2).strip(), "text": " ".join(m.group(3).split())})
    return sorted(items, key=lambda i: i["date"], reverse=True)


def parse_roles(t):
    return {m.group(1).split()[0]: m.group(2) for m in re.finditer(r"^### (.+?) — (.+?) \(\d+\)", t, re.M)}


def fmt(v):
    return f"{v:,.0f}" if abs(v) >= 100 else f"{v:,.1f}"


def spark(label, series):
    nums = [v for _, v in series]
    lo, hi = min(nums), max(nums)
    pts = " ".join(f"{4 + i * 112 / max(len(nums) - 1, 1):.1f},{36 - (0 if hi == lo else (v - lo) / (hi - lo) * 32):.1f}" for i, v in enumerate(nums))
    desc = f"{label} by week: " + ", ".join(f"week {w}: {fmt(v)}" for w, v in series)
    return f'<svg class="spark" viewBox="0 0 120 40" role="img" aria-label="{E_(desc)}"><polyline points="{pts}" fill="none" stroke="{TOK["water"]}" stroke-width="2"/></svg>'


def build_model(reports, repo):
    reports, repo = Path(reports), Path(repo)
    used = []
    m = {"used": used, "dropped": 0}
    st = reports / "status.md"
    m["status"] = parse_status(_read(st, used)) if st.exists() else None
    kdir = reports / "reports" / "kpi"
    weeks, stops = {}, {}
    for f in sorted(kdir.glob("*.md")) if kdir.exists() else []:
        w = re.search(r"W(\d+)", f.name)
        if w:
            text = _read(f, used)
            weeks[int(w.group(1))] = parse_kpi(text)
            stops[int(w.group(1))] = parse_stops(text)
    m["kpi_weeks"], m["mttr_stops"] = weeks, stops
    ar = list(csv.DictReader(open(repo / "org" / "assets.csv", newline="")))
    entries, bad = company.entries(repo / REGISTER, REGISTER, ar, repo)
    if bad:
        raise ValueError("; ".join(bad))
    if entries:
        used.append(Path(REGISTER).name)
    m["assets_start"], m["assets"] = ar, list(register.at(ar, entries, m["status"]["week"] if m["status"] else 1).values())
    names = {r["asset_id"]: r for r in (*m["assets_start"], *m["assets"])}   # an entry can be about something that has left the list
    weekly = [(f.name, _read(f, used)) for f in sorted((reports / "reports" / "weekly").glob("*.md"))]
    m["log"] = logpage.build_model(weekly, names.values(), logpage.names_from(repo)) if weekly else None
    if bad := next((e for e in (m["log"] or {}).get("entries", ()) if not _clean(e["text"])), None):
        raise ValueError(f"the weekly report of sim week {bad['week']}: {bad['no']} has a word for something hidden")
    m["list"] = assetpage.build_model(ar, entries, m["status"]["week"], m["log"]) if m["status"] and assetpage.register.at(ar, entries, m["status"]["week"]) else None
    if m["list"]:
        cells = [*names.values(), *(line for ws in entries.values() for w, line in ws.items() if w <= m["status"]["week"])]
        if bad := next((r for r in cells if not _clean(" ".join(str(r.get(c, "")) for c in ("asset_id", *register.CELLS)))), None):
            raise ValueError(f"the asset list: {bad['asset_id']} has a word for something hidden")
    m["walkdown_reported"] = walkdown.reported(repo)
    mat = repo / "org" / "maturity.json"
    m["maturity"] = json.loads(_read(mat, used)) if mat.exists() else None
    chron = repo / "docs" / "chronicle.md"
    items = parse_chronicle(_read(chron, used)) if chron.exists() else []
    keep = [i for i in items if _clean(i["title"] + " " + i["text"])]
    m["dropped"] += len(items) - len(keep)
    sim_inc = lambda i: "sim incident" in (i["title"] + " " + i["text"]).lower()
    m["chronicle"] = [i for i in keep if not sim_inc(i)]
    m["sim_incidents"] = [i for i in keep if sim_inc(i)]
    layer = repo / "decisions" / "sim-layer.txt"
    simfiles = {l.strip() for l in layer.read_text().splitlines() if l.strip() and not l.startswith("#")} if layer.exists() else set()
    decs, sim = [], []
    for f in sorted((repo / "decisions").glob("20*.md"), reverse=True):
        first = f.read_text().splitlines()[0] if f.stat().st_size else ""  # only the heading goes on the page
        bad = next((n for n, rx in reportspush.LEAKS if rx.search(first)), None)
        if bad:
            raise ValueError(f"{f.name}: refused, the heading contains a {bad}")
        used.append(f.name)
        h = re.match(r"# (\d{4}-\d{2}-\d{2})\s*[:—-]\s*(.+)", first)
        if h and _clean(h.group(2)):
            row = (h.group(1), h.group(2).strip(), f.name)
            is_sim = f.name in simfiles or '"done" means' in h.group(2) or "checks set before" in h.group(2)
            (sim if is_sim else decs).append(row)
    m["decisions"] = decs[:30]
    m["sim_decisions"] = sim[:30]
    roles = parse_roles(_read(repo / "org" / "characters.md", used)) if (repo / "org" / "characters.md").exists() else {}
    quotes = []
    qdirs = [d for d in sorted((reports / "reports").glob("*")) if d.is_dir()] if (reports / "reports").exists() else []
    for d in qdirs:  # any report may carry a line marked [shareable]; only marked lines can reach the page
        for f in sorted(d.glob("*.md"), reverse=True)[:1]:
            text = f.read_text()
            if "[shareable]" not in text:
                continue
            who = None
            for line in _read(f, used).splitlines():
                if line.startswith("## "):
                    who = line[3:].strip()
                elif who and "[shareable]" in line and _clean(line):
                    quotes.append({"name": who, "role": roles.get(who, ""), "text": line.lstrip("- ").replace("[shareable]", "").strip()})
    m["quotes"] = quotes[:4]
    return m


def node_class(rows, unit_id, kind):
    typ = MAIN_TYPE[kind]
    cl = [r["criticality"] for r in rows if r["parent_id"] == unit_id and r["asset_type"] == typ]
    got = sorted(c for c in cl if c)
    return got[0] if got and len(got) == len(cl) else ("pending" if not got else got[0] + "+")


def plant_svg(rows):
    units = {r["asset_id"]: r for r in rows if r["level"] == "unit"}
    pos = {"WC1-PL-IN": (30, 150, "Intake", "intake"), "WC1-PL-L1": (230, 80, "Line 1", "line"), "WC1-PL-L2": (230, 220, "Line 2", "line"),
           "WC1-PL-HL": (430, 150, "High-lift hall", "high-lift"), "WC1-NW-R1": (650, 50, "Reservoir 1", "reservoir"),
           "WC1-NW-R2": (650, 150, "Reservoir 2", "reservoir"), "WC1-NW-R3": (650, 250, "Water tower 3", "water tower")}
    for s in range(1, 8):
        pos[f"WC1-NW-BS{s}"] = (20 + (s - 1) * 138, 330, f"Station BS{s}", "booster station")
    cls = {u: node_class(rows, u, pos[u][3]) for u in pos if u in units}
    col = lambda c: TOK[c[0]] if c[0] in "ABC" and c[0] != "B" else (TOK["water"] if c[0] == "B" else TOK["pending"])
    out = ['<svg viewBox="0 0 1000 400" class="plant" role="img" aria-label="Plant map by criticality class: ' +
           E_("; ".join(f"{pos[u][2]} {('class ' + cls[u]) if cls[u] != 'pending' else 'pending'}" for u in pos if u in cls)) + '">']
    pipes = [((130, 175), (230, 105)), ((130, 175), (230, 245)), ((330, 105), (430, 175)), ((330, 245), (430, 175)),
             ((530, 175), (650, 75)), ((530, 175), (650, 175)), ((530, 175), (650, 275)), ((750, 175), (790, 175)), ((790, 175), (790, 300)), ((790, 300), (60, 300))]
    for (x1, y1), (x2, y2) in pipes:
        out.append(f'<line class="pipe" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{TOK["water"]}" stroke-width="2" stroke-dasharray="6 6" opacity=".55"/>')
    for s in range(1, 8):
        x = 20 + (s - 1) * 138 + 60
        out.append(f'<line class="pipe" x1="{x}" y1="300" x2="{x}" y2="330" stroke="{TOK["water"]}" stroke-width="2" stroke-dasharray="6 6" opacity=".55"/>')
    for u, (x, y, name, _) in pos.items():
        if u not in cls:
            continue
        c = cls[u]
        pend = c == "pending"
        label = "pending" if pend else ("class " + c[0] + (" · partly pending" if c.endswith("+") else ""))
        stroke = TOK["pending"] if pend else col(c)
        dash = ' stroke-dasharray="5 4"' if pend else ""
        out.append(f'<g><rect x="{x}" y="{y}" width="120" height="50" rx="10" fill="{TOK["panel"]}" stroke="{stroke}" stroke-width="2"{dash}/>'
                   f'<text x="{x + 60}" y="{y + 21}" text-anchor="middle" fill="{TOK["strong"]}" font-size="13">{E_(name)}</text>'
                   f'<text x="{x + 60}" y="{y + 39}" text-anchor="middle" fill="{stroke if not pend else TOK["muted"]}" font-size="11" class="mono">{E_(label)}</text></g>')
    out.append("</svg>")
    return "\n".join(out)


def radar_svg(mat):
    axes = [("Data-driven decisions", "data"), ("Human capital", "human capital"), ("Internal integration", "internal"), ("External integration", "external")]
    cx, cy, R = 150, 140, 100
    pts, grid, labels = [], [], []
    import math
    for i, (lab, key) in enumerate(axes):
        ang = -math.pi / 2 + i * math.pi / 2
        v = float(mat[key])
        pts.append(f"{cx + R * v / 5 * math.cos(ang):.1f},{cy + R * v / 5 * math.sin(ang):.1f}")
        labels.append(f'<text x="{cx + (R + 18) * math.cos(ang):.0f}" y="{cy + (R + 18) * math.sin(ang) + 4:.0f}" text-anchor="middle" fill="{TOK["muted"]}" font-size="11">{lab} {v:g}</text>')
    for k in range(1, 6):
        grid.append(f'<polygon points="' + " ".join(f"{cx + R * k / 5 * math.cos(-math.pi / 2 + i * math.pi / 2):.1f},{cy + R * k / 5 * math.sin(-math.pi / 2 + i * math.pi / 2):.1f}" for i in range(4)) + f'" fill="none" stroke="{TOK["border"]}"/>')
    desc = "Smart Maintenance maturity, scale 1 to 5: " + ", ".join(f"{lab} {float(mat[k]):g}" for lab, k in axes)
    return (f'<svg viewBox="-60 0 420 290" class="radar" role="img" aria-label="{E_(desc)}">' + "".join(grid) +
            f'<polygon points="{" ".join(pts)}" fill="{TOK["water"]}" fill-opacity=".25" stroke="{TOK["water"]}" stroke-width="2"/>' + "".join(labels) + "</svg>")


KPIS = [("MTTR", "MTTR (hours)", "h", "Mean time to repair: from the alarm to the time the tech wrote in the log."),
        ("MTBF", "MTBF, fleet (hours)", "h", "Mean time between failures, whole fleet."),
        ("Maintenance cost", "Maintenance cost, total (SEK)", "SEK / week", "Labour and spares, from the log."),
        ("Delivered", None, "m³/h", "Not measured yet: water production arrives in chapter 2."),
        ("Specific energy", None, "kWh/m³", "Not measured yet: energy arrives in chapter 2.")]


def walkdown_line(rows, week, reported=False, start=None):
    """One line on the plant panel. The true plant's numbers appear only when the walkdown report exists.
    rows = the register now, start = the list the walkdown started from."""
    n = sum(1 for r in rows if r["level"] == "asset")
    before = n if start is None else sum(1 for r in start if r["level"] == "asset")
    if week is None or week < 2:
        return f"{n} assets in the register. A walkdown is planned for sim week 2 to find what the register is missing."
    if not reported:
        return f"{n} assets in the register. The plant is bigger than that — walkdown in progress (sim week {week})."
    c = walkdown.compare()
    return (f"{before} assets in the register before the walkdown, {c['true_weight']} items after, every network valve counted "
            f"(completeness {c['completeness']} %)." + ("" if start is None or rows == start else f" The register has {n} assets now."))


def kpi_cards(m):
    wk = m["kpi_weeks"]
    cards = []
    for name, key, unit, note in KPIS:
        series = [(w, wk[w][key]) for w in sorted(wk) if key and wk[w].get(key) is not None]
        val = "no data yet"
        extra = ""
        if series:
            val = fmt(series[-1][1])
            if len(series) >= 4:
                extra = spark(name, series)
            else:
                extra = f'<p class="note">collecting data — week {series[-1][0]}</p>'
        elif key == "MTTR (hours)" and wk and m["mttr_stops"][max(wk)]:
            extra = f'<p class="note">no stop measured yet — week {max(wk)}</p>'
        elif key == "MTTR (hours)" and wk:
            extra = '<p class="note">not measurable from the log yet: it has one time field</p>'
        elif key and wk:
            extra = f'<p class="note">no failures to measure yet — week {max(wk)}</p>'
        if key == "MTTR (hours)" and series:
            extra += f'<p class="note">week {series[-1][0]}, stops measured: {E_(m["mttr_stops"][series[-1][0]] or "not given")}</p>'
        cards.append(f'<div class="card"><p class="label mono">{E_(name)}</p><p class="big mono{' small' if not series else ''}">{E_(val)} <span class="unit">{E_(unit)}</span></p>{extra}<p class="note">{E_(note)}</p></div>')
    return "".join(cards)


def render(m):
    st = m["status"]
    pill = f"NIGHT RUN · WEEK {st['week']} · CHAPTER {st['chapter']}" if st else "NIGHT RUN · NO DATA YET"
    rows = m["assets"]
    counts = {c: sum(1 for r in rows if r["level"] == "asset" and r["criticality"] == c) for c in "ABC"}
    pend = sum(1 for r in rows if r["level"] == "asset" and not r["criticality"])
    chron = "".join(f'<li><span class="mono date">{E_(i["date"])}</span><strong>{E_(i["title"])}</strong><br>{E_(i["text"])}</li>' for i in m["chronicle"][:8]) or "<li>No entries yet.</li>"
    def dl(rows, show=5):
        li = lambda r: f'<li><span class="mono date">{E_(r[0])}</span> <a href="{REPO_URL}/blob/main/decisions/{E_(r[2])}">{E_(r[1])}</a></li>'
        if not rows:
            return "<ul><li>None yet.</li></ul>"
        more = f'<details><summary>Show {len(rows) - show} more</summary><ul>{"".join(li(r) for r in rows[show:])}</ul></details>' if len(rows) > show else ""
        return f'<ul>{"".join(li(r) for r in rows[:show])}</ul>{more}'
    incidents = "".join(f'<li><span class="mono date">{E_(i["date"])}</span><strong>{E_(i["title"])}</strong><br>{E_(i["text"])}</li>' for i in m["sim_incidents"][:5]) or "<li>None yet.</li>"
    quotes = "".join(f'<figure class="card quote"><blockquote>“{E_(q["text"])}”</blockquote><figcaption><span class="avatar" aria-hidden="true">{E_(q["name"][:1])}</span> {E_(q["name"])}, {E_(q["role"])}</figcaption></figure>' for q in m["quotes"]) \
        or '<p class="note">No quote has been cleared for the page yet. The coffee-machine talk stays at the coffee machine until it is.</p>'
    mat = radar_svg(m["maturity"]) if m["maturity"] else '<p class="note">No maturity scores yet.</p>'
    mnote = m["maturity"]["chapter_name"] if m["maturity"] else ""
    css = f"""
:root{{color-scheme:dark}}*{{box-sizing:border-box}}
body{{margin:0;background:{TOK['ground']};color:{TOK['text']};font:16px/1.5 Inter,system-ui,-apple-system,'Segoe UI',sans-serif}}
.wrap{{max-width:1280px;margin:0 auto;padding:24px;display:flex;flex-direction:column;gap:28px}}
.mono{{font-family:'JetBrains Mono',ui-monospace,Menlo,monospace}}h1,h2{{font-family:'Space Grotesk',Inter,system-ui,sans-serif;color:{TOK['strong']};margin:0}}
h1{{font-size:clamp(30px,5vw,52px);line-height:1.05;max-width:22ch}}.lead{{font-size:18px;color:{TOK['strong']};margin:14px 0 8px;max-width:60ch}}h2{{font-size:24px;margin-bottom:12px}}
.eyebrow,.label{{font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:{TOK['muted']};margin:0 0 8px}}
.panel{{background:{TOK['panel']};border:1px solid {TOK['border']};border-radius:18px;padding:22px}}
.row{{display:flex;flex-wrap:wrap;gap:28px}}.wide{{flex:999 1 620px;min-width:0}}.narrow{{flex:1 1 340px;min-width:0}}
.head{{display:flex;flex-wrap:wrap;justify-content:space-between;gap:20px;align-items:flex-start}}
.pill{{display:inline-flex;gap:10px;align-items:center;border:1px solid {TOK['border']};border-radius:99px;padding:8px 14px;font-size:12px;letter-spacing:.1em}}
.dot{{width:10px;height:10px;border-radius:50%;background:{TOK['live']};animation:pulse 2s infinite}}
.btn{{display:inline-block;margin-left:10px;padding:9px 16px;border-radius:99px;background:{TOK['water']};color:{TOK['ground']};font-weight:600;text-decoration:none}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px}}
.card{{background:{TOK['panel']};border:1px solid {TOK['border']};border-radius:16px;padding:18px;margin:0}}
.big{{font-size:32px;color:{TOK['strong']};margin:0}}.big.small{{font-size:20px}}.unit{{font-size:13px;color:{TOK['muted']}}}.note{{font-size:13.5px;color:{TOK['muted']};margin:8px 0 0}}
.spark{{width:100%;height:40px}}.radar{{width:100%;height:auto}}.scroll{{overflow-x:auto}}.plant{{width:100%;min-width:640px;height:auto}}.pipe{{animation:flow 3s linear infinite}}
text{{font-family:Inter,system-ui,sans-serif}}ul{{list-style:none;padding:0;margin:0;display:flex;flex-direction:column;gap:12px}}
.lead2{{font-size:16px;color:{TOK['strong']};margin:10px 0 0}}.about{{margin-top:12px}}details{{margin-top:12px}}summary{{cursor:pointer;color:{TOK['water']};font-size:14px}}details ul{{margin-top:12px}}.date{{font-size:12px;color:{TOK['quiet']};margin-right:10px}}a{{color:{TOK['water']}}}
.quotes{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:16px}}blockquote{{margin:0 0 12px;font-size:17px;color:{TOK['strong']}}}
.avatar{{display:inline-grid;place-items:center;width:26px;height:26px;border-radius:50%;background:{TOK['border']};color:{TOK['strong']};font-size:12px;margin-right:6px}}
figcaption{{font-size:13.5px;color:{TOK['muted']}}}footer{{color:{TOK['muted']};font-size:14px;padding-bottom:24px}}
@keyframes pulse{{50%{{opacity:.35}}}}@keyframes flow{{to{{stroke-dashoffset:-24}}}}
@media (prefers-reduced-motion:reduce){{.dot,.pipe{{animation:none}}}}
"""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>WaterCo — live from the night shift</title><style>{css}</style></head><body><div class="wrap">
<header class="head"><div><p class="eyebrow mono">WaterCo · live from the night shift</p>
<h1>WaterCo is a water utility that doesn't exist, maintained by people who don't either.</h1>
<p class="lead">A simulated company for testing Smart Maintenance: the plant, the people and the data are invented, the experiments are real.</p>
<p class="note">This page shows what the maintenance manager sees: the plant, the numbers and the story so far. Hidden states stay hidden until a chapter's director's cut. Everything is simulated; every number comes from the night run.</p></div>
<div><span class="pill mono"><span class="dot" aria-hidden="true"></span>{E_(pill)}</span><a class="btn" href="{REPO_URL}">Follow the repo</a></div></header>
<section class="panel" aria-labelledby="w"><h2 id="w">What is WaterCo?</h2>
<p>WaterCo is an invented water utility: a treatment plant, a pipe network and a maintenance department of nine invented people. It is a whole simulated company, told chapter by chapter.</p>
<ul class="about"><li><strong>What runs.</strong> Every night a computer simulates one week of the plant. The maintenance team logs the work, and AI assistants help them write it up.</li>
<li><strong>Why.</strong> To try out Smart Maintenance in the open: what happens when a plant starts using data and AI, what helps, and what breaks. The experiments are written down before they run, and failures are reported.</li>
<li><strong>How to read this page.</strong> The numbers are real output of the simulation, not samples. When there is not enough data yet, the page says so.</li></ul></section>
<section aria-labelledby="k"><h2 id="k">The numbers</h2><div class="cards">{kpi_cards(m)}</div>{LOG_LINK if m["log"] else ""}</section>
<div class="row"><section class="panel wide" aria-labelledby="p"><h2 id="p">The plant, by criticality</h2><div class="scroll" tabindex="0" aria-label="Plant map, scrolls sideways on a phone">{plant_svg(rows)}</div>
{LIST_LINK if m.get("list") else ""}
<p class="lead2">{E_(walkdown_line(rows, st["week"] if st else None, m["walkdown_reported"], m["assets_start"]))}</p>
<p class="note">Classes: A safety gate, B real redundancy, C can wait. Now {counts['A']} assets in A, {counts['B']} in B, {counts['C']} in C and {pend} not yet classified. Station and line nodes show the class of their main asset type.</p></section>
<section class="panel narrow" aria-labelledby="m"><h2 id="m">Smart Maintenance maturity</h2>{mat}
<p class="note">Chapter 1, {E_(mnote)}. Four dimensions on a scale of 1 to 5, after Bokrantz et al. (2020).</p></section></div>
<div class="row"><section class="panel wide" aria-labelledby="c"><h2 id="c">Chronicle</h2><ul>{chron}</ul>
<h2 style="margin-top:22px">Latest company decisions</h2>{dl(m["decisions"])}</section>
<section class="panel narrow" aria-labelledby="b"><p class="label mono" style="color:{TOK['live']}">Behind the matrix</p><h2 id="b">How the simulation is built</h2>
<p class="note">The company above is the story. This is the machinery under it: the checks set before each piece was built, and the times the machinery itself broke.</p>
{GRAPH_LINK if m.get("graph") else ""}
<h2 style="margin-top:18px;font-size:18px">Sim incidents</h2><ul>{incidents}</ul>
<h2 style="margin-top:18px;font-size:18px">Latest engineering decisions</h2>{dl(m["sim_decisions"])}</section></div>
<section aria-labelledby="q"><h2 id="q">Overheard at the coffee machine</h2><div class="quotes">{quotes}</div></section>
<footer><p>Fictional plant. Real lessons. Physics, open data, local models first. Pre-registered studies with simulated ground truth.</p>
<p>The board adopted Smart Maintenance — you are the External Integration part.</p></footer></div></body></html>
"""


def build(reports, repo, out):
    m = build_model(reports, repo)
    graphs = Path(repo) / graphview.PAGE
    m["graph"] = graphs.is_file()
    if m["graph"]:
        graphview.shown_seed(graphs.read_text())
    page = render(m)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    if m["graph"]:
        (out / "graph.html").write_text(graphs.read_text())
    (out / "index.html").write_text(page)
    if m["log"]:
        (out / logpage.PAGE).write_text(logpage.render(m["log"], TOK, REPO_URL, assetpage.listed(m["list"]) if m["list"] else ()))
    if m["list"]:
        (out / assetpage.PAGE).write_text(assetpage.render(m["list"], TOK, REPO_URL))
    return m


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--reports", required=True)
    ap.add_argument("--repo", default=".")
    ap.add_argument("--out", default="site")
    a = ap.parse_args(argv)
    m = build(a.reports, a.repo, a.out)
    print(f"wrote {a.out}/index.html from {len(m['used'])} files; dropped {m['dropped']} items for hidden-state words")
    return 0


if __name__ == "__main__":
    sys.exit(main())
