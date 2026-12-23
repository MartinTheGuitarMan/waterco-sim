# 2026-12-23: Pump control as a company fact, and wear from starts: what "done" means (set before the code)

TLDR: Setting the checks before the code for two things added to the queue on 2026-12-23, because which pump runs is WaterCo's choice and starting a pump wears it.

Items: `inbox/engineering/2026-12-22-company-facts-out-of-code.md` (pump control) and `2026-12-22-matrix-core-step-1.md` (two clocks). Design: `docs/design/matrix-core-v2.md`, section 2.1.

## Pump control
- Today's rule moves as it is to `org/how-we-work.csv`: a running pump keeps running, then the one with fewest hours; no planned swap; backwash at 00:00 and 12:00 for about 20 minutes. How many pumps are duty stays in the register.
- The sim also understands two rules WaterCo does not use: "duty first", and a swap every so many days. Using them is the company's decision.
- **Checks:** P1. Replay digests and report files of sim weeks 1 to 3 unchanged. P2. In sim week 1 the standby booster pumps never run, as today.
  P3. With a swap every 7 days every healthy booster pump runs within 8 weeks. P4. An unknown rule is refused with the file and the fact named.

## Starts
- Virtual age grows by the hours run plus a weight for each start. The sim counts the starts it already makes; it does not change when pumps start.
- Weights, invented, in hours per start: seal 1, winding 1, bearing 0.1, blockage 0. They stand in `ontology/sim.yaml`.
- Own line on the list of dated changes, `core-1-starts`, sim week 4.
- **Checks:** S1. Same running hours, 10 starts a day against none, 10 seeds, 3 years: more seal and winding defects in at least 9 of 10 seeds; blockages within 10 %.
  S2. With all weights at zero the result equals ageing by hours alone, same seeds. S3. The number of starts the core counts equals the number seen in the recorded running states.
  S4. Replay digests of sim weeks 1 to 3 unchanged. S5. A mode without a start weight is refused.
- **If a check fails, it is reported. Nothing is tuned to pass.**
