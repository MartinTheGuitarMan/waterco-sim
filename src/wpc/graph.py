"""What happened to every pump, linked: cause, defect, who noticed it, job, person, part, next defect.

Built from what the core wrote down, after the fact. The core never reads it. It holds the truth, so it is never
published. Nodes are {id: facts}, links are (from, what, to, hour).
"""


def build(core):
    nodes, links, last, jobs = {}, [], {}, {}

    def node(key, **facts):
        nodes.setdefault(key, facts)
        return key
    for n, rec in enumerate(sorted(core.truth, key=lambda r: r["onset_h"])):
        pump = node(("pump", rec["asset_id"]))
        d = node(("defect", n), rec=rec)
        links.append((pump, "had", d, rec["onset_h"]))
        for c in rec.get("causes", []):
            cause = node(("cause", c, rec["asset_id"]))
            links.append((cause, "caused", d, rec["onset_h"]))
        for c in rec.get("causes", []):
            before = last.get((rec["asset_id"], c))
            if before:
                links.append((before, "came back as", d, rec["onset_h"]))
            last[rec["asset_id"], c] = d
        if "job" in rec:
            jobs[id(rec["job"])] = d
    where = {id(nodes[k]["rec"]): k for k in nodes if k[0] == "defect"}
    for s in core.sights:
        if s["what"] in ("reported", "kept quiet"):
            links.append((where[id(s["defect"])], s["what"] + " by", node(("person", s["person"])), s["t"]))
    done = {}
    for n, x in enumerate(core.finished):
        j, end = node(("job", n), job=x), x["states"][-1][1]
        done[x["asset_id"], round(end, 2)] = j
        if x["defect"]:
            links.append((where[id(x["defect"]["rec"])], "repaired by", j, end))
        links.append((j, "done by", node(("person", x["states"][-1][2])), end))
        if x.get("part"):
            links.append((j, "used", node(("part", x["part"])), x["got_part"]))
    for k in [k for k in nodes if k[0] == "defect"]:
        rec = nodes[k]["rec"]
        j = done.get((rec["asset_id"], rec["onset_h"])) if rec["planted"] else None
        if j:
            links.append((j, "left behind", k, rec["onset_h"]))
    for e in core.cause_log:
        j = done.get((e["asset_id"], round(e["t"], 2)))
        if j:
            links.append((j, "left behind" if e["what"] == "came" else "put right", node(("cause", e["cause"], e["asset_id"])), e["t"]))
    return nodes, links


def why(nodes, links, defect):
    """The true answer to "why did this fail again?": the causes behind a defect and the earlier defects they gave."""
    causes = [a for a, what, b, _ in links if b == defect and what in ("caused", "left behind")]
    chain, at = [], defect
    while at is not None:
        at = next((a for a, what, b, _ in links if b == at and what == "came back as"), None)
        if at:
            chain.append(at)
    return causes, chain[::-1]


def possible(onto):
    """What can be: the ontology as a graph. Nodes are {id: facts}, links are (from, what, to)."""
    nodes = {(kind, name): d for kind, part in (("pump type", "pump_types"), ("cause", "causes"), ("mode", "modes"), ("job", "jobs"), ("part", "parts"))
             for name, d in (onto[part].items() if isinstance(onto[part], dict) else ((x, {}) for x in onto[part]))}
    links = [(("pump type", t), "can have", ("mode", m)) for t, d in onto["pump_types"].items() for m in d["modes"]]
    links += [(("mode", m), "is repaired by", ("job", d["repaired_by"])) for m, d in onto["modes"].items()]
    for j, d in onto["jobs"].items():
        links += [(("job", j), "renews", ("mode", m)) for m in d["renews"]]
        links += [(("job", j), "uses", ("part", d["part"]))] if "part" in d else []
    for c, d in onto["causes"].items():
        links += [(("cause", c), "wears", ("mode", m)) for m in d["wears"]]
        links += [(("cause", c), "can sit in", ("pump type", t)) for t in d["at_start"]]
        for j in d.get("jobs", []):
            links += [(("job", j), "can leave behind", ("cause", c)), (("job", j), "can put right", ("cause", c))]
    return nodes, links


def one_pump(nodes, links, asset):
    """The part of a run's graph that is about one pump."""
    def about(k):
        facts = nodes[k]
        return (facts.get("rec") or facts.get("job") or {}).get("asset_id") == asset if k[0] in ("defect", "job") else k[-1] == asset
    mine = {k for k in nodes if about(k)}
    kept = [x for x in links if x[0] in mine or x[2] in mine]
    seen = mine | {k for a, _, b, _ in kept for k in (a, b)}
    return {k: nodes[k] for k in nodes if k in seen}, kept
