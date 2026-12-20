# 2026-12-20: MTTR, MTBF and cost from the log (step 6), what "done" means (set before the code)

- **Who:** Claude Code; the owner approved building the pipeline ("let's build what we have in the pipeline").
- **Scope:** `src/wpc/kpi.py`. The three chapter 1 goals (MTTR, MTBF, total cost of maintenance), each computed twice: **from the log** (what the company can see with a one-time-field Excel log) and **from the truth** (what really happened). The gap between the two is the finding; it is the cost of bad data.
- **Definitions:**
  - **Failure** = a corrective job on a rotating asset. **MTBF (fleet)** = rotating assets times observed hours, divided by the number of failures. Per asset only with at least 2 failures, else none.
  - **MTTR, truth** = mean of (repair time minus trip time) over tripping faults repaired in the window. **MTTR, log** = mean of (logged time minus trip time) for the same jobs, the trip time being what operators saw. Faults that never tripped have no downtime and are left out of both.
  - **Cost** = labour hours times a rate plus spares. Invented prices and hours (in code, as constants). **Truth:** hours and spares of the real job. **Log:** spares as written in the log (an empty field counts as zero) and a flat 4 hours per job, because the log has no labour time.
- **Acceptance checks (in `tests/test_kpi.py`, all must pass):**
  1. Truth MTTR equals an independent hand calculation on a run, and MTBF equals assets times hours over the failure count.
  2. Log MTTR minus truth MTTR equals the mean logging delay of those jobs, and is never negative.
  3. With nobody logging late (delay 0 for all) the two MTTRs are equal.
  4. Per-asset MTBF is none below 2 failures; zero failures anywhere gives none, not an error.
  5. Cost: log cost is below truth cost when spares are left empty; with Copilot accepted by everyone the share of jobs with spares recorded rises and the gap narrows; with a cast of perfect loggers (quality 1) the spares part of both costs is equal except for wrong calls.
  6. A window (a sim week or month) restricts to jobs whose work time falls inside it; same inputs give the same output.
  7. A planted bad input (negative repair time, a log entry for an asset with no failure) is caught.
- **Not in scope:** shift-level KPIs, on-call decisions, energy per cubic metre.
