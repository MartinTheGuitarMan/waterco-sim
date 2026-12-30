status: ready
kind: sim
needs: docs/architecture.md, docs/design/matrix-core-v2.md, inbox/engineering/2026-12-26-every-event-its-own-luck.md, inbox/engineering/2026-12-27-high-lift-pumps-feel-the-level.md

# A pump can stop for more reasons

TLDR: Pumps also stop on a dip in the power, on their own protection and on faults that today only make them weaker, because the Matrix breaks pumps often enough but knows too few ways for one to stop.

Pure Matrix; WaterCo never hears of it. The owner said on 2026-12-30 that the company runs "a bit too well" and asked for a check against published figures. How pumps wear came out as realistic, on the harsh side. How they stop came out as too kind.

## What is there today, read from the code on 2026-12-30
- **A running pump stops only for a bearing or a winding,** when the fault has fully developed. From `core-6-standing` a standby can also refuse to start.
- **A leaking seal and a blocked strainer never stop a pump,** however long they are left. It only gives less water.
- **Nothing outside the pump stops it.** The power is always perfect, no drive trips and no level switch or sensor is ever wrong.
- **The counting itself is right.** Every stop the Matrix makes is on the company's list with its time. A pump taken out for a planned repair is not a stop, and that is as it should be.

## What the published figures say
- **Seals:** about 60 % of 3,500 pump failures at 18 companies, by the European Sealing Association, read in [a summary](https://reliamag.com/guides/pump-reliability-mtbf-statistics/), not in the original. The summary warns that it is not a representative average.
- **Power:** about 9 voltage dips a year at one small industrial site, worth nearly 6 full interruptions ([study](https://www.scirp.org/journal/paperinformation?paperid=72076)). It is not a waterworks.
- **No good figure was found for short trips at waterworks.** Look for one before the numbers are set, and say so if there is none.

## Want
- **Dips in the power.** They come from outside and hit a place, not one pump: pumps running there at the same moment can stop together. Standing pumps do not notice.
- **Protection.** A pump whose strainer is badly blocked, or whose seal leaks badly, can be stopped by its own protection. The worse the fault, the likelier. A drive or a sensor can also stop a healthy pump.
- **How it comes back.** Some start again by themselves, some are reset from the control room, and some need somebody on site. The standby takes over as it does today.
- **On the list.** Every stop is on the company's list of stops with its time, short ones too. What the company does about them is its own business.

| Where | What |
|---|---|
| **Matrix** | the causes, how the chance follows the fault, how a pump comes back |
| **Package** | how good the power is at each place, in a new small file on the hidden side. Invented, marked as invented |
| **Run** | one line on the list of dated changes, `core-7-stops` |

## Done when
The checks, with their numbers, are in `decisions/more-reasons-to-stop-acceptance.md`, committed before the code. At least:
1. **Same history.** Every finished week is identical. The start week is the first that has not run when this is merged.
2. **Wear is untouched.** Over 40 invented companies and three years, the number of bearing, winding, seal and blockage faults per machine and year is within 5 % of today.
3. **In the published range.** Stops per site and year from the power lie inside a range that is written down with its source before the code runs.
4. **Together.** One dip can stop several running pumps in the same place, never one that stands still and never one somewhere else.
5. **Worse means likelier.** The chance of a protection stop never falls as a blockage or a leak grows, and is zero for a pump without a fault, apart from the drive and the sensor.
6. **It comes back.** Every stop ends by itself, by a reset or by a job. No pump is left standing with nobody told.
7. **Counted once.** Every stop is on the list once with its time, and a stop that belongs to a fault already on the list does not make a second one.
8. **MTTR keeps its meaning.** A short stop that needed no job is not a repair, and does not stand as "without an entry yet" for ever.
9. **The water notices.** A plant-wide dip shows in flow and level, and the water still adds up.
10. **Own luck.** Each dip and each trip has its own dice. Adding them moves no other event.
11. **Another plant, same code.** The invented second waterworks runs, also without the new file, and then its power is perfect.
12. The week runs with every language model switched off.

## Traps
- **Do not raise the wear to get more stops.** Repairs already come more often than the published averages.
- **The on-call engineer** has rules for a tripped pump. A pump that started again by itself must not call anybody out at night.
- **The KPI pairs each job with the last stop on the same pump.** Short stops in between can take the place of the real one.

## Limits
- No long power cut and no use of the generator. That is an item of its own.
- `org/` is not touched. Whether a short stop counts as a failure is WaterCo's to decide.
- If a check fails, report it. Do not tune the numbers until it passes.
- The pull request says nothing about what WaterCo's own weeks would have looked like.
