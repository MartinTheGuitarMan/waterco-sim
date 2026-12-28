"""Recompute the hidden truth of a sim week from seed and code, and print a digest of it.

`python -m wpc.replay --seed 11 --week 1`. The truth is a function of seed, week and commit; the digest is for the
owner and for tests, never published (it would fingerprint the truth). Checks: decisions/2026-12-21-ssot-acceptance.md.
"""
import argparse
import hashlib
import json

from . import changes, company, oncall, package, world


def life(seed=11, week=0, faults=True, where=package.ROOT):
    dated, co = changes.load(where), company.load(where)
    return world.run(seed=seed, hours=168 * (week + 1), step_min=5, faults=faults, repair_delay=oncall.OnCall(seed, dated=dated, co=co), dated=dated, co=co)


def digest(seed=11, week=0, faults=True, where=package.ROOT):
    """Every value to nine decimals. For two runs on one machine: another version of a library already moves the ninth."""
    res = life(seed, week, faults, where)
    h = hashlib.sha256()
    for k, v in sorted(res.arrays().items(), key=lambda kv: repr(kv[0])):
        h.update(repr(k).encode())
        h.update(v.round(9).tobytes())
    h.update(json.dumps(res.kpis(), sort_keys=True).encode())
    return h.hexdigest()


def fingerprint(res):
    """The same history on any machine gives the same one: every measured value to three decimals, and every fault with all its times.

    Between library versions the values differ in the tenth decimal, so three decimals leave room. The digest does not look at
    the faults; this one does."""
    h = hashlib.sha256()
    for k, v in sorted(res.arrays().items(), key=lambda kv: repr(kv[0])):
        h.update(repr(k).encode())
        h.update((v.round(3) + 0.0).tobytes())   # + 0.0: minus zero is zero
    kept = lambda v: round(v, 3) + 0.0 if isinstance(v, float) else v
    faults = [{k: kept(v) for k, v in sorted(e.items()) if v is None or isinstance(v, (str, int, float))} for e in res.truth]
    h.update(json.dumps([faults, {k: round(v, 9) for k, v in res.kpis().items()}], sort_keys=True).encode())
    return h.hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--week", type=int, default=0)
    ap.add_argument("--company", help="a company's file; without it, WaterCo")
    a = ap.parse_args(argv)
    print(digest(a.seed, a.week, where=a.company or package.ROOT))


if __name__ == "__main__":
    main()
