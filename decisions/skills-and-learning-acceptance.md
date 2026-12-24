# 2026-12-24: Skills are general, how a person applies them is not, and people learn: what "done" means (set before the code)

TLDR: Setting the checks for skills and learning before the code, because today a tech is two numbers that never change; when it is built, people get better at what they do, faster beside somebody who shares.

Item: `inbox/engineering/2026-12-23-skills-and-learning.md`. Sim layer only. Every number is invented.

## The model
- **The skill (Matrix):** a catalogue in `ontology/sim.yaml` with the few that today's jobs need: pump maintenance, electrical work, dosing. Each job names its skill; a type of pump may name another one for all
  work on it (dosing pumps, blowers). Instruments wait until a job needs them.
- **The person (package, hidden side):** a level from 0 to 1 per skill, and habits: care, pace, and two new ones, how fast they learn and how willingly they share. The levels start at the numbers already there;
  dosing starts at the electrical one. The two new habits are proposals for the owner, from the backgrounds in the cast file.
- **Learning:** an hour of practice closes a fixed share of the gap to the top. That is the exponential law of practice, argued for in Heathcote, Brown and Mewhort, *The power law repealed*, Psychonomic
  Bulletin & Review 7, 2000. Cited from memory, not read for this. The speeds are invented.
- **Beside somebody better:** learning is faster in proportion to how much better the other one is and how willingly they share.
- **Fading:** a skill not used for 30 days fades slowly towards nothing.
- **Pairs (package, company side):** `org/pairs.csv`, with learner, with whom, and from which week. WaterCo has no such file, and then nobody is paired. The company makes it when it decides to.
  Two people go to one job when both are free. The better one leads; it is not faster, and it costs the hours of both.

## Checks
1. **The catalogue.** A job whose skill is not in the catalogue is refused, and so is a skill nobody's file mentions.
2. **Learning off, nothing changes.** Replay digests of sim weeks 5 to 8 without the new change are the same as before.
3. **Habits show.** Two techs with the same level: one careful and slow, one quick and careless. Over 30 seeds the slow one takes at least 20 % longer per job and does fewer jobs badly.
4. **Practice helps, the right skill only.** A year of work raises the level of the skill used and leaves the others where they were or lower.
5. **Beside somebody who shares.** A beginner at 0.3, two years, 10 seeds: paired with a skilled one who shares ends higher than with a skilled one who does not, and that is at least as high as alone.
   The first beats the last in every seed.
6. **Pairing costs.** A job done by two costs the hours of both, in the truth's labour hours, and is done no faster.
7. **Limits.** Over ten years nobody passes 1 or falls below 0, and nobody at level 0 who never does a job gets better at it. A skill not used for a year is lower than before.
8. **Company fact.** A pair works from its start week. A pair that would start in a finished week is refused by the night, and so is a pair with somebody who is not a tech at work.
9. **Hidden.** No level or habit in the reports, KPIs, grapevine or published state.
10. **Finished weeks stay.** Digests of the weeks before the start week are unchanged.

Start week: 6, `skills-1-learning`.
