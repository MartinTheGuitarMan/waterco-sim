# The plant as it really is

Everything here is invented and copied from no real network or published example.

- `machines.csv`: every machine the sim runs, with its place and year. **The order of the rows decides each machine's chances,** so a sorted file gives another history.
- `as-found.csv`: the plant as a walkdown finds it. It is a list of its own and does not have to agree with `machines.csv`.
- `machine-types.csv`: normal size, load, current, vibration and temperature of each type.
- `works.csv`: how much water people want and when, what the plant uses itself, and how fast the storage is refilled.
- `travel.csv`: hours to a place, one way. A place without a row takes the nearest one above it.
- `power.csv`: how often the power dips at each place. A machine is on the nearest row above it; without a row, or without the file, the power there is perfect. Invented.
- `parts.csv`: what a part costs, what the supplier promises and when it really comes.
- `nodes.csv`: the store, the places where pipes meet, and the zones with their share of the demand and their height above the sea.
- `links.csv`: the pipes, and the stations with their pumps. `pump_m3h` at `pump_head_m` is the working point of one new pump.
- `high-lift.csv`: what the high-lift pumps work against: the head each is built for, the height they start from, and the shared pipe up to the reservoirs.
- `dosing.csv`: which pump adds what, to which share of the water, and the dose it is set to. The set dose is really WaterCo's own decision and moves to `org/` when the company takes it up.
- `substances.csv`: how fast each one fades in this water.
- `pipes.csv`: what each pipe is made of, when it was laid, and which zone a leak in it is counted to.
- `standing.csv`: how long each standby had stood on the first day, and how long the generator had gone without load. Drawn once by the rule in `decisions/a-standby-can-fail-acceptance.md`.
- `facts.csv`: what nobody at WaterCo has written down about the plant. It becomes known when somebody is sent to find out. Drawn by the rule in `decisions/a-check-the-company-orders-acceptance.md`.
- `facts-dated.csv`: the same, but holding from a sim week on, so that it can be added without moving the weeks that have run. `is it there` with the answer `no` takes a machine away from that week. Drawn by the rule in `decisions/is-the-dosing-pump-there-acceptance.md`.
- `goods.csv`: what suppliers can deliver, what they promise and when they really come. Numbers set in `decisions/approved-jobs-acceptance.md`.
- `settings.csv`: stand-ins for what WaterCo has not decided yet.
- `asset-notes.csv`: what a walkdown would hear about an asset, also one that is gone.
