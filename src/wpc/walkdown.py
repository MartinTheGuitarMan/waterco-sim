"""The asset walkdown: compare the starting list with the true plant and write the report.

Run `python -m wpc.walkdown OUT.md` (decisions/2026-12-21-walkdown.md). Numbers come from the two registers,
never from a model. The report is for sim week 3; generate it then.
"""
import sys
from pathlib import Path

from . import assets, company, plant

AREAS = ("plant", "network")


def reported(root):
    """True once a walkdown report is in the repo; until then the true plant's numbers stay out of every page."""
    return any((Path(root) / "reports").glob("walkdown-*.md"))


def weight(r):
    return int(r["count"]) if r.get("count") else 1


def compare(listed=None, true=None, where=None, week=None):
    listed = listed if listed is not None else assets.build(where=where)
    true = true if true is not None else plant.true_plant(where, week)
    la = {r["asset_id"]: r for r in listed if r["level"] == "asset"}
    ta = {r["asset_id"]: r for r in true if r["level"] == "asset"}
    present = [i for i in la if i in ta]
    found = [ta[i] for i in ta if i not in la]
    missing = [la[i] for i in la if i not in ta]
    unknown = [r for r in found if not r["installed"]]
    total_w = sum(weight(r) for r in ta.values())
    listed_w = sum(weight(ta[i]) for i in present)
    nov = [r for r in ta.values() if r["asset_type"] != "network valve group"]
    pct = lambda a, b: round(100.0 * a / b, 1)
    return {"present": present, "found": found, "missing": missing, "unknown": unknown,
            "true_assets": len(ta), "listed_assets": len(la),
            "true_weight": total_w, "listed_weight": listed_w,
            "completeness": pct(listed_w, total_w),
            "completeness_ex_valves": pct(len([i for i in present if ta[i]["asset_type"] != "network valve group"]), len(nov)),
            "unclassified": assets.unclassified(true)}


def report(c=None, where=None):
    c, notes = c or compare(where=where), plant.load(where).notes
    L = ["# Asset walkdown report", "",
         f"Walked by {company.load(where).fact('walkdown team', 168.0)}. "
         "Invented plant; numbers are counted by script from the two registers.", "",
         f"**Completeness before the walkdown:** the list covered {c['completeness']} % of the plant "
         f"({c['listed_weight']} of {c['true_weight']} items, network valves counted one by one from their group counts); "
         f"{c['completeness_ex_valves']} % leaving the network valves out.", "",
         "## Per area", "", "| Area | Found (not on the list) | Missing (listed, gone) | Unknown (no readable nameplate year) |", "|---|---|---|---|"]
    for a in AREAS:
        L.append(f"| {a} | {sum(1 for r in c['found'] if r['area'] == a)} | {sum(1 for r in c['missing'] if r['area'] == a)} | "
                 f"{sum(1 for r in c['unknown'] if r['area'] == a)} |")
    L += [f"| **all** | {len(c['found'])} | {len(c['missing'])} | {len(c['unknown'])} |", "", "## Surprises", ""]
    for r in c["missing"]:
        L.append(f"- **Missing:** {r['name']} ({r['asset_id']}): {notes.get(r['asset_id'], 'not found')}.")
    for r in c["found"]:
        if r["status"] != "found" or r["note"]:
            L.append(f"- **{r['status'].capitalize()}:** {r['name']} ({r['asset_id']}): {r['note']}.")
    L += ["", "## Found, by area", ""]
    for a in AREAS:
        L.append(f"### {a}")
        for r in sorted((r for r in c["found"] if r["area"] == a), key=lambda r: r["asset_id"]):
            extra = f", count {r['count']}" if r["count"] else ""
            yr = r["installed"] or "year unknown"
            L.append(f"- {r['asset_id']}: {r['name']} ({r['asset_type']}, {yr}{extra})")
        L.append("")
    L += ["## Next", "",
          f"{len(c['unclassified'])} assets have no criticality class yet: all {len(c['found'])} found items and the "
          f"{len(c['unclassified']) - len(c['found'])} booster pumps awaiting review. They go to the criticality workshop "
          "(safety gate first, then ABC). IT/OT security has been told about the single-board computer."]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "reports/walkdown.md")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report())
    print(f"wrote {out}")
