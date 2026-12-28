status: ready
kind: sim
needs: docs/architecture.md, decisions/failures-reach-the-water-acceptance.md, inbox/engineering/2026-12-26-every-event-its-own-luck.md

# The high-lift pumps feel the tank level

TLDR: The high-lift pumps get a pressure to work against, the height up to the water in the reservoirs, because today they give the same flow into a full reservoir as into an empty one.

Pure Matrix; WaterCo never hears of it. The owner asked on 2026-12-26 whether the Matrix has the weakness we found in Miravo. Out in the network it does not. In the plant it does.

## What is there today, read from the code and tried on 2026-12-27
- **Booster stations are right.** WNTR's engine solves them, and the level in the store counts.
- **High-lift pumps have a fixed largest flow,** 500 m3/h each, times what wear leaves of it (`dispatch` in `src/wpc/world.py`). The level only decides how much is *asked* for.
- **Raw water pumps are left as they are.** They lift from the intake to the treatment, never to the reservoirs, so the level there should not reach them.
- **Tried with a quick prototype:** invented pump and pipe, level from empty to full, one pump at full speed: 579 m3/h, 519 at 60 %, 475 when full. Solved by hand and by EPANET, with one, two and three pumps: the same to 0.1 m3/h.
- **What it does to a run** (invented lives, no wear, two weeks in July):

| | Today | Prototype |
|---|---|---|
| All pumps working | nobody short | nobody short, 2 % more pump hours |
| Two of four out | reservoirs run dry, 19,154 m3 missing | lowest level 10 %, nobody short |
| Three of four out | 186,922 m3 missing | 161,244 m3 missing |

**Read honestly.** On a normal day it hardly shows, because the level stays close to 60 %. It matters in a bad week: low reservoirs help the pumps that are left. The size of the effect follows from invented numbers.

## Want
- **A largest flow that follows the height.** Each pump has a curve, the same shape as the booster pumps have in `water.py`. It works against the height up to the water plus the friction in the pipe to the reservoirs.
  Pumps that run together share that pipe, so each gives a little less than it would alone.
- **The drive decides below that.** Every high-lift pump has a variable-speed drive in the plant's list. When less is asked than the pump can give, it gives what is asked, as today.
- **Harder work shows.** The load behind current, vibration and temperature follows flow times height, not flow alone.
- **A worn pump** loses flow the way it does at the booster stations: the curve shrinks along the flow.

| Where | What |
|---|---|
| **Matrix** | the rule: height, curve, shared pipe |
| **Package** | a new small file on the hidden side: the head each pump is built for, the height it starts from, the pipe's length, diameter and roughness. Invented, marked as invented |
| **Run** | one line on the list of dated changes, `water-4-high-lift` |

Use the engine, or the short formula if it is shown to agree with the engine. The builder chooses and says why.

## WaterCo's past stays as it is
- **Start week:** the first sim week that has not run when this is merged. The pull request sets the number, and the night refuses one that reaches back.
- From that week the pumps' readings change a little. The name starts with `water-`, so the weekly report says that key figures are not comparable. That is right here: a rule has changed.

## Done when
The checks, with their numbers, are in `decisions/high-lift-pumps-feel-the-level-acceptance.md`, committed before the code. At least:
1. **Same history.** On the same machine, before and after: every finished week is identical, byte for byte.
2. **Fuller means less.** At full speed the flow falls at every step as the level goes 0, 20, 40, 60, 80, 100 %, with one, two and three pumps.
3. **It agrees with EPANET** within 0.5 % for those cases, and with pumps worn to 100, 80 and 60 %.
4. **A quiet week stays quiet.** Without faults, in January and in the peak week of July on three seeds, the delivered share is the same as today within 0.01 percentage points.
5. **Harder work shows.** At the same flow, a higher level gives a higher load, and never a lower one.
6. **Raw water pumps do not notice.** At the same wanted flow, their largest flow is the same at every level.
7. **Water adds up** in every step, relative error at most 1e-9, over five seeds of 26 weeks with faults. The old check on this still passes.
8. **Dry and full are safe.** Empty reservoirs, full reservoirs, every pump out, and a height no pump can reach: no crash, no flow below zero, and in the last case the flow is zero.
9. **Step length does not matter.** Two pumps out for two weeks, with steps of 5, 15 and 60 minutes: lowest level within 1 percentage point.
10. **Another plant, same code.** The invented second waterworks runs with its own numbers. A plant file with a missing or impossible number stops the run with a message that names it.
11. **Fast enough.** A sim week takes at most 10 % longer than before.
12. The week runs with every language model switched off.

## Traps seen while trying
- **Friction follows the water that flows, not the water that is asked for.** In my first try an empty reservoir asked for so much that the friction stopped the pumps, and the plant died of thirst. Solve flow and friction together.
- **Do not add a column to `machine-types.csv`.** Every finished week has run with that file, and the night refuses when it changes. A new file, remembered from its start week like the network's files, avoids that.
- **500 is no longer the ceiling.** With low reservoirs a pump gives more. The load is cut at 1 today, so look at what current and temperature do above that.
- **The old path stays** for the weeks before the start week.

## Limits
- Wear does not follow load. Today it follows running hours and starts, and this item leaves that alone.
- No level in the treatment, no level in the lake, no new tank. No pressure reading added for the company: what to measure is its decision.
- No energy bill and no pump efficiency.
- If a check fails, report it. Do not tune the invented numbers until it passes.
- The pull request says nothing about what WaterCo's own weeks would have looked like.

## Place in the queue
After `2026-12-26-every-event-its-own-luck.md`. It has no dice of its own, but with own luck in place a before-and-after comparison shows only what the height did.
