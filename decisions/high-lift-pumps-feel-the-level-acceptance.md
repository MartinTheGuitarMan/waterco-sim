# 2026-12-30: The high-lift pumps feel the tank level, what "done" means (set before the code)

TLDR: Setting the checks for the high-lift pumps' head before the code, because today they give the same flow into a full reservoir as into an empty one; when it is built, low reservoirs help the pumps that are left.

Item: `inbox/engineering/2026-12-27-high-lift-pumps-feel-the-level.md`. Sim layer only. Every number is invented.

## The rule
- **One pump:** the head-flow curve of the booster pumps in `water.py` (no flow at 4/3 of the built head, the nominal flow at the built head, twice the nominal flow at none). Those three points lie on `H(q) = H x (4/3 - (q/Q)^2 / 3)`. Wear shrinks the curve along the flow.
- **The head:** the height from where the pumps start up to the water in the reservoirs, plus the friction (Hazen-Williams) in the shared pipe for the water that really flows. Flow and head are solved together.
- **The drive:** asked for less than the pumps can give, they give what is asked, in the same order as today.
- **The load** behind current, vibration and temperature is flow times head over the same at the built point. It is not cut at 1 for these pumps: the curve itself keeps it under 1.03. A pump runs if it gives more than 2 % of its nominal flow.
- **Formula, not engine:** the plant's way from high-lift to reservoirs is one pipe and pumps beside each other, so the short formula is used, and check 3 holds it against EPANET.

## The numbers, and how they were chosen
`hidden/plant/high-lift.csv`. Chosen by one design rule, before any check was run: **a new pump is built to give its nominal 500 m3/h when the three duty pumps run and the reservoirs stand at 60 %.** So a normal day has the capacity it has today.
Built head 40 m for each pump; one pipe of 1800 m, 600 mm, roughness 120 (about 6.5 m of friction at 1500 m3/h); the pumps start from 25 m above the sea. The reservoirs' ground (55 m) and depth (6 m) are already in `nodes.csv`. No number is changed to make a check pass.

## Checks (`tests/test_highlift.py`, unless something else is said)
1. **Same history.** On the same machine, before and after: the reports and state of nights 1 to 10 are identical, byte for byte, the replay digest of week 10 is the same, and the new code takes night 11 on a state the old code left after night 10. By script, numbers in the pull request.
2. **Fuller means less.** At full speed the flow falls at every step as the level goes 0, 20, 40, 60, 80, 100 %, with one, two and three pumps.
3. **It agrees with EPANET** within 0.5 % for those cases, and with pumps worn to 100, 80 and 60 %.
4. **A quiet week stays quiet.** Without faults, in January and in the peak week of July, seeds 1 to 3, the delivered share is the same with and without the rule within 0.01 percentage points.
5. **Harder work shows.** At the same flow a higher level gives a higher load, never a lower one.
6. **Raw water pumps do not notice.** With one raw water pump left and more wanted than it can give, it gives the same at every level of the reservoirs.
7. **Water adds up** in every step, relative error at most 1e-9, five seeds of 26 weeks with faults and every rule on. The old check on this still passes.
8. **Dry and full are safe.** Empty reservoirs, full reservoirs, every pump out and a height no pump can reach: no crash, no flow below zero, and in the last case no flow.
9. **Step length does not matter.** Two pumps out for two weeks, steps of 5, 15 and 60 minutes: lowest level within 1 percentage point.
10. **Another plant, same code.** The invented second waterworks runs with its own numbers. A missing file, a pump without a row, a row for another pump or an impossible number stops the run with a message that names it.
11. **Fast enough.** A sim week takes at most 10 % longer than without the rule.
12. **Flow and head belong together:** in any step, the head used is the height plus the friction of the flow that came out, within 1 mm.
13. **No language model** is needed: the nights in check 1 run with `--no-copilot`.

## Start week
`water-4-high-lift`, **sim week 11.** Sim week 10 runs the night of 2026-12-30, so 11 holds if this is merged before the night of 2026-12-31. Merged later, the line needs a later week first, or the night refuses to start.

## Result, 2026-12-30
- **1: met, except for `state.json`.** Every report and every other file of nights 1 to 10 is identical byte for byte, so is the replay digest of week 10 (`300e7c3a…`), and the new code ran night 11 on the old code's state. `state.json` itself differs: it records the commit and files each week was made with, and lists the new line. "State identical" was written too strictly.
- **2 to 6, 8 to 10:** met. At full speed, level 0 to 100 %: one pump 642 to 553 m3/h, two 1197 to 1029, three 1633 to 1402. Lowest level with two pumps out, steps of 5, 15 and 60 minutes: 54.4, 54.3 and 53.9 %.
- **11:** met: a week took 0.214 s against 0.203 s on the day host.
- **12:** met after a fix. The old rule "a remainder under 1 m3/h goes to nobody" left the head 6 mm out; with the lift on, all that is asked is now given.
- **13:** met.
