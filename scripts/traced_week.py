"""One week of work in plain words, for the owner to mark what would not happen in a real plant (core step 3, check 13).

python scripts/traced_week.py SEED WEEK > docs/design/traced-week.md   (never the company's own seed: that would give its weeks away)
"""
import sys
from datetime import timedelta

from wpc import changes, nightrun, oncall, world, worklog

seed, week = int(sys.argv[1]), int(sys.argv[2])
assert seed != nightrun.SEED, "not the company's own seed"
dated = changes.load()
res = world.run(seed=seed, start=nightrun.START, hours=168 * week, dated=dated, repair_delay=oncall.OnCall(seed, dated=dated))
names, lo = worklog._names(), 168.0 * (week - 1)
when = lambda h: (res.start + timedelta(hours=h)).strftime("%a %H:%M" if h >= lo else "%d %b %H:%M")
print(f"# One traced week (seed {seed}, week {week})\n\nWhat truly happened to every job closed in the week, from another seed than WaterCo's. Mark what would not happen in a real plant.\n")
for x in sorted((x for x in res.core.finished if x["states"][-1][1] >= lo), key=lambda x: x["states"][-1][1]):
    print(f"## {names[x['asset_id']]}: {x['kind']}\n")
    if x["defect"]:
        rec = x["defect"]["rec"]
        print(f"- began {when(rec['onset_h'])}, would have run its course in {rec['dur_h'] / 24:.0f} days" + (f"; stopped the pump {when(rec['fail_h'])}" if rec["fail_h"] else ""))
        for s in res.core.sights:
            if s["defect"] is rec and s["what"] != "missed":
                print(f"- {when(s['t'])} {s['person']} saw it and {'told someone' if s['what'] == 'reported' else 'kept quiet'}")
    for state, t, who, why in x["states"]:
        print(f"- {when(t)} **{state}** by {who}: {why}")
    q = x["defect"]["rec"]["quality"] if x["defect"] else next((p["quality"] for p in res.pms if p["asset_id"] == x["asset_id"] and p["work_h"] == x["states"][-1][1]), None)
    print(f"- {x['spent']:.1f} hours of work" + (f", done {'well' if q == 'good' else 'badly'}" if q else "") + "\n")
