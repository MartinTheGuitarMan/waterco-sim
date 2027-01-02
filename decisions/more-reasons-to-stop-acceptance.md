# 2026-12-30: A pump can stop for more reasons, what "done" means (set before the code)

TLDR: Setting the checks and every number for new ways a pump can stop before the code, because pumps in the sim stop too seldom; when it is built, a dip in the power, the pump's own protection or a drive can stop it, and every stop is on the list.

Item: `inbox/engineering/2026-12-30-more-reasons-to-stop.md`. Pure Matrix.

## How it works
- **Dips in the power** come to a feed. `hidden/plant/power.csv` (invented) gives each feed's place and dips per year. A machine is on the nearest row at or above it; without a row, or without the file, its power is perfect.
  One dip stops each pump that is running on that feed with chance 0.6. A pump that stands does not notice.
- **Protection.** A running pump with a blockage or a leaking seal can be stopped. The chance per running day is `full x ((severity - from) / (1 - from))^2` above `from`, else zero: blockage from 0.5, full 0.5; seal from 0.5, full 0.3.
- **Drive or sensor.** A healthy or worn pump alike: 0.5 stops per running year.
- **How it comes back** (chance of each):

| Cause | By itself, after 5 to 15 minutes | Reset from the control room, after 0.25 to 2 hours | Somebody goes there |
|---|---|---|---|
| Dip | 0.5 | 0.4 | 0.1 |
| Protection | 0 | 0.5 | 0.5 |
| Drive or sensor | 0.4 | 0.4 | 0.2 |

- **Somebody goes there:** the on-call rules for a tripped pump decide when, a tech does an ordinary job of 0.5 hours with no part, and the pump is back when it closes. It goes into the log like any job.
- **On the list:** every stop, with its time, and when it came back if that needed no job.
- **Dice:** each dip, each pump in a dip and each trip has a name of its own. All numbers above are our own, invented.

## Published figures
- Power: about 9 voltage dips a year at one small industrial site, worth nearly 6 full interruptions ([study](https://www.scirp.org/journal/paperinformation?paperid=72076), cited from the work order, not read). Not a waterworks.
  **Range for check 3: from 2 to 9** dips per feed and year that stop at least one pump.
- Short trips at waterworks: **no usable figure found** (one web search on 2027-01-02 gave case studies and vendor pages, no rate). The rates for protection and drives are guesses.

## Checks
1. **Same history.** With the rule from week N, weeks before N are the same as without it: series, faults and log.
2. **Wear is untouched.** 40 seeds, three years, pumps with their standbys covering: bearing, winding, seal and blockage faults per machine and year are each within 5 % of the run without stops.
3. **In the published range.** For every feed with a pump that always has work, over 40 seeds and three years: dips that stop at least one pump, per year, from 2 to 9.
4. **Together.** A dip can stop several running pumps on its feed in the same step, never one that stands still and never one on another feed.
5. **Worse means likelier.** The chance of a protection stop never falls as severity grows from 0 to 1, and is 0 at severity 0.
6. **It comes back.** After a run with many stops, every stop older than its longest wait has come back by itself or by reset, or has a job that is open or done.
7. **Counted once.** Every stop is on the list once. No stop is recorded for a pump that already stands stopped.
8. **MTTR keeps its meaning.** A stop that needed no job is not among the stops the KPI waits for an entry about.
9. **The water notices.** A dip that stops every high-lift pump gives less delivered water in that step than without it, and the water balance still closes.
10. **Own luck.** With every rate at zero the run is the same as without the rule. No two events share a draw.
11. **Another plant, same code.** The second invented waterworks runs without `power.csv`: no dip, other stops as usual.
12. The week runs with every language model switched off.

Start week: 18, `core-7-stops`. Twelve weeks have run on 2027-01-02. If it is merged after week 17 has run, the line needs a later week first, or the night refuses to start.
