"""The graph viewer (decisions/graph-viewer-acceptance.md). Test numbers follow that list."""
import re
import shutil
from html.parser import HTMLParser
from pathlib import Path

import pytest

from wpc import core, dashboard, graph, graphview, nightrun, ontology, sitepush

from .test_dashboard import make
from .test_package import names
from .test_sitepush import env, g, push_reports, tree  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent
PAGE, PICTURE = (ROOT / graphview.PAGE).read_text(), (ROOT / graphview.PICTURE).read_text()


@pytest.fixture(scope="module")
def views():
    return graphview.pump_view(), graphview.world_view()


def test_1_same_graph(views):
    assert graphview.check(PAGE, *views) == []
    pump, world = views
    o = ontology.load()   # counted again from the file, not through the graph
    assert len(world["nodes"]) == sum(len(o[p]) for p in ("pump_types", "causes", "modes", "jobs", "parts"))
    assert len(world["links"]) == (sum(len(d["modes"]) for d in o["pump_types"].values()) + len(o["modes"]) + sum(len(d["renews"]) + ("part" in d) for d in o["jobs"].values())
                                   + sum(len(d["wears"]) + len(d["at_start"]) + 2 * len(d.get("jobs", [])) for d in o["causes"].values()))
    life = core.alone(graphview.SEED, graphview.DAYS, step_h=1.0, starts=graphview.STARTS)
    whole = graph.build(life)
    assert {k for k in pump["nodes"]} <= set(whole[0]) and all(x in whole[1] for x in pump["links"])
    assert sum(k[0] == "defect" for k in pump["nodes"]) == sum(r["asset_id"] == graphview.ASSET for r in life.truth)
    assert sum(k[0] == "job" for k in pump["nodes"]) == sum(x["asset_id"] == graphview.ASSET for x in life.finished)


def test_1_a_changed_page_is_caught(views):
    node = re.search(r'<g class="node.*?</g>', PAGE)[0]
    link = re.search(r'<path class="link.*?/>', PAGE)[0]
    for wrong in (PAGE.replace(node, "", 1), PAGE.replace(link, "", 1), PAGE.replace(link, link * 2, 1), PAGE.replace(node, node + node.replace('data-node="', 'data-node="x'), 1)):
        assert graphview.check(wrong, *views)


def test_2_never_the_live_run(tmp_path):
    for seed in (nightrun.SEED, str(nightrun.SEED)):
        with pytest.raises(graphview.ViewError, match="own run"):
            graphview.build(seed)
    assert graphview.shown_seed(PAGE) == graphview.SEED != nightrun.SEED
    rep, repo = make(tmp_path / "in", weeks=(1,))
    (repo / graphview.PAGE).parent.mkdir(parents=True)
    for bad in (PAGE.replace('data-seed="101"', f'data-seed="{nightrun.SEED}"'), PAGE.replace('data-seed="101"', "")):
        (repo / graphview.PAGE).write_text(bad)
        with pytest.raises(ValueError, match="live run"):
            dashboard.build(rep, repo, tmp_path / "site")
    assert not (tmp_path / "site" / "graph.html").exists()


def test_2_the_files_are_what_a_new_build_gives():
    page, still = graphview.build()
    assert page == PAGE and still == PICTURE, "run: python -m wpc.graphview"


def test_3_by_role():
    who = names() | {"Per"}
    assert not [n for n in who for text in (PAGE, PICTURE) if re.search(rf"\b{n}\b", text)]
    assert re.search(r"mechanical tech A|combo tech A", PAGE)


def test_4_the_companys_view_has_no_truth_in_it(views):
    pump, _ = views
    drawn = PAGE.split('data-view="pump"')[1].split("</section>")[0]
    for tag in re.findall(r'<(?:g|path) class="(?:node|link)[^>]*>', drawn):
        hidden = ' t"' in tag.split(" ", 2)[2][:12] or re.search(r'class="(node|link) t"', tag)
        if re.search(r'data-node="(cause|defect)|data-(from|to)="(cause|defect)', tag):
            assert hidden, tag
        if 'data-what="done by"' in tag or 'data-what="used"' in tag:
            assert not hidden, tag
    causes = [c for c in ontology.load()["causes"]]
    said = [x for v in pump["nodes"].values() if v["company"] for x in (*v["company"], *v["label"])]
    assert said and not [x for x in said for c in (*causes, "defect", "badly", "kept quiet") if c in x]
    assert ".c{display:none}" in PAGE and "#pump:has(#see-company:checked) .t" in PAGE and 'id="see-company" checked' in PAGE


def test_5_six_questions(views):
    for v in views:
        for k, n in v["nodes"].items():
            for a in (n["company"], n["truth"]):
                assert a is None or (len(a) == 6 and all(isinstance(x, str) and x for x in a)), k
    assert graphview.UNKNOWN in PAGE
    told = [n["truth"] for k, n in views[0]["nodes"].items() if k[0] == "defect"]
    assert sum("misalignment" in t[5] for t in told) == 3 and any(t[5] == graphview.UNKNOWN for t in told)


def test_6_on_a_phone(views):
    room = 360 - 2 * 12   # the page's own margin on each side
    sizes = {float(x) for x in re.findall(r'font-size="([0-9.]+)"', "".join(re.findall(r"<svg.*?</svg>", PAGE, re.S)))}
    assert min(sizes) * room / graphview.W >= 11
    for v in views:
        at, high = graphview.place(v)
        boxes = list(at.values())
        assert all(x - graphview.NW / 2 >= 0 and x + graphview.NW / 2 <= graphview.W and y + h / 2 <= high for x, y, h in boxes)
        assert not [1 for i, (x, y, h) in enumerate(boxes) for x2, y2, h2 in boxes[:i] if abs(x - x2) < graphview.NW and abs(y - y2) < (h + h2) / 2]
    assert "width=device-width" in PAGE and "min-width:0" in PAGE


def test_7_static():
    assert not re.search(r"""(src|href)=["'](https?:)?//|@import|url\((?!#)|fetch\(|XMLHttp""", PAGE)

    class Text(HTMLParser):
        out, skip = "", False

        def handle_starttag(self, tag, attrs):
            self.skip = tag in ("script", "style")

        def handle_endtag(self, tag):
            self.skip = False

        def handle_data(self, data):
            self.out += "" if self.skip else data
    t = Text()
    t.feed(PAGE)
    assert "misalignment" in t.out and "nobody noticed it" in t.out and "Everything as text" in t.out


def test_8_linked_and_published(env, tmp_path):  # noqa: F811
    rep, repo = make(tmp_path / "in2", weeks=(1,))
    dashboard.build(rep, repo, tmp_path / "without")
    assert "graph.html" not in (tmp_path / "without/index.html").read_text()
    (Path(env["repo"]) / graphview.PAGE).parent.mkdir(parents=True)
    shutil.copy(ROOT / graphview.PAGE, Path(env["repo"]) / graphview.PAGE)
    push_reports(env)
    assert sitepush.publish(env["repo"], env["remote"])["result"] == "pushed"
    assert tree(env["remote"], "gh-pages") == [".nojekyll", "assets.html", "graph.html", "index.html"]
    assert g(env["remote"], "show", "gh-pages:graph.html") == PAGE.strip()
    front = g(env["remote"], "show", "gh-pages:index.html")
    story, machinery = front.split("Behind the matrix")
    assert "graph.html" not in story and machinery.count('href="graph.html"') == 1
