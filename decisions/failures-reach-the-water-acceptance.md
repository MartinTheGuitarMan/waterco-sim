# 2026-12-24: Failures reach the water, part A (stations and zones), what "done" means (set before the code)

TLDR: Setting the checks for stations and zones before the code, because today a booster station can stop completely and no customer notices; when it is built, a pump that fails takes water from the people behind it.

Item: `inbox/engineering/2026-12-23-failures-reach-the-water.md`. Sim layer only. Every number about the network is invented.

## What was tried first (2026-12-24, scratch code, not in the repository)
WNTR 1.5.0 fits, used through the EPANET 2.2 engine it ships, one steady solution per time step.
- One sim week (2016 steps, seven stations) takes about 0.04 s in the engine.
- The balance closed to 6e-12 over 6,000 random states, **but only when a stopped pump is left out of the network.** A pump EPANET calls closed still passes about 0.0001 m3/h and reports zero.
  So the engine solves the network of what is running, and what cannot be reached gets nothing.
- Setting a pump's status is undone by the engine's own reset unless its *initial* status is set. A first try showed every failure as harmless for that reason. Leaving stopped pumps out avoids this too.
- EPANET has both leaks (emitters) and water quality, so parts B and C need one engine, not two.
- WNTR needs the package `six` without saying so, and has no ready-made build for Python 3.14. The night host already runs 3.13.

## How it is divided
- **The law** (`src/wpc/balance.py`): what goes in comes out, is stored or is lost under a name. Knows no water and no engine.
- **The engine** (`src/wpc/water.py`): given a network, what runs, how worn it is, the level and the demand, it answers flows and pressures. Knows no company.
- **The network** (`plant/`): how WaterCo's stations, pipes and zones really are. The package's hidden side, not `org/`: nobody at WaterCo reads it.
- **Storage** stays one volume, as today.

## Checks
1. **A dead station empties its own zone only.** For each of the seven stations, all pumps out: its zone gets under 0.1 % of its demand, and every other zone's supply changes by under 0.1 %.
2. **A standby that takes over gives no loss.** For each booster pump alone, out for a whole week: every zone gets at least 99.99 % of its demand.
3. **No failures, no change.** Without faults the delivered share equals today's within 0.01 percentage points, on seeds 1 to 3 in January and in the peak week of July.
4. **One pump where two are needed** gives lower pressure in the zone than two, at least 5 m at the July peak, and never more water.
5. **A worn pump gives less.** In a zone with one duty pump, pressure falls at every step as the pump's capacity goes 100, 90, 80, 70, 60, 50 %.
6. **It adds up.** In every step and over the whole run the relative error is at most 1e-9: five seeds, 26 weeks each with faults, plus 2,000 random states of pumps, wear, level and demand. Nothing is
   adjusted to make it fit. A planted error of 1e-6 of the flow stops the run with a message that names the step.
7. **Every loss has a name.** Process water (the 2 % that vanished) and overflow are named. A storage that is made to overfill overflows, and the amount is counted. When the high-lift pumps cannot take what
   the raw water pumps give, the intake follows them: treated water no longer vanishes.
8. **Unmet demand is never a flow.** It is counted as missing supply per zone and is in no balance.
9. **Finished weeks stay.** Replay digests of every week before the start week are the same as on `main`.
10. **The company does not see it.** No zone supply, zone pressure or unmet demand in the historian series, the weekly report, the KPIs or the grapevine, in a run where a station is dead for a week.
11. **Another network, same code.** An invented network with other names, another number of stations and another shape runs. No station, zone or company name in `balance.py` or `water.py`.
12. **A broken network file stops the run** with a message: an unknown node, a zone that cannot be reached with everything running, shares that do not add up to one, a pump that is not in the plant.
13. **Fast enough.** One sim week takes at most 2 s more than today on the day host.
14. **The night is safe.** If WNTR is not installed the new code does not import, so the night host's update rolls back and the night runs on the old code. A network file changed after a week has run with it
    is refused before anything is written.

Start week: 6, `water-1-stations`. Sim week 5 runs tonight, so 6 is right whether the owner merges today or tomorrow.
