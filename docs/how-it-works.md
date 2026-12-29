# How it works

The longer version, moved here from the README on 2026-12-23. What belongs where is in [`architecture.md`](architecture.md).

## Why

Smart Maintenance is not a technology. Bokrantz et al. (2020) define it, from interviews and focus groups with more than 110 experts in over
20 firms, as an organisational design for managing maintenance in environments with pervasive digital technologies, with four dimensions:
**data-driven decision-making, human capital resource, internal integration and external integration.**

Most demonstrations stop at the first dimension: sensors, a model, a dashboard. WaterCo tries to exercise all four in one place, where the
truth is known. When a failure is caught early, did the data do it, or the technician who heard it? When a pilot dies, was it the model or the
planning meeting? A simulation cannot settle those questions for real plants, but it can make them concrete, repeatable and inspectable.

The Smart Maintenance concept was developed in manufacturing. Whether it transfers to a utility, with 24/7 supply, remote unmanned assets and
regulatory quality requirements, is itself one of the open questions here.

## The daily loop

```mermaid
flowchart LR
  subgraph Night["Night run (one sim week per night)"]
    SIM["Plant simulator<br/>physics, demand, wear, faults<br/>seeded, with ground truth"] --> HIS[("Historian<br/>InfluxDB")]
    SIM --> LOG["Maintenance log<br/>(Excel, chapter 1)"]
    HIS --> OPS["Local agents<br/>operators, first-line techs"]
    OPS -->|routine| LOG
    OPS -->|escalation criteria met| ONC["On-call engineer<br/>within mandate"]
  end
  ONC -->|above mandate:<br/>status quo + item| INBOX["inbox/"]
  INBOX --> MGR["Maintenance manager<br/>(the owner)"]
  MGR --> DEC["decisions/"]
  DEC --> ENG["Engineering<br/>(code assistant, on branches)"]
  ENG -->|merge = rolled out| SIM
  Night --> REP["reports/<br/>weekly report, KPIs"]
  REP --> MGR
```

- **The simulator is standalone.** Plant physics, demand, degradation, fault injection and log generation run without any agent. Agents
  consume the simulation through interfaces (historian, log, tools), so their brains can be swapped without touching the plant.
- **Rules first, models propose.** Deterministic rules and physics answer what they can. Local models take the routine residue. Cloud models
  are an escalation, not a default, and the share of work solved locally (the escalation rate) is tracked as a result in its own right.
- **The past cannot change unnoticed.** Every night replays the whole life. It saves a fingerprint and the sums of each finished week, on the night host only, and stops before writing anything if one comes out differently.
- **The night never waits for the manager.** An on-call engineer decides within a written mandate. Safety and water quality are acted on
  first and explained afterwards; anything above the mandate keeps the status quo and lands in `inbox/` for the morning.
- **Engineering changes the plant; operations runs it.** Changes go through branches and merges, so every initiative has a history,
  including the pilots that were never merged.

## The organisation

| Role | Played by | Does |
|---|---|---|
| Maintenance manager | the repo owner | strategy, goals, priorities, final gate on anything costly or irreversible |
| Maintenance engineers (2), techs (6) | software agents with character sheets | improvement work, corrective and preventive maintenance |
| Operators | local small models | rounds, observations, basic maintenance, first-line triage |
| Management, quality lab, procurement, IT/OT | the consultancy (a chat assistant), in meetings | budgets, production pressure, compliance, "where's the value?" |
| Vendors, a CBM firm, an AI startup | the consultancy, and you | external integration |
| Simulation engineering department | a code assistant | builds and changes the system, never runs it |
| Consultancy | a chat assistant | helps the manager with the company side (meetings, decisions, characters, strategy) and plays the cast when needed |

The cast, with personalities and the parameters that make their behaviour show up in the data, is in
[`org/characters.md`](../org/characters.md). Vision, principles and roadmap are in [`org/maintenance-strategy.md`](../org/maintenance-strategy.md). The tiered meeting
structure, built on TPM, is in [`org/meetings.md`](../org/meetings.md).

## Roadmap

Chapters with gates, not dates. Each chapter must move at least one Smart Maintenance dimension, and none may fall behind.

1. **Baseline** (now): a maintenance log, MTTR (from the alarm to the time a tech wrote, once the log has that column), MTBF, total maintenance cost.
2. **Measure what matters:** a production target, specific energy (kWh/m³), losses per asset.
3. **Condition monitoring:** criticality analysis first, then the right technique per failure mode. Gate: the first failure caught early, with evidence.
4. **Data products and governance:** a master asset register, naming, ownership.
5. **Decision support:** prediction, digital twin, joint maintenance and production planning.
6. **Agentic maintenance:** the system proposes, people decide.

Progress on each dimension is scored at the end of every chapter. The score is a simple self-assessment inspired by the Smart Maintenance
measurement instrument (Bokrantz, 2019), not the validated instrument itself.

## Method

This is the follow-up to [Skylink Station](https://github.com/MartinTheGuitarMan/skylink-station), and keeps its method and lessons:
- **Simulate with ground truth.** Every pump, demand pattern, wear ramp and sensor fault is drawn from a seed and logged, and every event has luck of its own, so every
  alarm can be checked.
- **Pre-register before code.** Criteria, thresholds and guesses are written down first and changed only by dated amendments; locked
  test seeds stay unread until the verdict. Wrong guesses stay in the record.
- **Healthy twins.** Every degraded run has a twin without the wear, identical until onset.
- **Online learning adapts slow wear away; a reference must be checked before it is trusted.** Skylink's slow-wear test (C9)
  missed 5 of 23 runs because sensor faults poisoned its reference.
- **Rules first, small models for the residue, the big brain to teach.** Per-run flow is arithmetic; models only where rules run out.
- **Loop engineering.** The owner is CEO/CTO, Claude is lead engineer and project manager, small local models are the workers.
