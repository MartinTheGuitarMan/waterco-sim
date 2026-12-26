status: ready
kind: sim
needs: decisions/2026-12-22-matrix-core-first.md, docs/design/matrix-core-v2.md, inbox/engineering/2026-12-23-failures-reach-the-water-c-pipes.md, inbox/engineering/2026-12-26-every-event-its-own-luck.md

# A standby can fail while it stands still

TLDR: Standing still gets its own effect on a machine, and a machine can refuse to start when it is asked, because a standby is only worth something if it starts, and the sim cannot say today whether one does.

Physics, so it goes ahead of the items that are not. Named as missing in `docs/architecture.md` ("standby pumps that fail to start missing") and as a later step in `docs/design/matrix-core-v2.md`, 2.1.

## Want
- **A third clock.** Hours and starts already age a pump. Standing still does too, in its own way: grease settles, seals dry, a shaft sticks.
- **A fault nobody can see.** A standing machine can have a fault that shows only when somebody or something asks it to start. Until then nothing looks wrong.
- **Asked to start, it starts or it does not.** The same rule whether the control system asks because another pump tripped, or a person asks as a test. A start that works does the machine some good.
- **Two kinds of standby:** the pumps the sim already runs, and the backup generator, which can start and still not carry its load. The generator is a new machine type in `ontology/sim.yaml`.

| Where | What |
|---|---|
| **Matrix** | how standing still works on a machine, and what a start does to it |
| **Package, hidden side** | what state each machine is in on the first day |
| **Package, company side** | nothing new here. When standby machines are started is WaterCo's (`org/how-we-work.csv` has planned swaps already; checks come in `2026-12-25-a-check-the-company-orders.md`) |

## Done when
The checks, with their numbers, are in `decisions/a-standby-can-fail-acceptance.md`, committed before the code. At least:
1. **Off is off.** With the effect of standing still set to zero, the result is the same as before.
2. **Standing still matters.** Over many seeds, a pump that stands for a long time refuses to start more often than the same pump started every month.
3. **Starting is not free.** Started very often, a pump wears from the starts, as today. The best interval is not written in anywhere; a test shows the cost at both ends.
4. **A standby that refuses reaches the water.** At a station with one duty pump and one standby, a trip with a standby that will not start gives that zone less water, and no other zone.
5. **It adds up.** Water and chlorine balances close as before, to 1e-9.
6. **Same rule for both.** A start by the control system and a start as a test have the same chance in the same state.
7. **The repair flow is the ordinary one.** Once the refusal is known, it becomes a job with a person, a part if needed, and hours.
8. **Hidden until asked.** No report, KPI, page or rumour shows a refused start before somebody has seen one.
9. **Finished weeks stay.** Live from the next sim week that has not run when it is merged, on the list of dated changes. Replay digests of finished weeks are unchanged.
10. The week runs with every language model switched off.

## Limits
- Every parameter is invented, set before the first run, and says so. Name a published model for failure on demand, or say that the shape is our own.
- Do not change which pump runs, or when. No starts are added to help WaterCo.
- The pull request says what was built and tested on other seeds, never the state of a machine at WaterCo.
- No power cuts yet, so the generator matters only when it is tested. Power cuts are another item.
- If a check fails, report it. Do not tune until it passes.
