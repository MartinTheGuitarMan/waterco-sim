status: ready
kind: sim
needs: decisions/2026-12-22-matrix-core-first.md

# Company facts out of the code

## Want
How WaterCo works is read from the company's own files under `org/`, never from constants in `src/`. The rule and the test are in the decision above. Found so far:

| Fact | Today |
|---|---|
| Who is mechanical, electrical, operator | name lists in `worklog.py`, and again in `grapevine.py` |
| On-call rota (Sara and Jocke, every other week) | `oncall.py`, `engineer()` |
| On-call mandate, and what counts as safety | `oncall.py`, `MANDATE_SEK`, `SAFETY_TYPES` |
| Day shift 07:00 to 15:00, and what counts as night | `oncall.py` |
| PM every 90 days on every rotating asset | `worklog.py`, `make_events()` |
| Storage setpoint, 60 % | `world.py`, `SETPOINT` |
| Which pump runs and which stands by, and when they swap | `world.py`, the pump control |
| Labour rate and the flat hours booked per job | `kpi.py`, `RATE`, `LOG_LABOUR_H` |
| How often tier 3 and tier 4 meet | `report.py`, `CFG` |
| Fields in the maintenance log | `worklog.py`, `FIELDS` |

Look for more. If it is unclear which side a fact belongs to, list it in the pull request and leave it where it is.

## Done when
- The checks are written in `decisions/company-facts-acceptance.md` and committed before the code.
- Each fact above has one home under `org/`, in a file a maintenance manager can read and edit without knowing code.
- A value can change from a given sim week. A change that would affect a week already run is refused, with a message that names the week.
- Changing a file changes what happens: tests cover the PM interval, the rota and the mandate.
- A missing or broken file stops the run with a clear message. There is no hidden default in the code.
- With today's values, the replay digests of all weeks and the week 1 and 2 reports are the same as before.
- A test fails if a cast member's name appears as a constant in `src/wpc/`.

## Limits
- Pump control: move today's rule as it is, standby pumps that never run included. Changing it is the company's decision.
- Values stay exactly as they are today. Changing them is the company's business.
- True behaviour stays in the sim: fault rates, pump capacity, demand, part prices, the true plant.
- One group of facts per commit.
