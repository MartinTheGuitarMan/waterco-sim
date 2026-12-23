status: ready
kind: sim
needs: decisions/2026-12-22-matrix-core-first.md, docs/design/matrix-core-v2.md, decisions/company-facts-acceptance.md

# Matrix core, step 1: pumps age, and PM works

## Want
Defects follow a virtual age per pump and failure mode, and work changes that age (design sections 2.1 and 2.2). Preventive jobs act on
the pump, not only on the log. A job can be done well or badly: a bad one restores less and can plant a new defect.
Age has two clocks, hours and starts (design section 2.1): each start adds to the age, with a weight per failure mode. The sim already starts and stops pumps; in sim week 1 the
raw water pumps start about 65 times each, and the duty pumps at the booster stations not at all. Count those starts, do not invent new ones.
Its start week goes on the list of dated changes: the next sim week that has not run when it is merged. If that list is not on `main` yet, stop and say so in the report.

## Done when
- The checks with their numbers are written in `decisions/matrix-core-step-1-acceptance.md` and committed before the code.
- With the same seeds, taking PM away changes the number of failures (design section 4, check 1).
- Taking PM away saves crew hours in the first quarter, and the saving is gone within the number of years set beforehand (check 2).
- Two pumps with the same running hours, one started often and one not: the one started often fails more from the modes that count starts, and no more from the others.
- With all start weights at zero, the result is the same as ageing by hours alone.
- With no wear-out and no effect of repairs, the failure rate matches today's constant rate within the set tolerance (check 7).
- Virtual age agrees with RePyability on a single-pump case (check 8). It is a test-only dependency, and the test is skipped if it is not installed.
- Replay digests of all weeks before the start week are the same as before (check 9). The weekly report says in one line that KPIs from this
  week on are not comparable with earlier ones, without saying why the plant behaves differently.
- No report, KPI or dashboard text shows virtual age or job quality (check 16).
- Job quality comes in through one function that step 3 can later drive from the person who did the job. In this step it may be a seeded draw.
- The PM interval is the company's, read from its file under `org/` (see `2026-12-22-company-facts-out-of-code`). If that item is not on `main` yet, stop
  and say so.
- Sources 4 and 5 in the design have been read in full, or the pull request says which could not be.
- Pump types, failure modes and jobs, and the links between them, are in a first small `ontology/sim.yaml` that the new code reads; a test refuses a
  mode or job with a missing link (check 14). Nothing more goes in it in this step, and no graph yet.

## Limits
- Every parameter is invented, and says so in the code. No published pump data.
- Do not change when pumps start or which pump runs. That is operation, not physics.
- No inspections, crew limits, spares or root causes; those are later steps.
- Studies 1 and 1b, the level pilot and their seeds are not touched.
- If a check fails, report it. Do not tune until it passes.
