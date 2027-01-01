"""The maintenance log as a page: every entry in the published weekly reports, a history per pump and two pictures.

Acceptance: decisions/log-reader-acceptance.md. Read only, and it shows what people wrote, word for word. Built by `dashboard`.
A line that cannot be read stops the build. Nothing here counts, sorts or filters by who wrote.
"""
import html
import re
from collections import Counter
from pathlib import Path

from . import changes, checks, kpi, report

PAGE, LIST, NAMES_FROM = "log.html", "decisions/dated-changes.csv", report.SIGNED
SECTION = re.compile(r"^## Maintenance log, entries written this week: (\d+)$", re.M)
LINE = re.compile(r"- (WO-\d+) (\S+) \((?:([^,()]+), )?(\d{4}-\d\d-\d\dT\d\d:\d\d)(?:, corrects (WO-\d+))?(, written by Copilot)?\): (.+)")
PLANNED, REPAIR, NOTHING = KINDS = ("planned", "repair", "nothing found")
COLOUR = {PLANNED: "#3987e5", REPAIR: "#d95926", NOTHING: "#199e70"}   # checked for colour blindness on the panel; each has its own pattern too
SAY = {PLANNED: "planned work", REPAIR: "repairs", NOTHING: "nothing found"}
E_ = html.escape


def kind(text):
    """What the entry's own words say it was."""
    parts = text.split("; ")
    if parts[0].startswith(checks.JOB + ":") or kpi.PM_FIX & set(parts):
        return PLANNED
    return NOTHING if kpi.NOTHING_FOUND & set(parts) else REPAIR


def parse(text, file, names_from=None):
    """The log entries of one weekly report. A name is kept only from the week the rule about names holds."""
    week, section = re.match(r"# Shift report, sim week (\d+)\n", text), SECTION.search(text)
    if not week or not section:
        raise ValueError(f"{file}: no sim week, or no maintenance log")
    week, out = int(week[1]), []
    lines = [l for l in re.split(r"^## ", text[section.end():], maxsplit=1, flags=re.M)[0].splitlines() if l.strip()]
    for line in lines if lines != ["- none"] else []:
        m = LINE.fullmatch(line)
        if not m:
            raise ValueError(f"{file}: cannot read this line of the log: {line[:120]!r}")
        no, asset, who, when, corrects, copilot, said = m.groups()
        out.append(dict(no=no, asset=asset, who=who if names_from is not None and week >= names_from else None, when=when, corrects=corrects,
                        copilot=bool(copilot), text=said, kind=kind(said), week=week))
    if len(out) != int(section[1]):
        raise ValueError(f"{file}: says {section[1]} log entries and has {len(out)}")
    return week, out


def names_from(repo):
    """The sim week from which a report has a name only for those who sign, or None."""
    return changes.read(repo, LIST).weeks.get(NAMES_FROM) if (Path(repo) / LIST).is_file() else None


def build_model(files, rows, since=None):
    """files = [(name, text)] of the weekly reports, rows = the company's asset list, since = from which week names are by choice."""
    weeks, entries, seen = [], [], {}
    for file, text in files:
        week, got = parse(text, file, since)
        if week in weeks:
            raise ValueError(f"{file}: sim week {week} is there twice")
        weeks.append(week)
        for e in got:
            if e["no"] in seen:
                raise ValueError(f"{file}: {e['no']} is in {seen[e['no']]} too")
            seen[e["no"]] = file
        entries += got
    for e in entries:
        if e["corrects"] and e["corrects"] not in seen:
            raise ValueError(f"{seen[e['no']]}: {e['no']} corrects {e['corrects']}, which is not in the log")
    at = {r["asset_id"]: r for r in rows}
    for e in entries:
        r = at.get(e["asset"], {})
        e["name"], e["station"] = r.get("name", ""), at.get(r.get("parent_id"), {}).get("name", "")
    entries.sort(key=lambda e: (e["when"], e["no"]), reverse=True)
    return dict(weeks=sorted(weeks), entries=entries)


def counts(m):
    """({week: {kind: how many}}, [(asset, repairs)] for two or more). A correction is not one more job."""
    own = [e for e in m["entries"] if not e["corrects"]]
    by_week = {w: Counter(e["kind"] for e in own if e["week"] == w) for w in m["weeks"]}
    back = Counter(e["asset"] for e in own if e["kind"] == REPAIR)
    return by_week, sorted(((a, n) for a, n in back.items() if n > 1), key=lambda x: (-x[1], x[0]))


def _entry(e, first, under=(), listed=()):
    marks = (f' · corrects {e["corrects"]}' if e["corrects"] else "") + (" · written by Copilot" if e["copilot"] else "") + (f' · signed {E_(e["who"])}' if e["who"] else "")
    name = f' <span>{E_(e["name"])}</span>' if e["name"] else ""
    more = f'<ul class="under">{"".join(_entry(u, False) for u in under)}</ul>' if under else ""
    anchor = f' id="{E_(e["asset"])}"' if first else ""
    back = f' <a href="assets.html#{E_(e["asset"])}">on the asset list</a>' if first and e["asset"] in listed else ""
    return (f'<li class="e" data-a="{E_(e["asset"])}" data-s="{E_(e["station"])}" data-d="{e["when"][:10]}"{anchor}>'
            f'<p class="top"><a class="mono" href="#{E_(e["asset"])}">{E_(e["asset"])}</a>{name}{back}</p>'
            f'<p class="said">{E_(e["text"])}</p><p class="meta mono">{e["no"]} · <time datetime="{e["when"]}">{e["when"].replace("T", " ")}</time>{marks}</p>{more}</li>')


def _list(m, listed):
    under = {}
    for e in reversed(m["entries"]):
        if e["corrects"]:
            under.setdefault(e["corrects"], []).append(e)
    seen, out = set(), []

    def tree(e):   # a correction of a correction stands under the first one
        return [x for u in under.get(e["no"], ()) for x in (u, *tree(u))]
    for e in m["entries"]:
        if not e["corrects"]:
            out.append(_entry(e, e["asset"] not in seen, tree(e), listed))
            seen.add(e["asset"])
    return "\n".join(out)


def _back(back, names):
    if not back:
        return '<p class="note">No pump has been repaired twice yet.</p>'
    top = back[0][1]
    row = lambda a, n: (f'<li><a href="#{E_(a)}">{E_(names.get(a) or a)}</a> <span class="mono id">{E_(a)}</span>'
                        f'<span class="line"><span class="bar" style="width:{88 * n / top:.1f}%" aria-hidden="true"></span><strong>{n}</strong><span class="sr"> repairs</span></span></li>')
    more = f'<details><summary>Show {len(back) - 8} more</summary><ol class="bars">{"".join(row(*x) for x in back[8:])}</ol></details>' if len(back) > 8 else ""
    return f'<ol class="bars">{"".join(row(*x) for x in back[:8])}</ol>{more}'


def _weeks(by_week, T):
    if not by_week:
        return '<p class="note">No week yet.</p>'
    top = max(1, *(sum(c.values()) for c in by_week.values()))
    step, left, high, base = 30, 30, 160, 184
    width, y = max(left + step * len(by_week) + 6, 200), lambda n: base - high * n / top
    tick = next(s for s in (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000) if top / s <= 5)
    out = [f'<line x1="{left}" x2="{width}" y1="{y(n):.1f}" y2="{y(n):.1f}" stroke="{T["border"]}"/><text x="{left - 8}" y="{y(n) + 4:.1f}" text-anchor="end">{n}</text>' for n in range(0, top + 1, tick)]
    for i, (w, c) in enumerate(by_week.items()):
        x, at = left + step * i + 6, 0
        said = ", ".join(f"{c[k]} {SAY[k]}" for k in KINDS)
        out.append(f'<g class="col"><title>Week {w}: {said}</title><rect x="{x - 5}" y="16" width="{step - 2}" height="{base - 16}" fill="transparent"/>')
        for k in KINDS:
            if c[k]:
                h = y(at) - y(at + c[k])
                out += [f'<rect x="{x}" y="{y(at + c[k]) + 1:.1f}" width="18" height="{max(h - 2, 1):.1f}" rx="2" fill="{f}"/>' for f in (COLOUR[k], f"url(#p{KINDS.index(k)})")]
                at += c[k]
        out.append(f'<text x="{x + 9}" y="{y(at) - 5:.1f}" text-anchor="middle" class="cap">{at}</text>')
        if len(by_week) <= 16 or w % 4 == 1:
            out.append(f'<text x="{x + 9}" y="{base + 16}" text-anchor="middle">{w}</text>')
        out.append("</g>")
    say = "Entries by week: " + "; ".join(f"week {w}: " + ", ".join(f"{c[k]} {SAY[k]}" for k in KINDS) for w, c in by_week.items())
    key = "".join(f'<li><svg width="16" height="16" aria-hidden="true"><rect width="16" height="16" rx="3" fill="{COLOUR[k]}"/><rect width="16" height="16" rx="3" fill="url(#p{n})"/></svg> {SAY[k].capitalize()}</li>' for n, k in enumerate(KINDS))
    total = Counter()
    for c in by_week.values():
        total.update(c)
    cells = lambda c: "".join(f"<td>{c[k]}</td>" for k in KINDS) + f"<td>{sum(c.values())}</td>"
    head = "".join(f'<th scope="col">{SAY[k].capitalize()}</th>' for k in KINDS)
    return (f'<ul class="key">{key}</ul><div class="scroll" tabindex="0" role="group" aria-label="Entries by week, scrolls sideways"><svg width="{width}" height="206" viewBox="0 0 {width} 206" role="img" aria-label="{E_(say)}">'
            f'<defs><pattern id="p0" width="4" height="4" patternUnits="userSpaceOnUse"></pattern>'
            f'<pattern id="p1" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="2" height="6" fill="{T["ground"]}"/></pattern>'
            f'<pattern id="p2" width="6" height="6" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="1.3" fill="{T["ground"]}"/></pattern></defs>{"".join(out)}</svg></div>'
            f'<p class="note">The number is the sim week the entry was written in. From the bottom: planned work, repairs, nothing found.</p>'
            f'<details><summary>The numbers as a table</summary><div class="scroll" tabindex="0" role="group" aria-label="Table, scrolls sideways"><table><thead><tr><th scope="col">Week</th>{head}<th scope="col">All</th></tr></thead><tbody>'
            + "".join(f'<tr><th scope="row">{w}</th>{cells(c)}</tr>' for w, c in by_week.items()) + f'<tr><th scope="row">All</th>{cells(total)}</tr></tbody></table></div></details>')


SCRIPT = """
(function(){
var $=function(i){return document.getElementById(i)},q=$('q'),a=$('pump'),s=$('station'),f=$('from'),t=$('to'),all=[].slice.call(document.querySelectorAll('#log>li')).map(function(li){
 var own=[li].concat([].slice.call(li.querySelectorAll('.e')));
 return {li:li,a:own.map(function(x){return x.dataset.a}),s:own.map(function(x){return x.dataset.s}),d:own.map(function(x){return x.dataset.d}),n:own.length,x:(li.textContent+' '+li.dataset.s).toLowerCase()}});
function show(){
 var w=q.value.toLowerCase().split(/\\s+/).filter(Boolean),n=0;
 all.forEach(function(e){
  var ok=(!a.value||e.a.indexOf(a.value)>=0)&&(!s.value||e.s.indexOf(s.value)>=0)&&e.d.some(function(d){return(!f.value||d>=f.value)&&(!t.value||d<=t.value)})&&w.every(function(k){return e.x.indexOf(k)>=0});
  e.li.hidden=!ok;if(ok)n+=e.n});
 $('hits').textContent=n?n+(n==1?' entry':' entries'):'No entry matches. Take away a word or a filter.';
 $('title').textContent=a.value?'History: '+a.options[a.selectedIndex].text:'All entries'}
function address(){var h=decodeURIComponent(location.hash.slice(1));
 for(var i=0;i<a.options.length;i++)if(h&&a.options[i].value===h){q.value=s.value=f.value=t.value='';a.value=h;show();$('title').scrollIntoView();return}
 if(!h){a.value='';show()}}
a.addEventListener('change',function(){history.replaceState(null,'',a.value?'#'+a.value:location.pathname+location.search);show()});
[q,s,f,t].forEach(function(e){e.addEventListener('input',show)});
$('clear').addEventListener('click',function(){q.value=a.value=s.value=f.value=t.value='';history.replaceState(null,'',location.pathname+location.search);show();q.focus()});
addEventListener('hashchange',address);
$('find').hidden=false;show();address()})();
"""


def render(m, T, repo_url, listed=()):
    by_week, back = counts(m)
    names = {e["asset"]: e["name"] for e in m["entries"]}
    pumps = sorted(names, key=lambda a: ((names[a] or a).lower(), a))
    stations = sorted({e["station"] for e in m["entries"]} - {""})
    opt = lambda v, t: f'<option value="{E_(v)}">{E_(t)}</option>'
    n = len(m["entries"])
    css = f"""
:root{{color-scheme:dark}}*{{box-sizing:border-box}}[hidden]{{display:none!important}}
body{{margin:0;background:{T['ground']};color:{T['text']};font:16px/1.5 Inter,system-ui,-apple-system,'Segoe UI',sans-serif}}
.wrap{{max-width:1280px;margin:0 auto;padding:24px;display:flex;flex-direction:column;gap:28px}}.mono{{font-family:'JetBrains Mono',ui-monospace,Menlo,monospace}}
h1,h2{{font-family:'Space Grotesk',Inter,system-ui,sans-serif;color:{T['strong']};margin:0}}h1{{font-size:clamp(28px,5vw,44px);line-height:1.1}}h2{{font-size:22px;margin-bottom:12px;overflow-wrap:anywhere}}
.panel{{background:{T['panel']};border:1px solid {T['border']};border-radius:18px;padding:22px;min-width:0}}.row{{display:flex;flex-wrap:wrap;gap:28px}}.row>*{{flex:1 1 340px}}
a{{color:{T['water']}}}p{{margin:0}}.lead{{margin:12px 0 0;max-width:65ch}}.note{{font-size:13.5px;color:{T['muted']};margin:8px 0 0}}ul,ol{{list-style:none;padding:0;margin:0}}
.find{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:14px;margin-bottom:16px}}.find .q{{grid-column:1/-1}}label{{display:block;font-size:13.5px;color:{T['muted']};margin-bottom:4px}}
input,select,button{{width:100%;min-height:44px;font:inherit;color:{T['text']};background:{T['ground']};border:1px solid {T['quiet']};border-radius:10px;padding:8px 12px}}button{{cursor:pointer;color:{T['water']}}}
:focus-visible{{outline:2px solid {T['water']};outline-offset:2px}}
#log{{display:flex;flex-direction:column}}.e{{border-top:1px solid {T['border']};padding:14px 0;overflow-wrap:anywhere;scroll-margin-top:16px}}.said{{color:{T['strong']};margin:2px 0;white-space:pre-wrap}}.meta{{font-size:12.5px;color:{T['muted']}}}.under{{margin:10px 0 0 14px;padding-left:12px;border-left:2px solid {T['quiet']}}}
.bars{{display:flex;flex-direction:column;gap:12px}}.id{{font-size:12px;color:{T['muted']};overflow-wrap:anywhere}}.line{{display:flex;align-items:center;gap:8px}}.bar{{height:14px;background:{COLOUR[REPAIR]};border-radius:0 4px 4px 0}}
.key{{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:14px;margin-bottom:10px}}.key li{{display:flex;gap:6px;align-items:center}}.scroll{{overflow-x:auto}}svg text{{fill:{T['muted']};font-size:12px}}svg text.cap{{fill:{T['text']}}}.col:hover .cap{{font-weight:700}}
summary{{cursor:pointer;color:{T['water']};font-size:14px;margin:12px 0}}table{{border-collapse:collapse;font-size:14px}}th,td{{text-align:right;padding:4px 12px;border-bottom:1px solid {T['border']}}}th:first-child{{text-align:left}}
.sr{{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}}footer{{color:{T['muted']};font-size:14px}}
"""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>WaterCo — the maintenance log</title><style>{css}</style></head><body><div class="wrap">
<header><p><a href="index.html">WaterCo, front page</a></p><h1>The maintenance log</h1>
<p class="lead">What the maintenance team wrote, word for word, from the weekly shift reports. {n} {'entry' if n == 1 else 'entries'} so far, newest first. Everything is simulated: the plant and the people are invented.</p></header>
<div class="row"><section class="panel" aria-labelledby="b"><h2 id="b">Which pumps come back</h2>{_back(back, names)}<p class="note">Repairs in the log, for pumps with two or more. Pick a pump to see its history.</p></section>
<section class="panel" aria-labelledby="w"><h2 id="w">Planned work against repairs</h2>{_weeks(by_week, T)}</section></div>
<section class="panel" aria-labelledby="title"><h2 id="title">All entries</h2>
<div id="find" role="search" hidden><div class="find"><div class="q"><label for="q">Search the log</label><input id="q" type="search" autocomplete="off"></div>
<div><label for="pump">Pump</label><select id="pump"><option value="">All</option>{"".join(opt(a, f"{names[a]} ({a})" if names[a] else a) for a in pumps)}</select></div>
<div><label for="station">Station</label><select id="station"><option value="">All</option>{"".join(opt(s, s) for s in stations)}</select></div>
<div><label for="from">From</label><input id="from" type="date"></div><div><label for="to">To</label><input id="to" type="date"></div>
<div><label for="clear">Filters</label><button id="clear" type="button">Clear</button></div></div><p id="hits" class="note" role="status"></p></div>
<ul id="log">
{_list(m, listed)}
</ul></section>
<footer><p>Built from the published reports in <a href="{repo_url}">the repository</a>. A name is shown only when the writer chose to sign.</p></footer></div>
<script>{SCRIPT}</script></body></html>
"""
