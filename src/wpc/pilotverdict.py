"""The level pilot's verdict (docs/success-criteria-pilot-levels.md, section 6), from pilotscore's pilot.json files.

    python -m wpc.pilotverdict --runs runs/pilot-4?? --out reports/verdict-pilot-levels.md
    python -m wpc.pilotverdict --smoke --runs runs/pilot-41 ... --out runs/pilot-smoke.md

Bars, wording and their order are fixed in the criteria. Nothing here is tuned.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from wpc import armscore

BARS = {0.20: (0.90, 7), 0.10: (0.70, 14)}   # D: detection, median delay in days
FALSE_MAX, RIGHT_MIN, COST = 0.5, 0.90, 0.10
WORDS = {"not decided": "Not decided", "does not hold": "Does not hold", "holds": "Holds up", "until repair": "Holds until the first repair",
         "not the pump": "Finds the wear, not the pump", "not shown": "Not shown"}


def near(a: float, b: float) -> bool:
    return abs(a - b) < 1e-9


def rate(k: int, n: int) -> dict:
    return {"k": int(k), "n": n, "rate": k / n if n else None, "wilson": armscore.wilson(int(k), n)}


def median(xs) -> float | None:
    xs = [x for x in xs if x is not None]
    return float(np.median(xs)) if xs else None


def wear_summary(rows: list[dict], arm: str, which: str) -> dict:
    """One wear (first or second), worn runs only."""
    all_ = [(r["d"], r["arms"][arm][which]) for r in rows if r["kind"] == "worn"]
    out = {}
    for d in (0.20, 0.10, 0.05):
        w = [x for dd, x in all_ if near(dd, d)]
        out[d] = {"pump": {**rate(sum(x["detected"] for x in w), len(w)), "delay": median(x["delay"] for x in w)},
                  "station": {**rate(sum(x["station"] for x in w), len(w)), "delay": median(x["station_delay"] for x in w)}}
        if which == "first":
            out[d]["lead"], out[d]["station_lead"] = median(x["lead"] for x in w), median(x["station_lead"] for x in w)
    firsts = [x["first_right"] for _, x in all_ if x["first_right"] is not None]
    out["right"] = rate(sum(firsts), len(firsts))
    return out


def summary(rows: list[dict], arm: str) -> dict:
    months = sum(r["arms"][arm]["months"] for r in rows)
    false = sum(r["arms"][arm]["false"] for r in rows)
    healthy = [r for r in rows if r["kind"] == "healthy"]
    hm = sum(r["arms"][arm]["months"] for r in healthy)
    return {"first": wear_summary(rows, arm, "first"), "second": wear_summary(rows, arm, "second"), "months": months, "false": false,
            "false_rate": false / months if months else None,
            "false_healthy": sum(r["arms"][arm]["false"] for r in healthy) / hm if hm else None,
            "stale": sum(r["arms"][arm].get("stale", False) for r in rows),
            "references": float(np.mean([r["arms"][arm]["references"] / 2 for r in rows])) if rows else None}


def bars(s: dict, which: str, by: str = "pump") -> dict:
    """The parts of P1 or P2. by="station" reads detection and delay on an alarm from either pump."""
    out = {}
    for d, (det, delay) in BARS.items():
        x = s[which][d][by]
        out[f"D {100 * d:.0f} % detection"] = x["rate"] is not None and x["rate"] >= det - 1e-9
        out[f"D {100 * d:.0f} % delay"] = x["delay"] is not None and x["delay"] <= delay
    out["false alarms"] = s["false_rate"] is not None and s["false_rate"] <= FALSE_MAX
    out["right pump"] = s[which]["right"]["rate"] is not None and s[which]["right"]["rate"] >= RIGHT_MIN - 1e-9
    return out


def decide(rows: list[dict]) -> dict:
    where = lambda w: [r for r in rows if r["where"] == w]
    s = {(w, a): summary(where(w), a) for w in ("company", "lab") for a in ("L", "R")}
    c, lab, r = s["company", "L"], s["lab", "L"], s["company", "R"]
    p1, p2, lab1, st = bars(c, "first"), bars(c, "second"), bars(lab, "first"), bars(c, "first", "station")
    d20 = c["first"][0.20]["station"]["rate"] or 0.0
    if not all(lab1.values()):
        word = "not decided"
    elif d20 < 0.50 or not p1["false alarms"]:
        word = "does not hold"
    elif all(p1.values()) and all(p2.values()):
        word = "holds"
    elif all(p1.values()):
        word = "until repair"
    elif not p1["right pump"] and all(v for k, v in st.items() if k != "right pump"):
        word = "not the pump"
    else:
        word = "not shown"
    gap = lambda f: (f(lab) or 0.0) - (f(c) or 0.0)
    p3 = {"D 20 % detection": gap(lambda x: x["first"][0.20]["pump"]["rate"]), "D 10 % detection": gap(lambda x: x["first"][0.10]["pump"]["rate"]),
          "right pump": gap(lambda x: x["first"]["right"]["rate"])}
    l10, r10 = c["second"][0.10]["pump"]["rate"] or 0.0, r["second"][0.10]["pump"]["rate"] or 0.0
    p4 = ("supported" if r10 - l10 >= COST - 1e-9 and r["false_rate"] <= c["false_rate"] else "falsified" if r10 < l10 - 1e-9 else "inconclusive")
    return {"word": word, "p1": p1, "p2": p2, "lab": lab1, "p3": p3, "p4": p4, "arms": s, "links": links(where("company"))}


def links(rows: list[dict]) -> dict:
    """Slips, and the first wear split at the median hours of link lost."""
    out = {k: sum(r["slips"][k] for r in rows) for k in ("outages", "judged", "slips")}
    worn = [r for r in rows if r["kind"] == "worn"]
    if not worn:
        return {**out, "split": []}
    cut = float(np.median([r["link_hours"] for r in worn]))
    out["split"] = []
    for name, sel in ((f"under {cut:.0f} h lost", [r for r in worn if r["link_hours"] < cut]), (f"{cut:.0f} h or more", [r for r in worn if r["link_hours"] >= cut])):
        x = [r["arms"]["L"]["first"] for r in sel]
        first = [y["first_right"] for y in x if y["first_right"] is not None]
        out["split"].append({"name": name, "pump": rate(sum(y["detected"] for y in x), len(x)), "station": rate(sum(y["station"] for y in x), len(x)),
                             "right": rate(sum(first), len(first)), "lead": median(y["lead"] for y in x)})
    return out


def pct(x) -> str:
    return "-" if x is None else f"{100 * x:.0f} %"


def cell(x: dict) -> str:
    return "-" if not x["n"] else f"{pct(x['rate'])} ({x['k']}/{x['n']}, {x['wilson'][0]:.2f}-{x['wilson'][1]:.2f})"


def days(x) -> str:
    return "-" if x is None else f"{x:.1f} d"


def report(v: dict, rows: list[dict], smoke: bool) -> str:
    seeds = sorted({r["seed"] for r in rows})
    c = v["arms"]["company", "L"]
    failed = [f"{p}: {k}" for p, b in (("P1", v["p1"]), ("P2", v["p2"]), ("lab", v["lab"])) for k, ok in b.items() if not ok]
    L = ["# Level pilot, SMOKE on dev seeds: not a verdict" if smoke else "# Level pilot verdict: does study 1b's result hold up in a living organisation?", "",
         ("TLDR: The verdict code ran on dev seeds to show that it works; the word below is a code check, not a finding." if smoke else
          f"TLDR: **{WORDS[v['word']]}**, because the pre-registered rules, applied once to {len(seeds)} locked seeds with the method frozen, "
          + ("pass P1 and P2." if v["word"] == "holds" else "miss: " + "; ".join(failed) + ".")), "",
         f"Seeds {seeds[0]}-{seeds[-1]}, {len(rows)} runs of 140 days, arm L = study 1b's b-light. Invented station; no real data. "
         f"Redrawn scenarios: {sum(r['redraws'] > 0 for r in rows) // 4} of {len(rows) // 4}.", "",
         f"Word: **{WORDS[v['word']]}**. Bars missed: {'; '.join(failed) or 'none'}.", "", "## P1 and P2 (arm L, company)", "",
         "| Part | First wear | Second wear | Bar |", "|---|---|---|---|"]
    for d, (det, delay) in BARS.items():
        a, b = c["first"][d], c["second"][d]
        L += [f"| D = {100 * d:.0f} % detection, worn pump | {cell(a['pump'])} | {cell(b['pump'])} | >= {pct(det)} |",
              f"| D = {100 * d:.0f} % median delay | {days(a['pump']['delay'])} | {days(b['pump']['delay'])} | <= {delay} d |",
              f"| D = {100 * d:.0f} % detection, station | {cell(a['station'])} | {cell(b['station'])} | - |"]
    L += [f"| D = 5 % detection, worn pump (probe) | {cell(c['first'][0.05]['pump'])} | {cell(c['second'][0.05]['pump'])} | - |",
          f"| Right pump | {cell(c['first']['right'])} | {cell(c['second']['right'])} | >= {pct(RIGHT_MIN)} |",
          f"| False alarms per pump-month | {c['false_rate']:.2f} over {c['months']:.0f} | shared | <= {FALSE_MAX} |", "",
          "## Side by side", "", "| Runs | D 20 % first | D 10 % first | right pump | station D 20 % | D 10 % second | false / pump-month | of which healthy runs | stale after repair |",
          "|---|---|---|---|---|---|---|---|---|"]
    for (w, a), s in v["arms"].items():
        L.append(f"| {w}, arm {a} | {pct(s['first'][0.2]['pump']['rate'])} | {pct(s['first'][0.1]['pump']['rate'])} | {pct(s['first']['right']['rate'])} | "
                 f"{pct(s['first'][0.2]['station']['rate'])} | {pct(s['second'][0.1]['pump']['rate'])} | {s['false_rate']:.2f} | {s['false_healthy']:.2f} | {s['stale']} |")
    k = v["links"]
    L += ["", "## P3 what the company costs (lab minus company, points)", ""]
    L += [f"- {n}: {100 * x:.0f}{' (a cost)' if x >= COST - 1e-9 else ''}" for n, x in v["p3"].items()]
    L += ["", f"## P4 does the log help: {v['p4']}", "", "## The link", "",
          f"{k['outages']} outages, {k['judged']} could be judged, the labels swapped in {k['slips']}.", "", "| Company runs | worn pump | station | right pump | lead |", "|---|---|---|---|---|"]
    L += [f"| {x['name']} | {pct(x['pump']['rate'])} | {pct(x['station']['rate'])} | {pct(x['right']['rate'])} | {days(x['lead'])} |" for x in k["split"]]
    L += ["", "## Lead time over arm N (reported, not judged: the repair time is invented)", ""]
    L += [f"- D = {100 * d:.0f} %: worn pump {days(c['first'][d]['lead'])}, station {days(c['first'][d]['station_lead'])}" for d in (0.20, 0.10, 0.05)]
    L += ["", "## Front end", "", "| Runs | M1 precision | M1 recall | M2 flow error | M3 right label | M7 references |", "|---|---|---|---|---|---|"]
    for w in ("company", "lab"):
        f = [r["front_end"] for r in rows if r["where"] == w]
        t = lambda key: sum(x[key] for x in f)
        L.append(f"| {w} | {pct(t('matched') / t('detected'))} | {pct(t('matched') / t('true'))} | {100 * median(x['flow_error'] for x in f):.1f} % | "
                 f"{pct(t('right') / t('matched'))} | {pct(v['arms'][w, 'L']['references'])} |")
    return "\n".join(L) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, nargs="+", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args(argv)
    rows = [r for p in a.runs for r in json.loads((p / "pilot.json").read_text())["rows"]]
    v = decide(rows)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(report(v, rows, a.smoke))
    print(WORDS[v["word"]])


if __name__ == "__main__":
    main()
