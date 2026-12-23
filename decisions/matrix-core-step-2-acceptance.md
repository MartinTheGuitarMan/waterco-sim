# 2026-12-22: Matrix core step 2, defects can be noticed: what "done" means (set before the code)

TLDR: Setting the checks for noticing and early repair before the code, because today every fault runs its full course and nobody can gain from finding it early.

Item: `inbox/engineering/2026-12-22-matrix-core-step-2.md`. Design: `docs/design/matrix-core-v2.md`, sections 2.3 and 2.4.

- **Model.** Someone who is at a pump with a growing defect sees it with the chance *observation x how visible the mode is x severity squared*. Then they report it, or keep quiet, by their `reports_early`.
  Operators see the treatment plant on their rounds. A tech at a job sees the pumps in the same unit, four times as well, because they stand there with a tool in hand.
  A winding fault shows only to someone electrical. Stations are visited only by techs on a job there. A round gives a false report in 2 % of cases.
- **A reported defect** in a running pump is booked by today's on-call rule: next day shift, at once for safety assets, wait for the owner above the mandate. An early repair takes 60 % of the hours. A false report costs one hour on site.
- **Traits** come from the cast file. Techs have no observation trait there: 0.5 and 0.7 until step 3 proposes theirs. All other numbers are invented and stand in `ontology/sim.yaml`.
- **Rounds** are a company fact and were never written down: the plan of the day in `org/how-we-work.csv` says 10:00, 18:00 and 02:00. The owner may change it.
- **Start:** `core-2-noticing`, sim week 4, the same week as step 1. If the two are merged in different weeks, this one moves.
- **Checks (`tests/test_core.py`):**
  4. Early beats late: over 200 pairs of the same defect with the same seed, for each failure mode, found early means fewer crew hours in every pair and less downtime on average.
  2a. With nobody noticing anything, faults, failures and hours equal those of step 1 alone, same seeds.
  2b. Better observers (0.9 against 0.4, same seeds, 10 seeds, 3 years) find a larger share, and at a lower severity. The chance for one visit never falls as the defect grows.
  2c. False reports come in 2 % of rounds, within three standard errors. Missed, unreported and false ones can each be listed from the truth with person, time and pump.
  2d. Nobody sees anything in a unit they did not visit, and no operator sees a winding fault.
  9. Replay digests and report files of sim weeks 1 to 3 unchanged.
  14. A mode without a sign, or with a sign nobody can see, is refused.
  16. No company text shows a defect nobody reported. The coffee-machine file is the truth's side and may hold it.
- **If a check fails, it is reported. Nothing is tuned to pass.**
