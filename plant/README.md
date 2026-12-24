# The plant as it really is

The hidden side of WaterCo's package: true whether anybody at WaterCo knows it or not. The sim reads it; no report, KPI, dashboard or other company output does. What the company
believes and decides is in `org/`. Everything here is invented and copied from no real network or published example.

- `nodes.csv`: the store, the places where pipes meet, and the zones with their share of the demand and their height above the sea.
- `links.csv`: the pipes, and the stations with their pumps. `pump_m3h` at `pump_head_m` is the working point of one new pump.
- `dosing.csv`: which pump adds what, to which share of the water, and the dose it is set to. The set dose is really WaterCo's own decision and moves to `org/` when the company takes it up.
- `substances.csv`: how fast each one fades in this water.
- `pipes.csv`: what each pipe is made of, when it was laid, and which zone a leak in it is counted to.
- `settings.csv`: stand-ins for what WaterCo has not decided yet.

A file that weeks have already run with cannot be changed: the night refuses. Give a change its own start week first.
