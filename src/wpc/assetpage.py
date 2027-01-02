"""The asset list as a page: every asset WaterCo has listed in the last published week, by place.

Acceptance: decisions/asset-list-page-acceptance.md. Built by `dashboard` from what it has read already: this module reads
no file, and never compares the list with the real plant.
"""
import html
from collections import Counter

from . import logpage, register

PAGE = "assets.html"
NOCLASS, NOYEAR = "not classified yet", "year not known"
SAID = {"parent_id": "place", "asset_type": "type", "name": "name", "duty": "duty or standby", "criticality": "class", "rotating": "rotating machine", "installed": "year installed"}
E_ = html.escape


def build_model(start, entries, week, log):
    """start = the starting list, entries = the company's register, week = the last published sim week, log = the log page's model or None."""
    rows, before, off = register.at(start, entries, week), register.at(start, entries, 0), {}
    ever = {i: r for i, r in before.items() if r["level"] == "asset"}
    for w in (w for w in register.weeks(entries) if w <= week):
        after = register.at(start, entries, w)
        for i, ws in entries.items():
            if w in ws and ws[w]["entry"] == "remove" and i in ever:
                off[i] = (dict(ever[i], place=before.get(ever[i]["parent_id"], {}).get("name", "")), w, ws[w]["decision"])
        ever.update({i: r for i, r in after.items() if r["level"] == "asset"})
        before = after
    logged = Counter(e["asset"] for e in (log or {}).get("entries", ()))
    names = {i: r["name"] for i, r in {**before, **rows}.items()}

    def item(r, place):
        i = r["asset_id"]
        history = []
        for w, line in sorted(entries.get(i, {}).items()):
            if w > week:
                continue
            cells = [f'{SAID[c]} {_cell(c, line[c], names)}' for c in register.CELLS if line["entry"] == "change" and line[c]]
            what = {"add": "Added", "change": "Changed", "remove": "Taken off"}[line["entry"]]
            history.append((what, w, ", ".join(cells), line["decision"]))
        return dict(r, place=place, history=history, logged=logged[i])

    order = {i: n for n, i in enumerate(rows)}
    units = sorted((u for u in rows.values() if u["level"] == "unit"), key=lambda u: (order.get(u["parent_id"], 0), order[u["asset_id"]]))
    groups = []
    for u in units:
        got = [item(r, u["name"]) for r in rows.values() if r["level"] == "asset" and r["parent_id"] == u["asset_id"]]
        if got:
            groups.append(dict(id=u["asset_id"], name=u["name"], items=got))
    gone = [item(r, r["place"]) for i, (r, _, _) in off.items() if i not in rows]
    known = {a["asset_id"] for g in groups for a in g["items"]} | {a["asset_id"] for a in gone}
    return dict(week=week, groups=groups, off=gone, elsewhere={a: n for a, n in sorted(logged.items()) if a not in known})


def listed(m):
    """The ids that have a line on the page."""
    return {a["asset_id"] for g in m["groups"] for a in g["items"]} | {a["asset_id"] for a in m["off"]}


def _cell(c, value, names):
    if value == register.NONE:
        return NOYEAR if c == "installed" else NOCLASS
    return names.get(value, value) if c == "parent_id" else value


def _entries(n):
    return f"{n} {'entry' if n == 1 else 'entries'}"


def _asset(a, repo_url):
    i, c = a["asset_id"], a["criticality"]
    cls = f"class {c}" if c else NOCLASS
    year = a["installed"] or NOYEAR
    hay = " ".join((a["name"], i, a["place"], a["asset_type"], cls, a["duty"], year)).lower()
    cells = [("Type", a["asset_type"]), ("Place", a["place"]), ("Duty or standby", a["duty"]), ("Year installed", year), ("Rotating machine", a["rotating"])]
    decided = "".join(f'<li>{what} from sim week {w}{": " + E_(cells_) if cells_ else ""} (<a href="{repo_url}/blob/main/{E_(d)}">the decision</a>)</li>'
                      for what, w, cells_, d in a["history"]) or "<li>On the list from the start, and nothing decided since.</li>"
    log = f'<a href="{logpage.PAGE}#{E_(i)}">{_entries(a["logged"])} in the log</a>' if a["logged"] else "Nothing in the log yet"
    return (f'<li class="as" id="{E_(i)}" data-p="{E_(a["parent_id"])}" data-c="{c or "none"}" data-t="{E_(a["asset_type"])}" data-x="{E_(hay)}">'
            f'<p class="top"><span class="cls c{c or "none"}">{cls}</span> <strong>{E_(a["name"])}</strong> <a class="mono id" href="#{E_(i)}">{E_(i)}</a></p>'
            f'<dl>{"".join(f"<div><dt>{k}</dt> <dd>{E_(v)}</dd></div>" for k, v in cells)}</dl>'
            f'<p class="sub">Decided by the company</p><ul>{decided}</ul><p class="sub">In the log</p><p>{log}</p></li>')


def _classes(items):
    n = Counter(a["criticality"] for a in items)
    return " · ".join([f"{c} {n[c]}" for c in "ABC"] + ([f"{NOCLASS} {n['']}"] if n[""] else []))


def _count(n):
    return f"{n} {'asset' if n == 1 else 'assets'}"


def _group(name, items, sub, repo_url):
    return (f'<details class="g"><summary><span class="gname">{E_(name)}</span> <span class="mono n">{sub}</span></summary>'
            f'<ul>{"".join(_asset(a, repo_url) for a in items)}</ul></details>')


SCRIPT = """
(function(){
var $=function(i){return document.getElementById(i)},q=$('q'),p=$('place'),c=$('cls'),t=$('type'),
 groups=[].slice.call(document.querySelectorAll('details.g')).map(function(g){return {g:g,items:[].slice.call(g.querySelectorAll('.as'))}});
function show(){
 var w=q.value.toLowerCase().split(/\\s+/).filter(Boolean),on=!!(w.length||p.value||c.value||t.value),n=0;
 groups.forEach(function(x){
  var some=0;
  x.items.forEach(function(li){
   var d=li.dataset,ok=(!p.value||d.p===p.value)&&(!c.value||d.c===c.value)&&(!t.value||d.t===t.value)&&w.every(function(k){return /^[abc]$/.test(k)?d.c===k.toUpperCase():/^\\d+$/.test(k)?(' '+d.x+' ').indexOf(' '+k+' ')>=0:d.x.indexOf(k)>=0});
   li.hidden=!ok;if(ok)some++});
  x.g.hidden=!some;if(on)x.g.open=some>0;else if(x.g.dataset.by){x.g.open=false}
  if(on)x.g.dataset.by='1';else delete x.g.dataset.by;n+=some});
 $('hits').textContent=n?n+(n==1?' asset':' assets'):'No asset matches. Take away a word or a filter.'}
function clear(){q.value=p.value=c.value=t.value='';show()}
function address(){var h=decodeURIComponent(location.hash.slice(1)),li=h&&$(h);
 if(!li||!li.classList.contains('as'))return;
 clear();li.closest('details').open=true;li.scrollIntoView()}
[q,p,c,t].forEach(function(e){e.addEventListener('input',show)});
$('clear').addEventListener('click',function(){clear();history.replaceState(null,'',location.pathname+location.search);q.focus()});
addEventListener('hashchange',address);
$('find').hidden=false;show();address()})();
"""


def render(m, T, repo_url):
    items = [a for g in m["groups"] for a in g["items"]]
    everything = items + m["off"]
    groups = "".join(_group(g["name"], g["items"], f"{_count(len(g['items']))} · {_classes(g['items'])}", repo_url) for g in m["groups"])
    if m["off"]:
        groups += _group("Taken off the list", m["off"], _count(len(m["off"])), repo_url)
    other = ""
    if m["elsewhere"]:
        n = sum(m["elsewhere"].values())
        links = ", ".join(f'<a href="{logpage.PAGE}#{E_(a)}">{E_(a)}</a>' for a in m["elsewhere"])
        other = f'<p class="note">{_entries(n)} in the log {"is" if n == 1 else "are"} about something that is not an asset on this list: {links}.</p>'
    opt = lambda v, s: f'<option value="{E_(v)}">{E_(s)}</option>'
    places = "".join(opt(g["id"], g["name"]) for g in m["groups"])
    classes = "".join(opt(c, f"Class {c}") for c in "ABC") + opt("none", NOCLASS.capitalize())
    types = "".join(opt(t, t) for t in sorted({a["asset_type"] for a in everything}))
    css = f"""
:root{{color-scheme:dark}}*{{box-sizing:border-box}}[hidden]{{display:none!important}}
body{{margin:0;background:{T['ground']};color:{T['text']};font:16px/1.5 Inter,system-ui,-apple-system,'Segoe UI',sans-serif}}
.wrap{{max-width:1280px;margin:0 auto;padding:24px;display:flex;flex-direction:column;gap:20px}}.mono{{font-family:'JetBrains Mono',ui-monospace,Menlo,monospace}}
h1{{font-family:'Space Grotesk',Inter,system-ui,sans-serif;color:{T['strong']};margin:0;font-size:clamp(28px,5vw,44px);line-height:1.1}}
a{{color:{T['water']}}}p{{margin:0}}.lead{{margin:12px 0 0;max-width:65ch}}.note{{font-size:13.5px;color:{T['muted']}}}ul{{list-style:none;padding:0;margin:0}}
.find{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:14px}}.find .q{{grid-column:1/-1}}label{{display:block;font-size:13.5px;color:{T['muted']};margin-bottom:4px}}
input,select,button{{width:100%;min-height:44px;font:inherit;color:{T['text']};background:{T['ground']};border:1px solid {T['quiet']};border-radius:10px;padding:8px 12px}}button{{cursor:pointer;color:{T['water']}}}
:focus-visible{{outline:2px solid {T['water']};outline-offset:2px}}
.g{{background:{T['panel']};border:1px solid {T['border']};border-radius:16px;padding:0 18px;margin-bottom:12px}}summary{{cursor:pointer;padding:14px 0;min-height:48px}}.gname{{color:{T['strong']};font-size:18px;font-weight:700;margin-right:10px}}.n{{font-size:12.5px;color:{T['muted']};display:inline-block}}
.as{{border-top:1px solid {T['border']};padding:14px 0;overflow-wrap:anywhere;scroll-margin-top:12px}}.as:target{{border-left:3px solid {T['water']};padding-left:12px}}.as strong{{color:{T['strong']};margin-right:8px}}.id{{font-size:12px}}
.cls{{display:inline-block;font-size:12px;border:1px solid;border-radius:99px;padding:1px 9px;margin-right:8px}}.cA{{color:{T['A']}}}.cB{{color:{T['water']}}}.cC{{color:{T['C']}}}.cnone{{color:{T['muted']};border-style:dashed}}
dl{{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:6px 14px;margin:10px 0}}dl div{{min-width:0}}dt{{font-size:12px;color:{T['muted']}}}dd{{margin:0}}
.sub{{font-size:12px;letter-spacing:.1em;text-transform:uppercase;color:{T['quiet']};margin-top:8px}}footer{{color:{T['muted']};font-size:14px}}
"""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>WaterCo — the asset list</title><style>{css}</style></head><body><div class="wrap">
<header><p><a href="index.html">WaterCo, front page</a></p><h1>The asset list</h1>
<p class="lead">What WaterCo has on its asset list in sim week {m['week']}: {_count(len(items))}, {_classes(items)}. Classes: A safety gate, B real redundancy, C can wait. Everything is simulated: the plant is invented.</p></header>
<div id="find" role="search" hidden><div class="find"><div class="q"><label for="q">Search the list</label><input id="q" type="search" autocomplete="off"></div>
<div><label for="place">Place</label><select id="place"><option value="">All</option>{places}</select></div>
<div><label for="cls">Class</label><select id="cls"><option value="">All</option>{classes}</select></div>
<div><label for="type">Type</label><select id="type"><option value="">All</option>{types}</select></div>
<div><label for="clear">Filters</label><button id="clear" type="button">Clear</button></div></div><p id="hits" class="note" role="status"></p></div>
<main>{groups}</main>{other}
<footer><p>Built from the company's own list and its decisions in <a href="{repo_url}">the repository</a>.</p></footer></div>
<script>{SCRIPT}</script></body></html>
"""
