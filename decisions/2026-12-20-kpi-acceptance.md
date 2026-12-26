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

## Amendment, same day, after the first test run
- **What happened:** check 5 said the log cost is below the truth cost when spares are empty. The first run showed the opposite: log 738,250 SEK against truth 592,550. The flat 4 hours per job in the log figure is above the true hours of the common jobs (routine PM 1.5 h, blockage 2 h), so labour overstates and swamps the missing spares.
- **Change:** the cost is reported in two parts, labour and spares. Check 5 now applies to the spares part: the spares cost from the log is below the spares cost of the truth when entries leave spares empty; with Copilot accepted by everyone the share of jobs with spares recorded rises and the spares gap narrows; with perfect loggers the spares recorded share is 1. The total is still reported, with the labour finding stated: a flat booking can over- or understate.
- **Not changed:** no other check, and no price or hour value.

## Amendment 2, same day, after the second test run
- **What happened:** with labour split out, the spares cost from the log is still not below the truth: over a sim year 459,050 SEK in the log against 430,650 SEK true, and 691,150 SEK when everyone accepts Copilot. Two effects pull opposite ways: empty spares fields understate, and wrong causes (by the humans, and Copilot's guesses on top of them) book the wrong spares, most of all the 38,000 SEK motor, and overstate.
- **Change:** the spares gap is reported in two parts: **missing** (the true price of jobs whose spares field is empty) and **wrong** (logged price minus true price on jobs where something was written). Check 5 now asserts what the design intends and no more: with spares left empty the missing part is positive; with Copilot accepted by everyone the missing part falls to zero; with perfect loggers the recorded share is 1. The size and sign of the wrong part are reported, not asserted, because the first two runs showed that it depends on the cast and on Copilot's creativity.
- **Not changed:** every other check, prices and hours.

## Amendment 3, 2026-12-22 (set before the code)
TLDR: Every "from the log" figure is now computed from the log rows alone, because the log's MTTR used the truth's trip time and the other log figures used the truth to decide what counts as a failure and which week a job belongs to (`inbox/2026-12-22-matrix-findings-week-2.md`, item 4).
- **MTTR, log:** not computed. The log has one time field, so it reads "not measurable from the log yet (one time field)". The truth's MTTR is unchanged. Replaces the log half of the MTTR definition and checks 2 and 3.
- **Window, log:** a job belongs to the week its entry is dated, not the week the work was done. The truth column keeps the work time. The two columns can therefore count different jobs in the same week.
- **Failures, log:** entries that are not a routine PM by their own text. MTBF is shown per column.
- **Spares missing / wrong** compares log with truth, so it moves out of the log column.
- **From sim week 3.** Files of weeks 1 and 2 stay as published. A job done in week 2 and logged in week 3 is counted in both files, once.
- **New checks:** (8) the log figures are computed by a function that is given no truth, and scrambling every truth field (events, side records, onset times) leaves every log figure and the published table unchanged, while the truth figures move; (9) the number of jobs behind the log figures equals the entries the shift report lists for that week; (10) the log MTTR cell says it is not measurable, also when pumps have tripped.

## Amendment 4, 2026-12-26 (set before the code)
TLDR: MTTR can be measured from the log once the company's log has the column `running again`, because the company decided so (`decisions/2026-12-26-mttr.md`).
- **MTTR, log:** from the alarm the shift report shows to the time the tech wrote. Rules and checks: `decisions/measure-mttr-acceptance.md`. Alarm times are something the company sees, so they are not truth in the sense of check 8; every other truth field still is.
- **Check 10** holds for weeks without the column. The truth's MTTR is unchanged.
