"""Sim incident logger: every failure of the machinery is logged twice, technical (JOURNAL.md) and in-world (chronicle).

Acceptance: decisions/2026-12-20-incident-logger-acceptance.md. Fixed wordings only; no free text from the sim.
The night run appends to out/incidents.jsonl; `apply` writes the repo files (morning script).
"""
import argparse
import json
from pathlib import Path

KINDS = {
    "memory_skip": ("The night run did not start: free memory was under the gate.",
                    "The night shift never turned up: the server room was busy with something else."),
    "copilot_down": ("The local Copilot model server failed; the rules Copilot answered instead.",
                     "The Copilot helper was off sick overnight; the technicians wrote their own entries and nobody noticed until morning."),
    "copilot_rejected": ("The local Copilot gave answers that failed validation; the rules Copilot answered instead.",
                         "The Copilot suggested something unreadable. A tech caught it before it reached the log."),
    "night_error": ("The night run crashed with an error; the week did not advance.",
                    "The night run stalled and the morning report never came. IT is looking into it."),
}
NOTE = "A sim incident, not a result: no study counts it."


def record(out, kind, night_id, sim_week, count=None):
    """Append one incident (once per kind and night) to out/incidents.jsonl."""
    if kind not in KINDS:
        raise ValueError(f"unknown incident kind {kind!r}")
    p = Path(out) / "incidents.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    key = f"{kind}:{night_id}"
    if p.exists() and any(json.loads(l)["id"] == key for l in p.read_text().splitlines() if l.strip()):
        return False
    with open(p, "a") as f:
        f.write(json.dumps(dict(id=key, kind=kind, night=night_id, sim_week=sim_week, count=count)) + "\n")
    return True


def apply(root, incidents_file):
    """Write the two entries for every incident not yet in the repo files; returns how many were new."""
    root = Path(root)
    p = Path(incidents_file)
    if not p.exists():
        return 0
    journal, chron = root / "JOURNAL.md", root / "docs" / "chronicle.md"
    jt, ct = journal.read_text(), chron.read_text()
    new = 0
    for line in p.read_text().splitlines():
        if not line.strip():
            continue
        e = json.loads(line)
        if e["kind"] not in KINDS:
            raise ValueError(f"unknown incident kind {e['kind']!r}")
        mark = f"<!-- incident:{e['id']} -->"
        if mark in jt:
            continue
        tech, world = KINDS[e["kind"]]
        extra = f" Count: {e['count']}." if e.get("count") is not None else ""
        jt = jt.rstrip("\n") + f"\n\n## {e['night']}: sim incident, {e['kind'].replace('_', ' ')}\n{mark}\n**What happened.** {tech}{extra} Sim week {e['sim_week'] + 1}. {NOTE}\n"
        entry = f"## {e['night']} *(sim incident)*\n{mark}\n{world}\n\n"
        head_end = ct.index("\n## ") + 1 if "\n## " in ct else len(ct)
        ct = ct[:head_end] + entry + ct[head_end:]
        new += 1
    if new:
        journal.write_text(jt)
        chron.write_text(ct)
    return new


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["apply"])
    ap.add_argument("--root", default=".")
    ap.add_argument("--from", dest="src", required=True)
    a = ap.parse_args(argv)
    print(f"{apply(a.root, a.src)} new incident(s) written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
