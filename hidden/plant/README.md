# The plant as it really is

Everything here is invented and copied from no real network or published example.

- `nodes.csv`: the store, the places where pipes meet, and the zones with their share of the demand and their height above the sea.
- `links.csv`: the pipes, and the stations with their pumps. `pump_m3h` at `pump_head_m` is the working point of one new pump.
- `dosing.csv`: which pump adds what, to which share of the water, and the dose it is set to. The set dose is really WaterCo's own decision and moves to `org/` when the company takes it up.
- `substances.csv`: how fast each one fades in this water.
- `pipes.csv`: what each pipe is made of, when it was laid, and which zone a leak in it is counted to.
- `standing.csv`: how long each standby had stood on the first day, and how long the generator had gone without load. Drawn once by the rule in `decisions/a-standby-can-fail-acceptance.md`.
- `facts.csv`: what nobody at WaterCo has written down about the plant. It becomes known when somebody is sent to find out. Drawn by the rule in `decisions/a-check-the-company-orders-acceptance.md`.
- `goods.csv`: what suppliers can deliver, what they promise and when they really come. Numbers set in `decisions/approved-jobs-acceptance.md`.
- `settings.csv`: stand-ins for what WaterCo has not decided yet.
- `asset-notes.csv`: what a walkdown would hear about an asset.
