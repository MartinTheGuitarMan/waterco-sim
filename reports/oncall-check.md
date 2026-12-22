# On-call engineer check (2026-12-20)

Criteria set first: `decisions/2026-12-20-oncall-acceptance.md`. All nine checks pass (`tests/test_oncall.py` and one in `tests/test_nightrun.py`). One simulated year, seed 2, the rules stand-in with the mandate from the handoff (20,000 SEK).

| | Without the on-call engineer | With it |
|---|---|---|
| Trips | 37 | 38 |
| MTTR from the truth (hours) | 26.3 | 10.0 |
| MTBF, fleet (hours) | 2,296 | 2,261 |
| Decisions written down | - | 138 |
| Above the mandate (inbox items) | - | 3 |
| "Just so you know" messages to the owner | - | 4 |
| Delivered share of demand | 100 % | 100 % |

Read honestly:
- **The engineer cuts MTTR by almost two thirds** (10 h against 26 h), because the stand-in always responds within hours, while the earlier baseline drew a random 4 to 48 hours. The comparison says more about the baseline than about on-call practice: it is the difference between a designed response and a coin flip. The 38 trips against 37 come from the different repair times shifting later faults.
- **Three jobs a year go above the mandate**, all the 38,000 SEK motor. Those wait one to two extra days for the owner and cost the most downtime; nothing in the sim yet lets the owner's answer arrive.
- **Personality shows only at night.** Sara runs a tripped pump on its standby until morning, Jocke calls in a tech at once; in the day both behave the same. The check requires a 0.2 gap in the share deferred; the stand-in gives 1.0 against 0.
- **It is a rules stand-in.** Reasons are templated; there are no safety or quality incidents, no joint decisions with the production manager, no answers from the owner.
- **Update 2026-12-22:** a safety gate was added from sim week 3 (amendment in the criteria file); the table above predates it.
- A fault that has not tripped is decided on when it has fully developed, which assumes somebody noticed it. Nothing in the report shows when it began.
