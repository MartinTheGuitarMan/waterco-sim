# MTTR, MTBF and cost from the log, step 6 (2026-12-20)

Criteria set first: `decisions/2026-12-20-kpi-acceptance.md` (two same-day amendments, both after a test run contradicted my own premise). All checks pass (`tests/test_kpi.py`). One simulated year, seed 2, the cast from `org/characters.md`; 268 jobs, 129 failures, 37 trips. Prices and hours are invented constants in `src/wpc/kpi.py`.

| KPI | From the truth | From the log as written | Copilot accepted by everyone |
|---|---|---|---|
| MTBF, fleet (hours) | 2,302.5 | 2,302.5 | 2,302.5 |
| MTTR (hours) | 26.3 | 56.2 | 56.2 |
| Labour cost (SEK) | 473,525 | 696,800 | 696,800 |
| Spares cost (SEK) | 430,650 | 459,050 | 691,150 |
| of which spares missing | | 188,400 | 0 |
| of which spares wrong | | 216,800 | 260,500 |
| Total (SEK) | 904,175 | 1,155,850 | 1,387,950 |

**Update 2026-12-22 (amendment 3):** the log figures below used the truth in places: the trip time in the MTTR, what counts as a failure, and the week a job belongs to. They now come from the log rows alone, and the log's MTTR reads "not measurable from the log yet". The table is kept as it was run.

Read honestly:
- **MTBF is right** because every repaired fault gets an entry, so the count is the count. This is the one KPI the bad log does not hurt.
- **MTTR is more than twice the truth** (56 h against 26 h). The gap equals the mean logging delay, an identity the test checks: the log time is when somebody wrote it down, not when the pump came back.
- **Labour is overstated by 47 %** because the company books a flat 4 hours per job and most jobs are shorter. That is a modelling choice of mine, stated in the criteria; a flat figure can also understate.
- **Spares are right by accident.** The log's 459,050 is close to the true 430,650 only because two errors cancel: 188,400 SEK of spares never written down, and 216,800 SEK of wrong spares written for the wrong cause (the 38,000 SEK motor in particular).
- **Copilot makes the log complete and makes the cost wronger.** It removes every missing spares entry and the spares cost goes from 6 % too high to 60 % too high, because its spares follow the cause it guessed from what the human wrote, wrong calls included.
- **Creativity did not show in cost.** At a creativity of 0.3 the figures are identical to 0.0, because the stand-in Copilot books spares from its guess of the fault, not from the invented cause. A real model might behave differently; that is for the model-backed step.
- One year, one seed: the sizes are illustrations, not estimates.
