# 2026-12-22: Matrix core step 5, causes that come back: what "done" means (set before the code)

TLDR: Setting the checks for root causes before the code, because today a repair always solves the problem and the same fault never has a reason to return.

No inbox item was written; the owner asked for all core steps (2026-12-22, "Do all core steps"). Design: `docs/design/matrix-core-v2.md`, sections 2.5 and 2d.
This part is our own design, not taken from a paper.

- **Model.** A pump can carry a root cause. While it is there, the part it wears lives half as long. Changing the part does not remove it.
  - *Misalignment* wears bearings and seals, any pump. 15 % of pumps have it at the start. A bearing repair or motor swap done badly leaves it behind in 20 % of cases; done well it puts it right in 30 %.
  - *Wrong seal material* wears seals, 15 % of dosing and backwash pumps. *Standstill between doses* wears seals, 30 % of dosing pumps. Both are built in: no ordinary repair removes them.
  - Windings and blockages stay random and have no cause.
- **Removing a cause** is possible in the sim (`Core.remove_cause`), but nobody at WaterCo does it today: no root cause work has been decided. That is the company's to start.
- **The graph** (`src/wpc/graph.py`): cause, defect, who noticed it, job, person, part, next defect, linked. Built from what the core wrote down, in memory; the core never reads it. No new package, no file, no database.
- **All numbers are invented** and stand in `ontology/sim.yaml`. Base lifetimes are not changed to make up for it, so faults will rise.
- **Start:** `core-5-causes`, sim week 4, as steps 1 to 4.
- **Checks (`tests/test_core_causes.py`):**
  5. 200 pairs of the same seal repair with the same seed: with the cause left in, the next seal defect comes sooner in every pair, and on average after at most 75 % of the time.
  5a. With no causes in the ontology the result equals step 4 alone, same seeds.
  5b. All causes removed on day one, against left in, 10 seeds, 3 years: fewer bearing and seal defects in at least 9 of 10 seeds; windings and blockages together within 10 %.
  5c. Built-in causes never disappear by themselves. Misalignment both comes and goes, only at a bearing repair or motor swap.
  5d. Every repaired defect in the graph can be walked from its cause (if it has one) to its closed job, and on to the next defect with the same cause. Every link joins two things that exist, never points back in time, and building the graph changes nothing.
  3. DuPont's puzzle, with all five steps: a stretched crew (one tech per trade, 90 % other work) that inspects every pump every week before anything else, against the same crew that does not. Shown if failures or pump-days out of service are higher with inspections, 10 seeds, 2 years. If not, the journal says so.
  1, 2. Prevention still matters with all five steps on: fewer failures with PM than without in at least 9 of 10 seeds, 3 years.
  9, 15. Replay digests and report files of sim weeks 1 to 3 unchanged; no model involved.
  14. A cause that wears an unknown mode, sits on an unknown pump type or is changed by an unknown job is refused.
  16. No report, KPI or published file names a root cause the pump carries.
- **If a check fails, it is reported. Nothing is tuned to pass.**
