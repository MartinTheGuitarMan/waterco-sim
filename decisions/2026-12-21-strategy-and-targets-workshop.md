# 2026-12-21 — Strategy and targets workshop at chapter 1's gate

Decided by: Maintenance Manager (owner).

**What:** a workshop for the maintenance organisation whose purpose is to **challenge** the current strategy and goals, not confirm
them, and to set the first real MTBF and MTTR targets.

**When:** at chapter 1's gate, once the baseline exists: a few months of log, the first MTTR and MTBF figures, the walkdown's
completeness number and the first maturity scores. The tier 4 reminder flags it when the gate is near.

**Who:** the whole maintenance department, an operator representative (Nadia), and production and quality (Mikael, Helena) for part of it.

**How:**
- **Pre-mortem:** "A year from now the Smart Maintenance initiative has failed. Why?" Everyone writes before anyone speaks.
- **Test each principle against the data:** did we really work rules first, local first? Which principle did we break most often?
- **The floor speaks freely:** what people really think of the log, the tools and the meetings.
- **The radar:** which dimension is falling behind?
- **Targets:** first MTBF and MTTR targets, set from the baseline:
  - per criticality class (tighter for A assets), not one plant average;
  - decide whether MTTR now splits waiting time from repair time;
  - pair every target with a log-quality measure, so the target does not change how people log;
  - add leading indicators (PM compliance, standby tests done on time).

**Output:** dated amendments to `org/maintenance-strategy.md`, each with a reason and a decision; what is kept on purpose is recorded too.

## Amendment, 2026-12-30
**The workshop also sets the targets for the Smart Maintenance scores** (owner), beside MTBF and MTTR. The scores come from the assessments in `decisions/2026-12-30-maturity-assessments.md`.

## Input to the workshop, 2026-12-30: two sets of metrics
From the Maintenance Manager (owner). A starting point for the workshop, not a decision.
- **Business-facing:** MTBF, MTTR, energy, no safety incidents, perfect water quality, no stop in water delivery, cost.
  In the manager's words: "Let’s call it perfect water quality" and "We keep safety as in “ouch”", so safety is about people getting hurt at work, and bad water is its own metric.
- **Internal:** the Smart Maintenance scores "will be the targets for internal processes".
- **How they hang together:** "Then we tie in all our SM goals to these 7." Every Smart Maintenance goal the workshop sets points at one or more of the seven business-facing metrics.

**What there is to measure with today:** MTBF, MTTR and cost come from the log, and the weekly report has the delivered share of demand. The report has
no figure for water quality or for people getting hurt. Energy arrives in chapter 2.
