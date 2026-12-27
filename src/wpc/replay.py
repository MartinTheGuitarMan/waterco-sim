"""Recompute the hidden truth of a sim week from seed and code, and print a digest of it.

`python -m wpc.replay --seed 11 --week 1`. The truth is a function of seed, week and commit; the digest is for the
owner and for tests, never published (it would fingerprint the truth). Checks: decisions/2026-12-21-ssot-acceptance.md.
"""
import argparse
import hashlib
import json
from datetime import datetime

from . import changes, company, oncall, package, world

START = datetime(2027, 1, 4)


def digest(seed=11, week=0, faults=True, root=package.ROOT):
    dated, co = changes.load(root), company.load(root)
    res = world.run(seed=seed, start=START, hours=168 * (week + 1), step_min=5, faults=faults, repair_delay=oncall.OnCall(seed, dated=dated, co=co), dated=dated, co=co)
    h = hashlib.sha256()
    for k, v in sorted(res.arrays().items(), key=lambda kv: repr(kv[0])):
        h.update(repr(k).encode())
        h.update(v.round(9).tobytes())
    h.update(json.dumps(res.kpis(), sort_keys=True).encode())
    return h.hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--week", type=int, default=0)
    a = ap.parse_args(argv)
    print(digest(a.seed, a.week))


if __name__ == "__main__":
    main()
