# 2026-12-24: Failures reach the water, part C (pipes leak), what "done" means (set before the code)

TLDR: Setting the checks for leaking pipes before the code, because the network never ages today; when it is built, old pipes start to leak, a leak grows until somebody finds and mends it, and the water it takes has a name.

Item: `inbox/engineering/2026-12-23-failures-reach-the-water-c-pipes.md`. Sim layer only. Every number is invented.

## The model
- **How much a hole lets through:** the orifice equation, q = Cd A sqrt(2 g p), with Cd = 0.75. It is the leak model WNTR documents (Crowl and Louvar, 2002). The solver finds flow and pressure together,
  through EPANET's emitter. A hole keeps its size when the pressure changes; the FAVAD model, where cracks open wider, is left out.
- **When a pipe starts to leak:** the core's own ageing, Weibull and virtual age, in one function that pumps and pipes share. Age counts in calendar days. A longer pipe is many short ones in a row, so its
  life is shorter by length to the power -1/shape.
- **A repair mends one spot** and leaves the pipe as old as it was (Kijima with factor 1).
- **A leak** is one hole per pipe at a time, half way along it. It grows in a straight line to its full size and stays there. Under 1 mm2 it is not counted.
- **Being found:** a leak above a certain flow may reach the street, and then somebody calls. A smaller one runs on, and nobody knows. How WaterCo looks for leaks is its own decision, and it has made none.
- **Being mended:** some days after the call, by an outside contractor. That is a stand-in until WaterCo decides, and is in `plant/`, not in the code.

| Where | What |
|---|---|
| Matrix, `ontology/sim.yaml` and `src/wpc/pipes.py` | materials and how long they last, how leaks grow, how they show |
| WaterCo, `plant/pipes.csv` | each pipe's material, year and zone (length and width are in `links.csv`) |

## Checks
1. **Named, per zone.** The leaked water is a named loss per zone in the balance, and so is its chlorine. Balance error at most 1e-9 in every step and over the run: five seeds, 104 weeks each, everything on.
2. **Off means off.** With leaks switched off the result equals part B exactly, truth and series.
3. **The equation.** For a leak in each pipe the solved flow equals Cd A sqrt(2 g p) at the solved pressure, within 0.1 %. Twice the hole gives between 1.8 and 2 times the flow, since the pressure falls a little.
4. **More pressure, more leak.** Raising the reservoirs so that the pressure at the hole goes up by a third or more raises the flow by the square root of the pressure ratio, within 0.1 %.
5. **Old pipes leak more.** Same pipes, 200 seeds, two years: installed 1950 gives at least three times as many leaks as installed 2010.
6. **Longer pipes leak more.** Four times the length gives 3.6 to 4.4 times as many leaks, over at least 1,000 leaks.
7. **It grows until it is mended.** Between start and repair the hole never shrinks; after the repair the flow is zero and the pipe is as old as before.
8. **Nobody knows about the small ones.** No leak that stayed under the threshold was ever called in, and every repair has a call before it.
9. **A leak lowers the pressure** in its own zone and never raises it anywhere.
10. **No company in the code.** No pipe, zone or company name in `pipes.py`. Another network with other pipes leaks from the same code.
11. **Finished weeks stay,** and pump failures before the start week are the same as before.
12. **The company does not see it.** No leak, call or repair in the series names, the report, the KPIs or the grapevine. It can only see that more leaves the reservoirs.
13. **A broken file stops the run** with a message: a pipe without a row, a row without a pipe, an unknown material, a year in the future.
14. **Fast enough.** One sim week takes at most 1 s more than after part B.

Start week: 6, `water-3-pipes`, the same night as parts A and B.
