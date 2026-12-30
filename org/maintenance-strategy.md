# WaterCo Maintenance — Vision, Mission, Principles, Roadmap

Owner: Maintenance Manager. Draft 2026-12-20. Changes go through `decisions/` and are recorded in the Amendments section at the end;
vision, principles and roadmap are not rewritten in place.

## Vision
Every asset tells us how it's doing before it fails.

## Mission
Keep WaterCo's assets delivering safe water at the lowest total cost — through fact-based maintenance decisions and a working day that gets easier for the people doing the job.

## Always, above everything
**Safety and water quality first.** No efficiency idea, model or KPI overrides it.

## Principles — organised by the four dimensions of Smart Maintenance
Smart Maintenance (Bokrantz et al., 2020) is an organisational design, not a technology. Its four dimensions are the top categories; the principles under each are WaterCo's own.

### 1. Data-driven decision-making
- **Show, don't tell.** Numbers over opinions; prove value before scaling.
- **Rules first, models propose.** Physics and deterministic methods before AI; humans decide what matters.
- **The right technique for the failure mode.** CBM is not vibration.
- **Local first.** Cloud when it earns its place.
- **Data has owners.** Data products and data governance are one thing, not two projects.

### 2. Human capital
- **Experience is data too.** Decades of know-how get captured before they retire, not after.
- **Make the job easier, or don't do it.** A tool the floor doesn't want is a cost.
- **Skills grow with the tools.** Every new capability comes with someone who understands it.

### 3. Internal integration
- **Maintenance and production plan together.** Stops are shared decisions, not fights.
- **Pull, not push.** Changes stick because they help the floor, not because they were decided.
- **Don't bolt it on.** Digital capability is designed into how work is done, not added on top.

### 4. External integration
- **Partners, not hour-sellers.** Vendors share data and outcomes, not just reports.
- **Outsiders welcome.** Ideas from other industries and new players get a fair, cheap test.
- **A pump is a pump.** Learn from wherever the problem is already solved.

### How we improve
- **Aim for ease of improvement, not perfection.**
- **Don't resist it. Engineer it.**

## Roadmap — chapters with gates, not dates
Each chapter starts when the previous gate is passed. **Every chapter must move at least one dimension, and none may fall behind.**
A chapter also needs the simulator to represent it: its sim prerequisites are listed in `docs/sim-roadmap.md` (tagged [for ch. N]).

| # | Chapter | Main moves | Gate |
|---|---|---|---|
| 1 | Baseline (now) | Data: Excel log, MTTR, MTBF, total cost | A few months of log good enough to trust the baseline |
| 2 | Measure what matters | Data: production target, kWh/m³, losses per asset. Internal: shared view with production | Losses visible per asset |
| 3 | Condition monitoring | Data: criticality analysis, right technique per asset. Human: know-how capture. External: first vendor/partner test | First failure caught early, with evidence (the board's 12-month value) |
| 4 | Data products & governance | Data: master asset register, naming, ownership. Internal: ops uses the data weekly | One data product used by operations every week |
| 5 | Decision support | Data: predictions, digital twin. Internal: joint maintenance–production planning | Measurably better decisions |
| 6 | Agentic maintenance | All four: system proposes, people decide; partners plugged in | Falling escalation rate, and trust |

## Maturity score
A simple 1–5 self-assessment per dimension, set at the end of each chapter and logged in `reports/`. Inspired by the Smart Maintenance
measurement instrument (Bokrantz, 2019), which measures the four dimensions with questionnaire items; this score is a simplification,
not the validated instrument.
Chapter 1 starting point: Data 1 · Human capital 2 · Internal integration 1 · External integration 1.

## Amendments
Format: `YYYY-MM-DD — what changed — why — link to decision`.
- 2026-12-21 — Chapter 1's gate now includes a strategy and targets workshop that challenges this strategy and sets the first MTBF and
  MTTR targets — targets need a baseline, and a strategy needs challenging to stay alive —
  [decision](../decisions/2026-12-21-strategy-and-targets-workshop.md)
- 2026-12-30 — The maturity score is also set every quarter (sim time), not only at the end of each chapter; the first time in sim week 13. Each assessment is a file in `decisions/`. Targets for the
  scores are set at the strategy and targets workshop — the scores should follow what happens between chapters too —
  [decision](../decisions/2026-12-30-maturity-assessments.md)
