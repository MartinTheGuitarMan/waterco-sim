# 2026-12-22: Matrix core step 1, pumps age and PM works: what "done" means (set before the code)

TLDR: Setting the checks and their numbers for the first core step before the code, because today a preventive job does nothing to the pump and a figure like MTBF is an input.

Item: `inbox/engineering/2026-12-22-matrix-core-step-1.md`. Design: `docs/design/matrix-core-v2.md`, sections 2.1, 2.2 and 4.

- **Model.** Per pump and failure mode a virtual age v in days. A running day adds one, a standing day half. Defects arrive with the hazard (b/n)(v/n)^(b-1). A job multiplies v by a factor
  just before-to-after (Kijima's model II). One function decides whether a job was done well or badly; here it is a seeded draw, step 3 gives it a person.
- **Parameters, all invented:** bearing b 2.5, n 300 d; seal b 2.2, n 300 d; winding b 1, n 1460 d; blockage b 1, n 243 d. PM leaves 0.40 of the age of bearing and seal when done well, 0.75 badly; a repair
  leaves 0.05 or 0.40 of its own mode's age. 15 % of jobs are done badly. A job plants a new defect in 1 % (well) or 8 % (badly) of cases. They were picked before these checks with a small side
  calculation so that a 90-day PM is worth having at all. So checks 1 and 2 show that the core can behave this way, not that real pumps do.
- **Start:** `core-1-ageing` on the list of dated changes, sim week 4. Before it the old rule runs untouched. A fault under way at the switch runs to its planned repair.
- **Checks (`tests/test_core.py`; long runs use the core alone, day steps, duty pumps always running; numbers as in the design's section 4):**
  1. PM matters: over 5 years, 10 seeds, no PM gives at least 20 % more failures than 90-day PM on average, and more in at least 9 of 10 seeds.
  2. The slow slide: 20 seeds, PM cut after year 2. Crew hours in the first quarter after the cut are lower by at least two standard errors. In years 4 and 5 after the cut the saving per year is at most a fifth of
     the first quarter's, scaled to a year.
  7. Limits: with b = 1 for all modes at today's rates, no effect of any job, and standing counted as running, defects per pump-year at risk are within 5 % of today's 4.25.
  8. Independent: expected failures of one pump with one mode (b 2.5, n 300, factor 0.4) over 1,500 days agree with the model II process in RePyability or its library surpyval within 3 %. Skipped where it is not installed.
  9. Replay digests of sim weeks 1 to 3 unchanged, and all report files of those weeks byte for byte the same.
  14. `ontology/sim.yaml` holds pump types, failure modes and jobs with their links; a mode or job with a missing or unknown link is refused.
  16. No report, KPI table, dashboard or published file holds a virtual age or a job's quality. The weekly report says once, in the first week, that key figures from this week are not comparable with earlier ones,
     without saying why.
  - The PM interval comes from `org/how-we-work.csv`: another interval there gives other failures.
- **If a check fails, it is reported here and in the journal. Nothing is tuned to pass.**
