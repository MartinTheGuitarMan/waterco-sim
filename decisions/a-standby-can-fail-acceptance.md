# 2026-12-26: A standby can fail while it stands still, what "done" means (set before the code)

TLDR: Setting the checks and every number for machines that may refuse to start before the code, because a standby is only worth something if it starts; when it is built, standing still has its own effect, and it shows only when somebody or something asks.

Item: `inbox/engineering/2026-12-25-a-standby-can-fail.md`. Sim layer only.

## How it works
- **A third clock:** days since the machine last ran. It goes back to zero when the machine starts.
- **A hidden fault.** While it stands, the chance that it has stuck grows as 1 - exp(-(days / 400)^1.5): about 2 % after a month, 9 % after 80 days, 58 % after a year. Each standstill has its own draw, from a stream of its own, so
  the result does not depend on the step length or on when anybody looks.
- **Asked to start,** by the control system or by a person, the same rule answers. If it has stuck it refuses, is out, and becomes an ordinary job: 3 hours, pump maintenance, no part. A good job leaves 5 % of the days standing on the
  clock, a poor one 40 %, as for other repairs. If it starts, the clock is at zero, and the start wears it as every start does today.
- **A repair that ends** with the pump back in service includes a run, so it also puts the clock at zero.
- **The backup generator** is a new kind of machine. It has the same clock, and a second one for days since it last carried load: 1 - exp(-(days / 700)^1.5). It can start and still not carry its load. That job takes 5 hours.
  Nothing asks it to start yet, except a person who tests it.
- **The first day** is in `hidden/plant/standing.csv`: how long each standby had stood. Drawn once by a rule set here, `random.Random("standing, first day")`, in file order, rounded to 10 days: pumps uniform 60 to 400, the generator 30 to 400 standing and 200 to
  1,000 without load. Duty pumps start at zero. Nobody has looked at what this gives on WaterCo's seed.
- **Shape and numbers are our own,** invented. The idea, a failure on demand that builds up between tests, is standard in reliability work (the standby failure rate model, for instance in NUREG/CR-6823; cited from memory, not read).

## Checks
1. **Off is off.** With the effect at zero, truth, series and log are the same as without the change, over 5 seeds and half a year.
2. **Standing still matters.** Over 400 machines, one asked after a year refuses more often than one started every month over the same year has refused at any single start: at least 40 % against at most 5 % per start.
3. **Starting is not free.** One standby pump, two years, 40 seeds, started 24 times a day, monthly and yearly: refusals per start rise with the interval, seal and winding defects rise with the number of starts. No code or file holds a best interval.
4. **A standby that refuses reaches the water.** For each of the four stations with one duty and one standby: duty out and standby stuck gives that zone under 0.1 % of its demand in the first hour, and every other zone changes by under 0.1 %. With a standby that starts, no loss.
5. **It adds up.** Water and chlorine balances close to 1e-9 in runs with refusals, 3 seeds.
6. **Same rule for both.** 400 machines in the same state: the control system and a person get the same answer from every one.
7. **The ordinary repair flow.** Every refusal has a job with a person, hours, travel and an on-call decision, and the pump is back when it closes.
8. **Hidden until asked.** With a stuck standby that nobody has asked, the reports, KPIs, rumours and published state are the same, letter for letter, as with a sound one.
9. **Finished weeks stay.** Replay digests of sim weeks 1 to 8 are the same as on `main`.
10. **No language model** is needed: the run has none.
11. **The generator** can refuse, start without carrying load, or carry it, and a load test finds what a plain start does not.

Start week: 9, `core-6-standing`. Week 7 runs tonight and week 8 tomorrow. If it is merged after week 9 has run, the line needs a later week first, or the night refuses to start.
