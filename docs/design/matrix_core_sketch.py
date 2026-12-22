"""A small sketch of the proposed maintenance physics (docs/design/matrix-core-v2.md). Not the sim.

Day steps, 40 pumps, four failure modes. Every number is invented. Run: python docs/design/matrix_core_sketch.py
Defects arrive with a Weibull hazard on virtual age (Kijima), take a delay time to become failures (Christer & Waller),
and compete for the same crew hours and spares. It exists to check that the equations can show the behaviour we want.
"""
import numpy as np

#            beta  eta(d)  delay(d)   part  wears
MODES = {
    "bearing": (2.5, 1100, (20, 90), "bearing set", True),
    "seal":    (1.8, 900,  (7, 40),  "seal kit", True),
    "winding": (1.0, 4000, (20, 60), "motor", False),
    "blockage": (1.0, 700, (3, 14),  None, False),
}
LEAD = {"bearing set": (5, 20), "seal kit": (5, 25), "motor": (60, 110)}   # days, actual
STOCK = {"bearing set": 3, "seal kit": 3, "motor": 1}
CREW_H = 26.0            # crew hours per weekday
H_PM, H_INSP = 3.0, 0.75
H_PLANNED, H_UNPLANNED, H_REACTIVE = 8.0, 13.0, 18.0
DETECT = 0.75            # chance that an inspection sees a defect that is there
RESTORE = {"good": 0.10, "rushed": 0.50}   # share of virtual age left after a repair
INDUCED = {"good": 0.03, "rushed": 0.12, "pm": 0.01}  # chance the job itself plants a new defect


def run(seed, years=10, pm=90, insp=28, planning=True, cut_year=None, stock=STOCK, n=40, crew=CREW_H):
    rng = np.random.default_rng(seed)
    names, k = list(MODES), len(MODES)
    beta, eta = (np.array([MODES[m][i] for m in names], float) for i in (0, 1))
    wears = np.array([MODES[m][4] for m in names])
    lo, hi = (np.array([MODES[m][2][i] for m in names], float) for i in (0, 1))
    part = [MODES[m][3] for m in names]
    age = rng.uniform(0, 1, (n, k)) * eta
    fail_at = np.full((n, k), np.inf)          # inf: no defect
    found = np.full((n, k), np.inf)            # day the defect became known
    ordered = np.zeros((n, k), bool)
    last_pm, last_in = rng.integers(0, 90, n) * -1.0, rng.integers(0, 28, n) * -1.0
    onhand, orders = dict(stock), []
    days, left = years * 365, 0.0
    out = {x: np.zeros(days) for x in ("hours", "failures", "down", "backlog", "reactive_h", "part_wait")}

    def plant_defect(i, j, d):
        if fail_at[i, j] == np.inf:
            fail_at[i, j] = d + rng.uniform(lo[j], hi[j])

    for d in range(days):
        on = cut_year is None or d < cut_year * 365
        for o in [o for o in orders if o[0] <= d]:
            onhand[o[1]] += 1
            orders.remove(o)
        down = (fail_at <= d).any(axis=1)
        age += (~down)[:, None]
        hz = beta / eta * (np.maximum(age, 0.5) / eta) ** (beta - 1)
        for i, j in zip(*np.where((rng.random((n, k)) < hz) & (fail_at == np.inf) & ~down[:, None])):
            plant_defect(i, j, d)
        new = (fail_at <= d) & (fail_at > d - 1)
        out["failures"][d] = new.sum()
        found[(fail_at <= d) & (found == np.inf)] = d
        out["down"][d] = down.sum()
        left = min(left, 0.0) + (crew if d % 7 < 5 else 0.0)   # a long job eats into the next day
        jobs = [(0 if fail_at[i, j] <= d else 1, found[i, j], i, j) for i, j in zip(*np.where(found <= d))]
        out["backlog"][d] = len(jobs)
        for _, _, i, j in jobs:                 # one part ordered per job, the day the job is known
            if part[j] and not ordered[i, j]:
                orders.append((d + rng.uniform(*LEAD[part[j]]), part[j]))
                ordered[i, j] = True
        for kind, _, i, j in sorted(jobs):
            failed = kind == 0
            if not failed and not planning and d - found[i, j] < 21:
                continue                        # nobody plans it, so it waits
            h = H_REACTIVE if failed else (H_PLANNED if planning else H_UNPLANNED)
            if left <= 0:
                break
            p = part[j]
            if p and onhand[p] < 1:
                out["part_wait"][d] += failed
                continue
            if p:
                onhand[p] -= 1
            left -= h
            out["hours"][d] += h
            out["reactive_h"][d] += h * failed
            q = "rushed" if failed or not planning else "good"
            fail_at[i, j] = found[i, j] = np.inf
            ordered[i, j] = False
            age[i, j] *= RESTORE[q]
            if rng.random() < INDUCED[q]:
                plant_defect(i, rng.integers(k), d)
        if on and pm:
            for i in np.where(d - last_pm >= pm)[0]:
                if left < H_PM:
                    break
                left -= H_PM; out["hours"][d] += H_PM; last_pm[i] = d
                age[i, wears] *= 0.75
                if rng.random() < INDUCED["pm"]:
                    plant_defect(i, rng.integers(k), d)
        if on and insp:
            for i in np.where(d - last_in >= insp)[0]:
                if left < H_INSP:
                    break
                left -= H_INSP; out["hours"][d] += H_INSP; last_in[i] = d
                see = (fail_at < np.inf) & (found == np.inf)
                found[i, see[i] & (rng.random(k) < DETECT)] = d
    out["n"] = n
    return out


ARMS = {
    "reactive": dict(pm=0, insp=0, planning=False),
    "inspect more, only": dict(pm=0, insp=7, planning=False),
    "plan, only": dict(pm=0, insp=0, planning=True),
    "PM, only": dict(pm=90, insp=0, planning=False),
    "all together": dict(pm=90, insp=28, planning=True),
}


def steady(seeds, crew):
    ref = None
    for name, kw in ARMS.items():
        rs = [run(s, crew=crew, **kw) for s in range(seeds)]
        a = lambda f: np.array([f(r) for r in rs])
        up = a(lambda r: 100 * (1 - r["down"][730:].mean() / r["n"]))
        ref = up if ref is None else ref
        diff = up - ref
        fl, hr = a(lambda r: r["failures"][730:].sum() / 8), a(lambda r: r["hours"][730:].sum() / 8)
        print(f"  {name:20s} uptime {up.mean():6.2f} %  vs reactive {diff.mean():+5.2f} ±{2*diff.std(ddof=1)/seeds**.5:.2f}"
              f"  failures/yr {fl.mean():5.1f}  crew h/yr {hr.mean():5.0f}")


def main(seeds=20):
    for crew in (CREW_H, 8.0):
        print(f"Test 1. Steady state, years 3 to 10, {seeds} seeds (mean, and 2 standard errors), crew {crew:.0f} h per weekday")
        steady(seeds, crew)
    print("\nTest 2. Cut PM and inspections after year 3 (same seeds, both arms planned): change against keeping them")
    keep = [run(s) for s in range(seeds)]
    cut = [run(s, cut_year=3) for s in range(seeds)]
    for a, b in [(36, 39), (39, 42), (42, 48), (48, 60), (60, 84), (84, 120)]:
        w = slice(int(a * 365 / 12), int(b * 365 / 12)); yr = (b - a) / 12
        g = lambda x: np.array([(c[x][w].sum() - q[x][w].sum()) / yr for c, q in zip(cut, keep)])
        f, h, dn = g("failures"), g("hours"), g("down")
        print(f"  month {a:3d}-{b:<3d} after cut {a-36:2d}-{b-36:<2d}: failures/yr {f.mean():+6.1f} ±{2*f.std(ddof=1)/seeds**.5:4.1f}"
              f"  crew h/yr {h.mean():+6.0f} ±{2*h.std(ddof=1)/seeds**.5:3.0f}  pump-days down/yr {dn.mean():+6.1f}")
    print("\nTest 3. No spare motor on the shelf (everything else as 'all together')")
    none = [run(s, stock=dict(STOCK, motor=0)) for s in range(seeds)]
    for nm, rs in (("one motor on the shelf", keep), ("no motor on the shelf", none)):
        print(f"  {nm:24s} pump-days down/yr {np.mean([r['down'][730:].sum()/8 for r in rs]):6.1f}"
              f"  failures/yr {np.mean([r['failures'][730:].sum()/8 for r in rs]):5.1f}")


if __name__ == "__main__":
    main()
