"""One night is one sim work week. Standalone launcher: state, lock, memory gate, atomic outputs.

Acceptance: decisions/2026-12-20-night-launcher-acceptance.md.
Each night re-runs the seeded year up to the end of the week, so history is continuous with no saved half-sim.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path

from . import approved, assets, changes, checks, company, core, incidents, spend, grapevine, highlift, historian, kpi, oncall, ontology, package, past, pipes, plant as real, report, standing, status, stops, water, world, worklog

SEED = 11
MIN_FREE = 0.40


class Locked(Exception):
    pass


def free_fraction():
    """Share of memory that is free or easily reclaimed, from vm_stat (macOS)."""
    out = subprocess.run(["vm_stat"], capture_output=True, text=True).stdout
    page = int(out.split("page size of ")[1].split(" ")[0])
    get = lambda k: int(out.split(k + ":")[1].split("\n")[0].strip().rstrip("."))
    free = get("Pages free") + get("Pages inactive") + get("Pages speculative")
    total = int(subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True).stdout)
    return free * page / total


def _alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


class lock:
    def __init__(self, out):
        self.path = Path(out) / "lock"

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists():
            try:
                pid = int(self.path.read_text())
            except ValueError:
                pid = -1
            if pid > 0 and _alive(pid):
                raise Locked(f"another night run holds the lock (pid {pid})")
            self.path.unlink()
        self.path.write_text(str(os.getpid()))
        return self

    def __exit__(self, *a):
        self.path.unlink(missing_ok=True)


def load_state(out, seed=SEED):
    p = Path(out) / "state.json"
    if p.exists():
        return json.loads(p.read_text())
    return dict(seed=seed, week=0, last_t3=0, last_t4=0, skipped3=0, skipped4=0, done=[])


def save_state(out, st):
    p = Path(out) / "state.json"
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(st, indent=1))
    os.replace(tmp, p)


def ack(out, which):
    """The owner held a tier 3 or tier 4 meeting: reset its reminder."""
    with lock(out):
        st = load_state(out)
        st[f"last_t{which[-1]}"] = st["week"]
        if which == "tier3":
            handled = Path(out) / "inbox" / "handled"
            for f in (Path(out) / "inbox").glob("*.md"):
                handled.mkdir(parents=True, exist_ok=True)
                os.replace(f, handled / f.name)
        st[f"skipped{which[-1]}"] = 0
        save_state(out, st)


def tmp_in(out, tmp, week, oc):
    """Write this week's above-mandate items into the night's temp folder and return an inbox dir that holds
    them together with the ones still open from earlier nights."""
    items = oncall.inbox_items(oc.decisions, week)
    d = tmp / "inbox"
    d.mkdir(parents=True, exist_ok=True)
    for name, text in items.items():
        (d / name).write_text(text)
    merged = tmp / "_open_inbox"
    merged.mkdir(parents=True, exist_ok=True)
    for src in list((Path(out) / "inbox").glob("*.md")) + list(d.glob("*.md")):
        (merged / src.name).write_text(src.read_text())
    return merged


def run_night(where, out, night_id, free=free_fraction, writer=None, min_free=MIN_FREE, cast=None, chapter=1,
              copilot_factory=None):
    """One sim week of a company. where = its file, or the folder with it."""
    pkg, out = package.at(where), Path(out)
    root, side = pkg.root, pkg.company
    with lock(out):
        st = load_state(out)
        if night_id in st["done"]:
            return dict(ran=False, reason="already ran this night", week=st["week"])
        if st["week"] and (was := st.get("company file", package.FIRST)) != pkg.name:
            raise package.PackageError(f"{pkg.file.name}: these weeks belong to {was}, not to {pkg.name}")
        dated = changes.load(pkg)
        co = company.load(pkg)
        if late := changes.rewrites(st.get("changes"), dated.weeks, st["week"]):
            raise changes.ChangeError("; ".join(late))
        if late := company.rewrites(st.get("company"), co.table(), st["week"]):
            raise company.CompanyError("; ".join(late))
        live = lambda name: name in dated.weeks and dated.weeks[name] <= st["week"] + 1
        plant = real.fingerprint(pkg)
        plant |= water.fingerprint(pkg.plant, [f for name, files in world.PLANT_FILES.items() if live(name) for f in files])
        if live("core-7-stops"):   # the file may be missing: that is remembered too
            power = pkg.plant / stops.FILE
            plant[pkg.label(power)] = water.short(power.read_bytes() if power.is_file() else b"")
        if live("core-3-people"):
            plant[pkg.label(pkg.people)] = water.short(pkg.people.read_bytes())
        if checks.asks_facts(co.ordered, 168.0 * st["week"]):
            plant |= water.fingerprint(pkg.plant, [checks.FACTS])
        for (asset, question), r in checks.dated(pkg).items():   # each row is remembered from the week it first holds
            key, since = f"{pkg.label(pkg.plant / checks.DATED)}: {asset}: {question}", int(r["from_week"])
            if since <= st["week"] and "plant" in st and key not in st["plant"]:
                raise water.NetworkError(f"{key}: begins in sim week {since}, but sim week {st['week']} has run without it")
            if since <= st["week"] + 1:
                plant[key] = water.short("|".join(r.values()).encode())
        if approved.begun(co.approved, 168.0 * st["week"]):
            plant |= water.fingerprint(pkg.plant, [approved.GOODS])
        if late := [n for n, was in st.get("plant", {}).items() if plant.get(n) != was]:
            raise water.NetworkError(f"{', '.join(late)} changed, but sim week {st['week']} ran with it as it was. A change needs its own start week")
        f = free()
        if f < min_free:
            incidents.record(out, "memory_skip", night_id, st["week"])
            # scripts/night_run.sh tries again on a reason that begins like this
            return dict(ran=False, reason=f"free memory {f:.0%} is under {min_free:.0%}", week=st["week"])
        w, seed = st["week"], st["seed"]
        cast = cast or worklog.load_cast(side.path("who they are"))
        strangers = [p for p in co.crew if p not in cast and any(r["role"] in ("tech", "operator") for r in co.crew[p].values())]
        if strangers:
            raise company.CompanyError(f"{side.label('crew')}: no character sheet in {side.label('who they are')} for {', '.join(strangers)}")
        oc = oncall.OnCall(seed, dated=dated, co=co)
        net = water.load(pkg.plant) if live(world.WATER) else None
        res = world.run(seed=seed, hours=168 * (w + 1), step_min=5, repair_delay=oc, co=co, dated=dated, cast=cast,
                        net=net, dose=water.dosing("chlorine", pkg.plant) if live(world.CHLORINE) else None,
                        mains=pipes.load(net, pkg.plant, year=pkg.first_day.year) if live(world.PIPES) else None,
                        lift=highlift.load(pkg.plant, [r["asset_id"] for r in co.plant.rotating if r["asset_type"] == "high-lift pump"],
                                           co.plant.types["high-lift pump"]["nominal_m3h"]) if live(world.LIFT) else None,
                        people=ontology.people(pkg), stood=standing.load(pkg) if live(core.STEPS["standing"]) else None, facts=checks.facts(pkg),
                        goods=approved.goods(pkg) if co.approved else None)
        rows, sides = worklog.build_log(res, cast, seed)
        weeks, made = past.look(res, rows, sides, w + 1, oc.decisions), past.ingredients(pkg, ontology.ROOT / ontology.FILE)
        past.guard(st.get("past"), weeks, made)
        first = w if "past" not in st else 0
        tmp = out / f".tmp-{w}"
        shutil.rmtree(tmp, ignore_errors=True)
        try:
            path, facts = report.write_weekly(res, rows, sides, w, tmp / "reports" / "weekly", root, chapter,
                                              st["last_t3"], st["last_t4"], st["skipped3"], st["skipped4"],
                                              decisions=oc.decisions, notes=[core.note(dated, w)], signed=co.signs(168.0 * w) if live(report.SIGNED) else None, extra_inbox=tmp_in(out, tmp, w, oc),
                                              spend_line=spend.Ledger(Path(out) / "spend.jsonl").summary(datetime.now()))
            gv, _ = grapevine.write_week(res, sides, cast, w, seed, tmp / "reports" / "grapevine")
            k = kpi.compute(res, rows, sides, 168.0 * w, 168.0 * (w + 1))
            kp = tmp / "reports" / "kpi" / (path.stem + ".md")
            kp.parent.mkdir(parents=True, exist_ok=True)
            body = f"# KPIs, sim week {w + 1}\n\n" + kpi.table(k) + "\n"
            if copilot_factory is not None:
                cp = copilot_factory(out)
                rows2, sides2 = worklog.build_log(res, cast, seed, copilot=cp, accept_all=True)
                k2 = kpi.compute(res, rows2, sides2, 168.0 * w, 168.0 * (w + 1))
                s2 = cp.stats
                if s2["down"] or s2["circuit_open"]:
                    incidents.record(out, "copilot_down", night_id, w, s2["down"] + s2["circuit_open"])
                elif s2["rejected"]:
                    incidents.record(out, "copilot_rejected", night_id, w, s2["rejected"])
                body = (f"# KPIs, sim week {w + 1}\n\n## Log as written\n\n" + kpi.table(k) + "\n\n## With the local Copilot\n\n"
                        + kpi.table(k2) + f"\n\nCopilot counters (whole run so far): {s2['valid']} valid answers, {s2['rejected']} rejected, "
                        f"{s2['fallback']} answered by the rules Copilot instead, {s2['down']} failed calls, {s2['cached']} from the cache.\n")
            kp.write_text(body)
            (tmp / "status.md").write_text(status.render(root, w + 1, side.tables.get("maturity")) + "\n")
            points = historian.write_week(res, w, writer) if writer else 0
        except BaseException:
            shutil.rmtree(tmp, ignore_errors=True)
            incidents.record(out, "night_error", night_id, w)
            raise
        shutil.rmtree(tmp / "_open_inbox", ignore_errors=True)
        for src in sorted(tmp.rglob("*")):
            if src.is_file():
                dest = out / src.relative_to(tmp)
                dest.parent.mkdir(parents=True, exist_ok=True)
                os.replace(src, dest)
        shutil.rmtree(tmp, ignore_errors=True)
        text = (out / "reports" / "weekly" / path.name).read_text()
        st["skipped3"] = st["skipped3"] + 1 if "Tier 3" in text else 0
        st["skipped4"] = st["skipped4"] + 1 if "Tier 4" in text else 0
        st["week"] = w + 1
        st["company file"] = pkg.name
        st["changes"] = dated.weeks
        st["company"] = co.table()
        st["plant"] = plant
        st["past"] = past.remember(st.get("past"), weeks, made)
        st["done"] = (st["done"] + [night_id])[-60:]
        save_state(out, st)
        said = dict(ran=True, week=w, report=str(out / "reports" / "weekly" / path.name), points=points)
        if first:
            said["past"] = f"sim weeks 1 to {first} were saved as they come out now; all saved weeks are guarded from here on"
        return said


def local_copilot(out):
    """The local-model Copilot with its ledger and answer cache beside the night run's outputs."""
    from . import copilot_local
    return copilot_local.LocalCopilot(spend.Ledger(Path(out) / "spend.jsonl"), Path(out) / "copilot-cache.jsonl", seed=SEED)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".", help="the folder with waterco.yaml")
    ap.add_argument("--company", help="another company's file")
    ap.add_argument("--out", required=True)
    ap.add_argument("--creds")
    ap.add_argument("--night", default=date.today().isoformat())
    ap.add_argument("--no-copilot", action="store_true")
    ap.add_argument("--ack", choices=["tier3", "tier4"])
    a = ap.parse_args(argv)
    if a.ack:
        ack(a.out, a.ack)
        print("acknowledged", a.ack)
        return 0
    writer = None
    if a.creds:
        c = dict(l.strip().split("=", 1) for l in open(a.creds) if "=" in l)
        writer = historian.influx_writer(c)
    try:
        r = run_night(a.company or a.root, a.out, a.night, writer=writer, copilot_factory=None if a.no_copilot else local_copilot)
    except (package.PackageError, changes.ChangeError, company.CompanyError, water.NetworkError, ontology.OntologyError, assets.ListError, past.PastError) as e:
        print(json.dumps(dict(ran=False, reason=f"the night is refused: {e}")))
        return 1
    print(json.dumps(r))
    return 0 if r["ran"] or "already" in r["reason"] or "memory" in r["reason"] else 1


if __name__ == "__main__":
    sys.exit(main())
