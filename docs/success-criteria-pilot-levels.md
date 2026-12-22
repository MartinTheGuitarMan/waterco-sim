# Level pilot pre-registration: does study 1b's result hold up in a living organisation?

**APPROVED 2026-12-22 by the owner, before any code existed or anything was run.** The pilot is decided in
`decisions/2026-12-22-tier3-level-pilot.md`. From here on changes go only in *Amendments*, dated, with a reason.

TLDR: The pilot runs study 1b's level-only method unchanged on a pilot station with company conditions (repairs, failing transmitters, a dropping link, weather, a human log), on 30 new locked seeds, because 1b only showed that it works in a lab; my own prediction is that it finds the wear but often names the wrong pump.

All numbers are invented. Everything not changed here is as in `docs/success-criteria-1b.md` and the 2026-11-06 freeze in
`docs/success-criteria.md`. Studies 1 and 1b keep their verdicts as run.

## In plain words (for the owner)
- **Question.** The method found every 10 % and 20 % flow loss in the lab. Does it still, when pumps get repaired, transmitters
  drift or freeze, the station link drops, demand follows weather and events, and people write the log?
- **How.** The same simulated station four ways: company or lab conditions, worn or healthy. Same seed, so differences have one cause.
- **Bars.** Study 1b's, twice: for the first wear, and for a second wear after a repair.
- **Where I expect trouble.** Levels cannot say which pump ran; the method counts turns. When the link drops, turns are missed and
  the count can slip, so the alarm may name the other pump.
- **Needed from you:** approval or changes, and the questions in section 9.

## 1. What the company sim cannot do today
The nightly sim logs one combined storage level for the whole network, its high-lift pumps share the load without starting and stopping, and
no wear reaches a tank level at the booster stations. There are no kinks to read. So the pilot gets its own **pilot station**, built on the
study simulator (`wpc.sim`: source tank, two alternating pumps, reservoir, two level transmitters). It runs beside the nightly sim and
changes nothing in it. The result speaks for a station like that, not for every station in the register.

## 2. The pilot station
Physics, pumps, tanks, level noise and control as in study 1, sections 1.1-1.5. A scenario is **140 days**.

### 2.1 Wear and repair
- **First wear:** one pump at random, onset day ~ U[22, 35], D in {5, 10, 20 %}, ramp {3, 14} days, as in study 1.
- **Repair:** 30-40 days after onset (uniform), when the organisation finds it without the method. Flow loss falls to a residual ~ U[0, 3 %].
  The repair never depends on an alarm: in the pilot the method only watches.
- **Second wear:** a pump drawn at random again, onset 24-35 days after the repair, same D and ramp. If it is the repaired pump, the new
  wear starts from its residual.

### 2.2 Company conditions (all on together; off in the lab runs)
| Condition | Rule |
|---|---|
| Level transmitters | faults at study 1's rate, but a freeze lasts 1-48 h, and a drift is 0.05 cm/h for 7-21 days, ending in a recalibration step |
| Station link | both levels missing together: on average once per 10 days, 0.5-24 h (log-uniform) |
| Weather | daily demand factor, AR(1), sd 6 %, 4-day correlation; hot spells once per 60 days, 3-7 days, +15-25 % |
| Events | once per 14 days, +30-50 % for 2-4 h |
| Log | the repair is logged by a cast member with that person's delay (`org/characters.md`); 10 % of repairs are never logged; other corrective entries, unrelated to wear, once per 60 days and pump |

Lab runs have study 1's sensor faults and demand, the same wear and repairs, and no link loss. Bursts, leaks, demand growth and the forced early
fault stay as in study 1 in both.

### 2.3 Runs per seed
Six wear conditions x {company, lab} x {worn, healthy twin} = 24 scenarios. A twin shares every draw except wear and repair of wear. Study 1's
void rule applies to all four versions together. If more than 10 % of the dev scenarios need a redraw, the build stops and the owner decides.

## 3. Arms
| Arm | What it is | Role |
|---|---|---|
| **L** | b-light exactly as frozen in study 1b; one reference, never updated; ignores the log | **primary** |
| R | L, but a corrective log entry on either pump restarts both references from the entry's time (same window and check; no alarms meanwhile) | secondary: is the human log good enough to act on? |
| N | no method: wear is found when the organisation finds it (the repair time) | the twin without the method |

Input to L: the two level series and the two tank areas. R also gets the log rows. Truth is read only in scoring. No model in any arm.

## 4. Seeds and the locked-run rule
- **Dev seeds 41-45:** building and smoke only. Nothing is tuned: every constant of L is frozen, and R has none of its own.
- **Locked seeds 401-430:** run once, logged in `JOURNAL.md` with commit, queue and time. Study 1b's rule on re-runs applies.
- Not used: 1-15, 21-25, 101-115, 201-230 (spent or set aside), 31-35 and 301-330 (reserved by the study 1d draft).
- Compute on the night host only, offline. The verdict script is built and smoke-tested on dev seeds first.

## 5. Metrics
M1-M3 and M7 as before. Scored from the end of a pump's reference window to day 140.
- **Label meaning.** Labels are matched to true pumps once, by the majority of runs in days 1-21, and that match is kept. Study 1b matched over
  the whole scenario, which would hide a slip.
- **Detected, first wear:** an alarm episode on the worn pump that starts between onset and repair. Delay = days from onset.
- **Detected, second wear:** an episode on the worn pump that starts after the second onset. An alarm already open at that onset does not count.
- **Right pump:** the first alarm after an onset is on the worn pump, among wears with any alarm (first wear: before the repair).
- **False alarm:** any other episode, plus one if an alarm is still open 3 days after the repair. Per pump-month, worn and healthy runs pooled.
- **Reported, no bar:** detection by station (an alarm on either pump); lead time (repair time minus first alarm); slips (outages after which
  the labels are swapped); all of these split by hours of link lost.
- Wilson 95 % intervals; pass rules on point estimates; company runs unless "lab" is said.

## 6. Criteria
- **P1, first wear (arm L, company):** D = 20 %: detection >= 90 % (54 of 60), median delay <= 7 days. D = 10 %: >= 70 % (42 of 60), <= 14 days.
  False alarms <= 0.5 per pump-month. Right pump >= 90 %.
- **P2, second wear (arm L, company):** the same detection, delay and right-pump bars. The false-alarm bar is shared with P1.
- **P3, what the company costs (diagnostic):** L in lab minus L in company, in points of detection and right pump. 10 points or more is called a cost.
- **P4, does the log help (diagnostic):** supported if R beats L by 10 points or more on second-wear detection at D = 10 % with no more false
  alarms; falsified if R is below L; else inconclusive.
- **Lead time is reported, not judged.** The time at which the organisation finds the wear is my invention, so it cannot carry a verdict.
- **D = 5 %** is a probe with no bar.

**Verdict wording, fixed now:**
- **"Holds up"** = P1 and P2 pass.
- **"Holds until the first repair"** = P1 passes, P2 fails.
- **"Finds the wear, not the pump"** = every P1 bar passes except right pump, with the bars on detection and delay read per station.
- **"Does not hold"** = detection per station under 50 % at D = 20 % (first wear), or false alarms above 0.5 per pump-month. This one goes first.
- Otherwise **"not shown"**, with the bar that failed.
- If L in the lab runs misses P1's bars, the station is unlike study 1b's and the verdict is **"not decided"**, whatever the rest shows.

Only "holds up" is grounds to propose merging the method into how WaterCo works. That stays the owner's decision.

## 7. Predictions (before any code; 80 % ranges)
| # | Prediction |
|---|---|
| 1 | Lab, first wear: detection 97 % at D = 20 % and D = 10 % (90-100); right pump 95 % (88-100). |
| 2 | Company, first wear, per station: 95 % at D = 20 % (88-100), 90 % at D = 10 % (78-98). |
| 3 | Company, right pump: **60 %** (45-80). About 14 outages in 140 days, and a good share of them hide an odd number of runs. |
| 4 | False alarms 0.3 per pump-month (0.1-0.7), most of them alarms that moved to the other pump after a slip. |
| 5 | The old reference survives a repair: second-wear detection per station within 5 points of the first. |
| 6 | R is worse than L (about 65 %): unrelated entries restart the reference while a pump is wearing. |
| 7 | Verdicts: "finds the wear, not the pump" 50 %, "does not hold" 20 % (false alarms), "not shown" 15 %, "holds up" 10 %, the rest 5 %. |

## 8. Tests before any run
1. With company conditions and repairs off, the first 63 days equal the study simulator's output for the same draws.
2. Water balance, determinism, and twin identity up to the first onset.
3. A repair resets the flow loss to the residual at the repair time; the second wear starts when and where the truth says.
4. A link loss blanks both levels for the same minutes and nothing else.
5. L gives byte-identical alarms to study 1b's code on a stored 1b dev scenario.
6. R restarts on a corrective entry at its logged time, not at the repair time, and ignores routine PM.
7. A planted slip is counted, and makes the right pump wrong under the day 1-21 match.
8. The analysis imports neither the simulator nor the truth.
9. Locked seeds are refused without the explicit flag.

## 9. Limits, the sandbox and open questions
**Limits.** Control acts on the true level, not on a faulty transmitter. Blockages, seal faults and valve changes are left out; a blockage
would look like wear. Runs from one seed share a plant, so the intervals are a little optimistic. Leif's "can you hear it?" is a story check and
is not simulated here.

**Sandbox.** It is a separate step, and its rules start with Ola's answers. Nothing Viktor finds changes these criteria. He may get dev-seed levels
and logs, never truth files or locked seeds.

**For the owner (each with my default):**
1. Must the method name the right pump to pass? *Default: yes, as in 1b.* "Finds the wear, not the pump" is still a useful result, since someone can go and listen.
2. Add an arm that repairs the turn count after a link loss? *Default: no, one change at a time.* If prediction 3 is right, that is the next study, or the pump's running signal is.

**For Chat (company side):** which station plays the pilot station? The register has level transmitters at the two reservoirs and the water tower only, and
no unit with two tanks and two alternating pumps. The criteria do not depend on the answer.

## Amendments
- 2026-12-22: approved by the owner ("Yes", to "Do you approve the level pilot's criteria with both defaults"). Question 1: the method must name the
  right pump to pass. Question 2: no arm that repairs the turn count. No threshold, seed or prediction changed.
