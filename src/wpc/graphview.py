"""The graphs to look at: what can be, and what happened to one pump in a demo life. Reads a run, is never read by one.

`python -m wpc.graphview` writes docs/graph/graph.html and docs/graph/pump.svg. Checks: decisions/graph-viewer-acceptance.md.
The truth of WaterCo's own run is for nobody to see, so the live seed is refused.
"""
import html
import re
import textwrap
from collections import Counter
from pathlib import Path

from . import company, core, graph, nightrun, ontology, worklog

PAGE, PICTURE = "docs/graph/graph.html", "docs/graph/pump.svg"
SEED, DAYS, ASSET = 101, 365, "WC1-PL-HL-HLP04"   # the demo life
STARTS = {s: 0.0 for s in core.STEPS if s not in ("luck", "stops")}   # on the shared dice and without the later stops, so that the page people have seen stays the same life
ASKS = ("What", "Where", "When", "Who", "How", "Why")
UNKNOWN = "not known"
C = {"ground": "#081219", "panel": "#0F1E29", "border": "#1E3442", "text": "#E6EEF3", "muted": "#A9BCC8", "line": "#5E7684", "pick": "#7FD6F2"}
KIND = {"pump": "#7FD6F2", "pump type": "#7FD6F2", "cause": "#FFB06B", "defect": "#FF8F8F", "mode": "#FF8F8F", "job": "#5EE0A0", "person": "#C9A7FF", "part": "#9DB2C0"}
COMPANY = ("pump", "job", "person", "part")   # what the company can see; of the links only who did a job and what it used
SEEN = ("done by", "used")
W, FONT, NW = 360, 12, 80
HEAD_T = ' class="t"'
E_ = html.escape


class ViewError(ValueError):
    pass


def key(k):
    return re.sub(r"[^a-z0-9]+", "-", "-".join(map(str, k)).lower()).strip("-")


def day(h):
    return f"day {int(h // 24) + 1}"


def listed(words):
    words = list(dict.fromkeys(words))
    return ", ".join(words[:-1]) + " and " + words[-1] if len(words) > 1 else "".join(words)


# ---------- the two graphs, with a label and six answers for each node
def pump_view(seed=SEED, days=DAYS, asset=ASSET):
    """{nodes: {id: dict(kind, label, company, truth)}, links: [(id, what, id, hour)]}; an answer set is six texts or None."""
    if int(seed) == nightrun.SEED:
        raise ViewError(f"seed {seed} is WaterCo's own run, and its truth is for nobody to see")
    co = company.load()
    life = core.alone(int(seed), days, co=co, step_h=1.0, starts=STARTS)
    nodes, links = graph.one_pump(*graph.build(life), asset)
    links = sorted(links, key=lambda x: x[3])
    role, count = {}, Counter()

    def who(name):
        """A person by role and a letter; anything that is not a person as it stands."""
        row = co.person(name) if name in co.crew else None
        if row is None:
            return name
        if name not in role:
            r = row["role"]
            if r == "tech":
                r = "combo tech" if row["mechanical"] == row["electrical"] else ("mechanical tech" if row["mechanical"] == "yes" else "electrical tech")
            role[name] = f"{r} {'ABCDEFGH'[count[r]]}"
            count[r] += 1
        return role[name]
    name = company.load().plant.names[asset]
    sign = lambda t: life.o["modes"][t]["sign"]["text"]
    of = {j: d for d, what, j, _ in links if what == "repaired by"}   # job -> its defect
    behind = lambda d: [a[1] if a[0] == "cause" else "an earlier job" for a, what, b, _ in links if b == d and what in ("caused", "left behind")]
    out = {}
    for k in sorted(nodes, key=lambda k: min((h for a, _, b, h in links if k in (a, b)), default=0.0)):
        kind, mine = k[0], [x for x in links if k in (x[0], x[2])]
        firm = None
        if kind == "pump":
            label, first = [name], len([1 for x in nodes if x[0] == "job"])
            firm = [name, name, f"one year, {days} days", UNKNOWN, f"{first} jobs", UNKNOWN]
            true = [*firm[:4], f"{first} jobs and {len([1 for x in nodes if x[0] == 'defect'])} defects", UNKNOWN]
        elif kind == "job":
            x = nodes[k]["job"]
            title = {"PM": "PM", "check": "check"}.get(x["kind"]) or life.o["modes"][x["kind"]]["repaired_by"]
            told, by, said = next((h, p, w) for s, h, p, w in x["states"] if s == "reported")
            label = [title, day(x["states"][-1][1])]
            how = f"{x['spent']:.1f} hours of work" + (f", with a {x['part']}" if x.get("part") else "") + (", called in" if x["called_in"] else "")
            firm = [title, name, f"told on {day(told)}, done on {day(x['states'][-1][1])}", f"{who(x['states'][-1][2])}; told by {who(by)}", how, said]
            true = list(firm)
            if k in of:
                rec = nodes[of[k]]["rec"]
                true[4] += f"; the work was done {'badly' if rec['quality'] == 'poor' else 'well'}"
                true[5] = f"{said}: a {rec['type']} defect" + (f", caused by {listed(behind(of[k]))}" if behind(of[k]) else "")
            after = [f"{what} {b[1] if b[0] == 'cause' else 'a new defect'}" for a, what, b, _ in links if a == k and what in ("left behind", "put right")]
            true[4] += "; " + listed(after) if after else ""
        elif kind == "defect":
            r = nodes[k]["rec"]
            label = [r["type"], day(r["onset_h"])]
            saw = [f"{what[:-3]} by {who(b[1])} on {day(h)}" for a, what, b, h in mine if a == k and what in ("reported by", "kept quiet by")]
            true = [f"{r['type']} defect", name, f"began on {day(r['onset_h'])}" + (f", stopped the pump on {day(r['fail_h'])}" if r["fail_h"] is not None else ", did not stop the pump"),
                    listed(saw) if saw else UNKNOWN, f"shows as {sign(r['type'])}", listed(behind(k)) or UNKNOWN]
        elif kind == "cause":
            gave = [nodes[b]["rec"]["type"] for a, what, b, _ in links if a == k and what == "caused"]
            ends = [h for a, what, b, h in links if b == k and what == "put right"]
            came = [h for a, what, b, h in links if b == k and what == "left behind"]
            label = [k[1]]
            true = [k[1], name, (f"from {day(came[0])}" if came else "there from the start") + (f", put right on {day(ends[-1])}" if ends else ", still there at the end of the year"),
                    "nobody noticed it" if not ends else UNKNOWN, f"behind {len(gave)} defects: {listed(gave)}", "a job left it behind" if came else UNKNOWN]
        else:
            hours = [h for *_, h in mine]
            when = day(hours[0]) + (f" to {day(hours[-1])}" if day(hours[-1]) != day(hours[0]) else "")
            n = Counter(what for _, what, _, _ in mine)
            if kind == "person":
                label = [who(k[1])]
                did = f"did {n['done by']} job{'s' * (n['done by'] != 1)}" if n["done by"] else ""
                firm = [label[0], name, when, label[0], did, UNKNOWN] if did else None
                told = [f"{'reported' if w == 'reported by' else 'saw and kept quiet about'} {n[w]} defect{'s' * (n[w] != 1)}" for w in ("reported by", "kept quiet by") if n[w]]
                true = [label[0], name, when, label[0], listed([x for x in (did, *told) if x]), UNKNOWN]
            else:
                label = [k[1]]
                firm = [k[1], name, when, UNKNOWN, f"{n['used']} used", UNKNOWN]
                true = list(firm)
        out[k] = dict(kind=kind, label=label, company=firm, truth=true)
    return dict(name="pump", nodes=out, links=links, source=(nodes, links), seed=int(seed), days=days, title=name)


def world_view(onto=None):
    o = onto or ontology.load()
    nodes, links = graph.possible(o)
    out = {}
    for k, d in nodes.items():
        kind, name = k
        to = lambda what: [b[1] for a, w, b in links if a == k and w == what]
        fro = lambda what: [a[1] for a, w, b in links if b == k and w == what]
        if kind == "pump type":
            a = [name, UNKNOWN, UNKNOWN, d.get("skill") and f"somebody with the skill {d['skill']}" or UNKNOWN, f"can have: {listed(to('can have'))}", f"what can sit in it: {listed(fro('can sit in'))}"]
        elif kind == "mode":
            lo, hi = d["develops_days"]
            a = [f"{name} defect", listed(fro("can have")), f"typical life {d['life_days']} days of running; develops over {lo} to {hi} days", f"can be noticed by: {listed(d['sign']['seen_by'])}",
                 f"shows as {d['sign']['text']}" + ("; stops the pump" if d["stops_the_pump"] else "; the pump keeps running"), f"wear, faster with {listed(fro('wears'))}" if fro("wears") else "wear"]
        elif kind == "job":
            a = [name, UNKNOWN, UNKNOWN, f"a tech with the skill {d['skill']}", f"about {d['hours']} hours" + (f", with a {d['part']}" if "part" in d else ""), f"renews {listed(to('renews'))}"]
        elif kind == "part":
            d = company.load().plant.parts[name]   # what a supplier does differs between plants; this page shows WaterCo's
            lo, hi = map(int, d["lead_days"])
            a = [name, UNKNOWN, f"arrives {lo} to {hi} days after the order; the supplier says {d['promised_days']:g}", UNKNOWN, UNKNOWN, f"needed for {listed(fro('uses'))}"]
        else:
            a = [name, listed(to("can sit in")), UNKNOWN, UNKNOWN, f"wears {listed(to('wears'))} faster: {d['life_left']:.0%} of the life is left", f"a job done badly can leave it behind: {listed(fro('can leave behind'))}" if fro("can leave behind") else UNKNOWN]
        out[k] = dict(kind=kind, label=[name], company=None, truth=a)
    return dict(name="world", nodes=out, links=[(*x, None) for x in links], source=(nodes, links))


# ---------- the drawing
def lines(label, chars=11):
    return [w for part in label for w in textwrap.wrap(part, chars, break_long_words=False)]


def place(view):
    """{node: (x, y, height)} and the height of the drawing."""
    at, size = {}, {k: 16 * len(lines(v["label"])) + 12 for k, v in view["nodes"].items()}
    if view["name"] == "world":
        y = 30
        for kind in ("cause", "pump type", "mode", "job", "part"):
            row = [k for k in view["nodes"] if k[0] == kind]
            n = 4 if len(row) == 4 else 3
            for r in range(0, len(row), n):
                some = row[r:r + n]
                h = max(size[k] for k in some)
                for i, k in enumerate(some):
                    at[k] = (W * (i + 0.5) / len(some), y + h / 2, size[k])
                y += h + 14
            y += 48
        return at, y - 46
    lane, y = {"cause": 45, "defect": 135, "pump": 135, "job": 225, "person": 315, "part": 315}, 46
    order = sorted((k for k in view["nodes"] if k[0] in ("defect", "job")), key=lambda k: (view["source"][0][k]["rec"]["onset_h"] if k[0] == "defect" else view["source"][0][k]["job"]["states"][-1][1]))
    for k in [k for k in view["nodes"] if k[0] == "pump"] + order:
        at[k] = (lane[k[0]], y + size[k] / 2, size[k])
        y += size[k] + 12
    side = {"cause": 46, "person": 46}
    for k in [k for k in view["nodes"] if k not in at]:
        near = min(at[j][1] for a, _, b, _ in view["links"] if k in (a, b) for j in (a, b) if j in at)
        col = "cause" if k[0] == "cause" else "person"
        side[col] = max(side[col], near - size[k] / 2)
        at[k] = (lane[k[0]], side[col] + size[k] / 2, size[k])
        side[col] += size[k] + 12
    return at, max(y, *side.values()) + 4


def path(a, b, n):
    """From the edge of one box to the edge of another; n bends links between the same two apart."""
    (x1, y1, h1), (x2, y2, h2) = a, b
    if abs(x1 - x2) < 1 and abs(y1 - y2) > 1 or abs(y1 - y2) > (h1 + h2) / 2 + 8 and abs(x1 - x2) < NW:
        if abs(x1 - x2) < 1 and x1 == 135:   # down the same lane: round the left side
            return f"M{x1 - NW / 2:.0f} {y1:.0f}C{x1 - NW / 2 - 22:.0f} {y1:.0f} {x2 - NW / 2 - 22:.0f} {y2:.0f} {x2 - NW / 2 - 2:.0f} {y2:.0f}"
    if abs(y1 - y2) > (h1 + h2) / 2 and (abs(x1 - x2) < NW or a[2] and n is not None and n[1]):
        s = 1 if y2 > y1 else -1
        p, q, m = y1 + s * h1 / 2, y2 - s * (h2 / 2 + 2), n[0] * 12
        return f"M{x1 + m:.0f} {p:.0f}C{x1 + m:.0f} {(p + q) / 2:.0f} {x2 + m:.0f} {(p + q) / 2:.0f} {x2 + m:.0f} {q:.0f}"
    s = 1 if x2 > x1 else -1
    p, q, m = x1 + s * NW / 2, x2 - s * (NW / 2 + 2), n[0] * 6
    return f"M{p:.0f} {y1 + m:.0f}C{(p + q) / 2:.0f} {y1 + m:.0f} {(p + q) / 2:.0f} {y2 + m:.0f} {q:.0f} {y2 + m:.0f}"


def drawing(view, still=False):
    at, high = place(view)
    seen, out = Counter(), []
    top = 40 if still else 0
    for a, what, b, _ in view["links"]:
        pair = frozenset((a, b))
        d = path(at[a], at[b], (seen[pair], view["name"] == "world"))
        seen[pair] += 1
        t = "" if what in SEEN else " t"
        out.append(f'<path class="link{t}" data-from="{key(a)}" data-what="{what}" data-to="{key(b)}" d="{d}" fill="none" stroke="{C["line"]}" stroke-width="1.2" stroke-opacity=".55" marker-end="url(#{view["name"]}-tip)"/>')
    for k, v in view["nodes"].items():
        x, y, h = at[k]
        t = "" if v["company"] else " t"
        text = "".join(f'<tspan x="{x:.0f}" y="{y - 8 * (len(lines(v["label"])) - 1) + 16 * i + 4:.0f}">{E_(w)}</tspan>' for i, w in enumerate(lines(v["label"])))
        out.append(f'<g class="node{t}" id="{view["name"]}-{key(k)}" data-node="{key(k)}" tabindex="0" role="button" aria-label="{E_(v["kind"] + ": " + ", ".join(v["label"]))}">'
                   f'<rect x="{x - NW / 2:.0f}" y="{y - h / 2:.0f}" width="{NW}" height="{h}" rx="9" fill="{C["panel"]}" stroke="{KIND[v["kind"]]}" stroke-width="1.6"/>'
                   f'<text text-anchor="middle" font-size="{FONT}" fill="{C["text"]}">{text}</text></g>')
    heads = [("cause", 45), ("defect", 135), ("job", 225), ("who, what with", 315)] if view["name"] == "pump" else []
    out += [f'<text x="{x}" y="{18}" text-anchor="middle" font-size="{FONT}" fill="{KIND.get(n, C["muted"])}"{HEAD_T if n in ("cause", "defect") else ""}>{n}</text>' for n, x in heads]
    size = f'width="{W * 2}" height="{(high + top) * 2:.0f}" ' if still else ""
    head = (f'<rect width="{W}" height="{high + top:.0f}" fill="{C["ground"]}"/><text x="14" y="24" font-size="14" fill="{C["text"]}">{E_(view["title"])}: a demo life, not WaterCo\'s own</text><g transform="translate(0 {top})">'
            if still else "")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" {size}viewBox="0 0 {W} {high + top:.0f}" font-family="Inter,system-ui,-apple-system,sans-serif" role="group" aria-label="{"What happened to " + E_(view["title"]) if view["name"] == "pump" else "What can be"}">'
            f'<defs><marker id="{view["name"]}-tip" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L8 4L0 8z" fill="{C["line"]}"/></marker></defs>'
            + head + "".join(out) + ("</g>" if still else "") + "</svg>")


# ---------- the page
def answers(view):
    def six(a, cls):
        return f'<dl class="{cls}">' + "".join(f"<div><dt>{q}</dt><dd>{E_(x or UNKNOWN)}</dd></div>" for q, x in zip(ASKS, a, strict=True)) + "</dl>"
    out = []
    for k, v in view["nodes"].items():
        both = view["name"] == "pump"
        out.append(f'<article id="about-{view["name"]}-{key(k)}" class="{"" if v["company"] or not both else "t"}"><h3>{E_(", ".join(v["label"]))} <small>{v["kind"]}</small></h3>'
                   + (six(v["company"], "c") if v["company"] else "") + six(v["truth"], "t" if both else "") + "</article>")
    return f'<details><summary>Everything as text</summary>{"".join(out)}</details>'


CSS = f"""
:root{{color-scheme:dark}}*{{box-sizing:border-box}}body{{margin:0;background:{C['ground']};color:{C['text']};font:16px/1.5 Inter,system-ui,-apple-system,'Segoe UI',sans-serif}}
main{{max-width:1040px;margin:0 auto;padding:20px 12px 24px}}h1{{font-size:28px;line-height:1.15;margin:0 0 8px}}h2{{font-size:22px;margin:36px 0 6px}}h3{{font-size:16px;margin:0 0 6px}}small{{color:{C['muted']};font-weight:400}}
p{{max-width:62ch;margin:6px 0}}a,summary{{color:{C['pick']}}}summary{{cursor:pointer;padding:12px 0}}svg{{display:block;width:100%;max-width:560px;height:auto}}
.switch{{display:flex;gap:8px;flex-wrap:wrap;margin:14px 0;border:0;padding:0}}.switch label{{border:1px solid {C['border']};border-radius:99px;padding:9px 16px;cursor:pointer}}.switch label:has(:checked){{background:{C['pick']};color:{C['ground']}}}
.switch label:has(:focus-visible){{outline:2px solid {C['text']}}}.switch input{{position:absolute;opacity:0}}
#pump:has(#see-company:checked) .t,#pump:has(#see-truth:checked) .c{{display:none}}
.node{{cursor:pointer;outline:none}}.node:focus-visible rect{{stroke-width:3}}.picked .node:not(.near),.picked .link:not(.near){{opacity:.18}}.picked .link.near{{stroke:{C['pick']};stroke-opacity:1}}
article{{border-top:1px solid {C['border']};padding:12px 0}}dl{{margin:0;font-size:15px}}dl div{{display:flex;gap:10px}}dt{{flex:0 0 58px;color:{C['muted']}}}dd{{margin:0;min-width:0;overflow-wrap:anywhere}}
.card{{position:sticky;bottom:0;background:{C['panel']};border:1px solid {C['border']};border-radius:14px 14px 0 0;padding:12px 14px;max-height:46vh;overflow:auto}}.card article{{border:0;padding:0}}.card:empty{{display:none}}
@media (min-width:900px){{.two{{display:grid;grid-template-columns:560px 1fr;gap:28px;align-items:start}}.card{{top:16px;bottom:auto;border-radius:14px}}}}
"""
JS = """
for (const v of document.querySelectorAll('section[data-view]')) {
  const svg = v.querySelector('svg'), card = v.querySelector('.card');
  const clear = () => { svg.classList.remove('picked'); card.replaceChildren(); svg.querySelectorAll('.near').forEach(e => e.classList.remove('near')); };
  const pick = g => {
    clear(); svg.classList.add('picked'); g.classList.add('near'); const id = g.dataset.node;
    for (const l of svg.querySelectorAll('.link')) if ([l.dataset.from, l.dataset.to].includes(id) && getComputedStyle(l).display !== 'none') {
      l.classList.add('near'); for (const n of [l.dataset.from, l.dataset.to]) svg.querySelector('[data-node="' + n + '"]').classList.add('near');
    }
    const a = document.getElementById('about-' + g.id).cloneNode(true); a.removeAttribute('id'); card.replaceChildren(a);
  };
  svg.addEventListener('click', e => { const g = e.target.closest('.node'); g ? pick(g) : clear(); });
  svg.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(e.target.closest('.node')); } });
  v.querySelectorAll('input').forEach(i => i.addEventListener('change', clear));
}
"""


def render(pump, world):
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Behind the matrix: the graphs</title><style>{CSS}</style></head>
<body data-seed="{pump['seed']}"><main><p><a href="index.html">WaterCo</a> · behind the matrix</p>
<h1>Why did it fail again?</h1>
<p>The simulation links everything that happens to a pump. This is <strong>a demo life</strong>: another run (seed {pump['seed']}, one year) with the same kind of pumps and techs. WaterCo's own truth is not shown anywhere.</p>
<section id="pump" data-view="pump"><h2>{E_(pump['title'])}, from the first day to the last</h2>
<p>Time goes downwards. Tap a box to see what is known about it.</p>
<fieldset class="switch"><label><input type="radio" name="see" id="see-company" checked> What the company sees</label><label><input type="radio" name="see" id="see-truth"> The truth</label></fieldset>
<div class="two">{drawing(pump)}<div class="card" aria-live="polite"></div></div>{answers(pump)}</section>
<section id="world" data-view="world"><h2>What can be</h2>
<p>Every pump type, cause, failure, job and part the simulation knows, from top to bottom: causes, pump types, failures, jobs, parts. All of it is invented.</p>
<div class="two">{drawing(world)}<div class="card" aria-live="polite"></div></div>{answers(world)}</section>
</main><script>{JS}</script></body></html>
"""


def check(page, *views):
    """Problems with a page against the graphs it was built from; empty means the same graph."""
    bad = []
    for v in views:
        nodes, links = v["source"]
        part = page.split(f'data-view="{v["name"]}"')[1].split("</svg>")[0]
        drawn = Counter(re.findall(r'data-node="([^"]+)"', part)), Counter(re.findall(r'data-from="([^"]+)" data-what="([^"]+)" data-to="([^"]+)"', part))
        real = Counter(key(k) for k in nodes), Counter((key(x[0]), x[1], key(x[2])) for x in links)
        bad += [f"{v['name']}: {n} {what}: {m} drawn, {r} in the graph" for what, d, g in (("node", drawn[0], real[0]), ("link", drawn[1], real[1]))
                for n in sorted({*d, *g}, key=str) if (m := d[n]) != (r := g[n])]
    return bad


def shown_seed(page):
    """The seed a page says it shows; refuses the live one, and a page that does not say."""
    m = re.search(r'<body data-seed="(\d+)">', page)
    if not m or int(m[1]) == nightrun.SEED:
        raise ViewError("the graph page shows the live run or does not say which run it shows")
    return int(m[1])


def build(seed=SEED):
    pump, world = pump_view(seed), world_view()
    page = render(pump, world)
    if bad := check(page, pump, world):
        raise ViewError("; ".join(bad))
    shown_seed(page)
    return page, drawing(pump, still=True) + "\n"


def main():
    page, still = build()
    for name, text in ((PAGE, page), (PICTURE, still)):
        out = ontology.ROOT / name
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text)
        print(f"wrote {name} ({len(text) // 1024} kB)")


if __name__ == "__main__":
    main()
