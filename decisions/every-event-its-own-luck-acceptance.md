# 2026-12-28: Every event its own luck, what "done" means (set before the code)

TLDR: Setting the checks for named random draws before the code, because today one extra hour of work on one pump changes most later faults on all the others, and then two versions of a company cannot be compared.

Item: `inbox/engineering/2026-12-26-every-event-its-own-luck.md`. Sim layer only; no odds, rule or number in `ontology/sim.yaml` changes.

## How a draw gets its name
- **One small place, `src/wpc/luck.py`.** A draw is `Random("luck", seed, name)`, where the name says what it is about: which question, which event, and who when the answer is about a person. Text as the seed, never `hash()`.
- **Which event:** a fault is the pump, the kind and its number among that pump's faults of that kind. A PM is the pump and the day the calendar asked for it. A false report is the round (day, hour, who has it) it came from.
  An ordered check is its name, the machine and the day it fell due. An approved job is its step, its place and which time it is worked on. Nothing is named by a number that counts the whole plant, and nothing by the hour a visit happened to take place.
- **Who takes a job:** each person who can go has a draw of their own for that job, and the highest goes. The odds are even as before, and somebody who was not going to be chosen can be missing without changing the choice.
- **A part's delivery time** is named after the job it was ordered for, or the week the company changed what it keeps.
- **The on-call engineer** has a draw for each time they are asked about that pump and that kind of fault.
- **A log entry** is named after the job it is about, by pump and kind, not by its number.

## The switch
- One line, `luck-1-own`, on the list of dated changes. Before its week the old shared dice are used, in the old order. The core and the on-call rules look at the hour now, the log at the hour the work was done.
- Faults that have begun, parts on their way and jobs given to somebody keep what they had drawn.
- **Start week: 10**, the first that has not run if this is merged on 2026-12-29 before the night. Merged later, the line needs a later week first, or the night refuses to start.

## Checks (`tests/test_luck.py`, unless something else is said)
"The other pumps" are all but the one that got the extra job. **The same fault:** same pump, same kind, begun within 24 hours of the other. Lives are invented, on seeds that are not WaterCo's.
1. **Same history.** Before and after on the same machine: replay digests, weekly reports, KPI files and every other file of nine nights are identical, byte for byte. With the line in place, a state from the old code after nine nights is taken on by the new one. By script, and the numbers in the pull request.
2. **A small change stays small.** The core alone, all steps on, one-hour steps, two years, 20 pairs (seeds 100 to 119). One extra hour on one pump, as a check, a PM and an ordered look, at day 30, 200 and 400: nine cases.
   In each: the median share of the other pumps' faults that stay the same is at least 90 %, and the change in their number has a standard deviation of at most 2.
3. **In the whole sim too.** Water, on-call and log on, one year, 60-minute steps, 10 pairs (seeds 200 to 209), one extra check on day 30. Of the log entries about the other pumps in the life without it, those about a job that is there in both have the same author, symptom, cause, fix and
   spares in at least 90 %. The share of jobs that are there in both is reported too.
4. **The odds are the same.** The core alone with the on-call rules, all steps on, two years, 100 lives on the old dice (seeds 1000 to 1099) and 100 on the new (2000 to 2099). The means agree within two standard errors of the difference for: faults, stops, share of jobs done badly, share of faults
   found early, delivery time of parts and hours of work. With six measures, about one try in four puts one outside by chance alone. If one is outside, the check is reported as not met, and a second look with 400 and 400 fresh lives (3000 to 3399, 4000 to 4399) is reported beside it. Nothing is tuned.
5. **Real causes still spread.** Taking the last part of a kind, and taking a tech away for a month, each change the other pumps' faults, or when they are repaired, in at least 8 of 10 lives.
6. **No hidden pattern.** 4,000 draws each: neighbouring pumps, neighbouring jobs and neighbouring seeds have a correlation below 0.05 in size, and the draws are even (mean 0.5 within 0.02). In a whole life with the log no name is used twice, and a planted clash is found.
7. **Same luck every time.** The same seed gives the same life and log in a new process, with another `PYTHONHASHSEED`.
8. **The existing checks of the core pass on the new dice as well:** `test_core*`, `test_skills`, `test_standing`, `test_checks` and `test_approved`, run once more with the new dice from the first hour. DuPont's puzzle keeps its own rule: if it suddenly shows, say so.
9. **Fast enough.** A year of the core alone and a year of the whole sim take at most 20 % longer.
10. **No language model** is needed: the run has none.

## Left as it is
- Several kinds of fault on one pump share that pump's dice (`Core.rng`). An extra fault may change later luck on the same pump, never on another.
- Standing still, pipes, sick weeks, other work and approved jobs already have dice of their own. The waterworks' measurement noise takes the same number of draws whatever happens.
- Rumours, and the rules Copilot's stand-in for a model, keep theirs: they never change a life. Studies 1 and 1b have their own simulator.
