# 2026-12-22: Matrix core step 3, a real person does the work: what "done" means (set before the code)

TLDR: Setting the checks for work done by people before the code, because today a repair happens first and a technician is drawn afterwards to sign it.

Item: `inbox/engineering/2026-12-22-matrix-core-step-3.md`. Design: `docs/design/matrix-core-v2.md`, sections 2b and 2c.

- **Model.** A job moves noticed, reported, assessed, waiting, scheduled, done, closed; each move has a person, a time and a reason. "Planned" and "learned from" are left out: nobody at WaterCo does either yet.
  A tech takes a job when they have the trade, are at work, are free, and have time to get there. Urgent jobs go first, as today's on-call rule says; the rest are taken in the order they became ready. Nobody ranks them, since
  WaterCo has not decided how. An urgent job outside the shift calls someone in. A job not finished when the shift ends waits for the next free tech.
- **How long and how well** depend on the person: hours x (1.5 - 0.6 skill) / pace; badly done with the chance 0.45 (1 - skill) + 0.25 (1 - care), and 0.10 more on a night call-out.
- **True traits** are the sim's: `ontology/people.csv`, with the reason for each from the person's background. They are a **proposal for the owner**. What the company believes (who has which trade) stays in `org/crew.csv`.
- **Company facts added,** never written down before: half of a tech's day goes to other work than these pumps. Matrix facts added: travel time to each station, and 8 % sick or on leave in a week. All invented.
- **Start:** `core-3-people`, sim week 4, as steps 1 and 2.
- **Checks (`tests/test_core.py`, `tests/test_core_people.py`):**
  10. For every closed repair in a year: states in time order from first sign to closed, each with a person, a time and a reason.
  11. Nobody is on two jobs at once, works outside the shift without being called in, works while absent, or takes a job of a trade they do not have.
  12. Same seeds, mechanical jobs by Leif only against Pelle only, 10 seeds, 3 years: Pelle spends fewer hours per bearing repair and more of his jobs are done badly. A crew with high skill and care gets fewer failures than one with low.
  12b. Stretched (one tech per trade, 90 % other work): jobs waiting grow over the year. Full crew: the mean of the last quarter is at most twice that of the second.
  15. A week runs to the end with no model: the core and the night's rules import none, and every job moves, waits and closes.
  9. Replay digests and report files of sim weeks 1 to 3 unchanged. 16. No company text shows a state, a skill or how well a job was done.
  13. One traced week in plain words for the owner to mark, from another seed than the company's, so nothing about WaterCo's own weeks is given away.
- **If a check fails, it is reported. Nothing is tuned to pass.**
