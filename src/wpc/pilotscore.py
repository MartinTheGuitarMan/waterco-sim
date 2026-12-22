"""Level pilot scores against truth (docs/success-criteria-pilot-levels.md, section 5).

    python -m wpc.pilotscore --seed 41 --out runs/pilot-41 [--allow-locked] [--keep-levels]

Simulates the seed's 24 runs, gives the levels to wpc.pilot and scores the alarms here. Writes <out>/pilot.json.
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np

from wpc import night, pilot, pilotsim, score, sim

MAP_DAYS = 21          # labels are matched to pumps once, on the runs up to this day
STALE_DAYS = 3         # an alarm still open this long after the repair is a false one
SLIP_RUNS = 6          # runs either side of an outage that say whether the labels swapped
FROM_DAY = 14          # M1-M3 count from here, as in study 1


def label_map(pairs: list[tuple[dict, dict, int]]) -> dict:
    """Label -> true pump, by the majority of the matched runs in days 1-21. Kept for the whole scenario, so a slip shows."""
    early = [lab == t["pump"] for d, t, lab in pairs if t["stop_s"] <= MAP_DAYS * 86400]
    flip = sum(early) < len(early) / 2
    return {0: int(flip), 1: int(not flip)}


def slips(pairs: list[tuple[dict, dict, int]], pumps: dict, link: list[dict]) -> dict:
    """Outages after which the labels are the other way round. Undecided when either side has under half the runs or a tie."""
    out = {"outages": len(link), "judged": 0, "slips": 0}
    for o in link:
        a, b = o["start_min"], o["start_min"] + o["minutes"]
        before = [pumps[lab] == t["pump"] for d, t, lab in pairs if d["stop_min"] <= a][-SLIP_RUNS:]
        after = [pumps[lab] == t["pump"] for d, t, lab in pairs if d["start_min"] >= b][:SLIP_RUNS]
        if min(len(before), len(after)) < SLIP_RUNS / 2 or 0.5 in (np.mean(before), np.mean(after)):
            continue
        out["judged"] += 1
        out["slips"] += bool((np.mean(before) > 0.5) != (np.mean(after) > 0.5))
    return out


def open_at(series, episodes, label: int, minute: float) -> dict | None:
    """The episode that is on at this label's latest scored run up to `minute`, if any."""
    last = max((m for lab, m, _ in series if lab == label and m <= minute), default=None)
    return next((e for e in episodes if last is not None and e["label"] == label and e["start_min"] <= last <= e["stop_min"]), None)


def judge(arm: dict, pumps: dict, wear: dict | None, days: float) -> dict:
    """One run, one arm: pump-months scored, false alarms and, for a worn run, what happened to each wear."""
    months = 0.0
    for s in arm["segments"]:
        end = days if s["to_min"] is None else s["to_min"] / 1440
        months += sum(max(0.0, end - s["from_min"] / 1440 - f["end_day"]) / 30 for f in s["reference"].values() if f is not None)
    eps = sorted(((e["start_min"] / 1440, pumps[e["label"]], e) for e in arm["episodes"]), key=lambda x: x[0])
    row = {"months": months, "false": len(eps), "references": sum(f is not None for f in arm["segments"][0]["reference"].values())}
    if wear is None:
        return row
    hits: list = []
    for name, start, stop in (("first", wear["first"]["onset_day"], wear["repair_day"]), ("second", wear["second"]["onset_day"], days)):
        pump = wear[name]["pump"]
        inside = [(day, p, e) for day, p, e in eps if start <= day < stop]
        mine = [x for x in inside if x[1] == pump]
        hits += [id(e) for _, _, e in mine]
        row[name] = {"detected": bool(mine), "delay": mine[0][0] - start if mine else None,
                     "station": bool(inside), "station_delay": inside[0][0] - start if inside else None,
                     "first_right": inside[0][1] == pump if inside else None}
        if name == "first":
            row[name].update(lead=stop - mine[0][0] if mine else None, station_lead=stop - inside[0][0] if inside else None)
    label = next(lab for lab, p in pumps.items() if p == wear["first"]["pump"])
    at = (wear["repair_day"] + STALE_DAYS) * 1440
    since = max(s["from_min"] for s in arm["segments"] if s["from_min"] <= at)   # a restart closes every alarm
    stale = open_at([x for x in arm["series"] if x[1] >= since], [e for e in arm["episodes"] if e["start_min"] >= since], label, at)
    row["stale"] = bool(stale and id(stale) in hits and stale["start_min"] < wear["repair_day"] * 1440)
    row["false"] = len(eps) - len(hits) + row["stale"]
    return row


def front_end(pairs, runs: list[dict], truth_runs: list[dict], pumps: dict) -> dict:
    late = [(d, t, lab) for d, t, lab in pairs if t["start_s"] >= FROM_DAY * 86400]
    err = [abs(d["q_kink"] / t["q_true"] - 1) for d, t, _ in late if not {"level", "unconfirmed", "cross"} & set(d["checks"])]
    return {"true": sum(t["start_s"] >= FROM_DAY * 86400 for t in truth_runs), "detected": sum(d["start_min"] >= FROM_DAY * 1440 for d in runs),
            "matched": len(late), "right": sum(pumps[lab] == t["pump"] for _, t, lab in late), "flow_error": float(np.median(err)) if err else None}


def score_run(r: dict, days: float) -> dict:
    runs, labels = pilot.read_levels(r["reservoir"], r["source"], r["plant"].area_reservoir, r["plant"].area_source)
    lab = {id(d): x for d, x in zip(runs, labels)}
    truth_runs = [t for t in r["runs"] if not t["open"]]
    pairs = [(d, t, lab[id(d)]) for d, t in score.match_runs(runs, truth_runs)]
    pumps = label_map(pairs)
    arms = {"L": pilot.arm_l(runs, labels), "R": pilot.arm_r(runs, labels, r["log"])}
    return {"arms": {name: judge(a, pumps, r["wear"], days) for name, a in arms.items()}, "front_end": front_end(pairs, runs, truth_runs, pumps),
            "slips": slips(pairs, pumps, r["link"]), "link_hours": sum(o["minutes"] for o in r["link"]) / 60, "redraws": len(r["voids"]),
            "forced_fault": r["forced_fault"], "wear": r["wear"], "levels_sha256": r["levels_sha256"]}


def score_seed(seed: int, days: int = pilotsim.DAYS, conditions=range(len(sim.CONDITIONS)), keep: Path | None = None) -> list[dict]:
    rows = []
    for c in conditions:
        d, ramp = sim.CONDITIONS[c]
        for (where, kind), r in pilotsim.simulate(seed, c, days).items():
            rows.append({"seed": seed, "d": d, "ramp": ramp, "where": where, "kind": kind, **score_run(r, days)})
            if keep:
                keep.mkdir(parents=True, exist_ok=True)
                np.savez_compressed(keep / f"d{d * 100:02.0f}-r{ramp:02d}-{where}-{kind}.npz", reservoir_m=r["reservoir"], source_m=r["source"],
                                    area_reservoir_m2=r["plant"].area_reservoir, area_source_m2=r["plant"].area_source)
    return rows


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--allow-locked", action="store_true", help="the verdict step only")
    ap.add_argument("--keep-levels", action="store_true")
    a = ap.parse_args(argv)
    if a.seed in night.LOCKED_SEEDS and not a.allow_locked:
        ap.error(f"seed {a.seed} is locked")
    if a.seed not in night.LOCKED_SEEDS | night.DEV_SEEDS:
        ap.error(f"seed {a.seed} is neither dev nor locked")
    started = time.monotonic()
    rows = score_seed(a.seed, keep=a.out / "levels" if a.keep_levels else None)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "pilot.json").write_text(json.dumps({"seed": a.seed, "seconds": time.monotonic() - started, "rows": rows}, indent=1) + "\n")
    print(f"seed {a.seed}: {len(rows)} runs in {time.monotonic() - started:.0f} s")


if __name__ == "__main__":
    main()
