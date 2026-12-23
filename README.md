# WaterCo

**A fictional water utility on a Smart Maintenance journey, simulated end to end: the plant, the data, and the organisation that has to use it.**

WaterCo (the repository is `waterco-sim`; formerly Water Plant Co) supplies safe drinking water to about 100,000 fictional people. It has one treatment plant, a network of
unattended booster stations, a maintenance department of nine, and a board that wants "data-driven maintenance" with demonstrated value
within twelve months. It starts where most real organisations honestly start: calendar-based maintenance, a control system nobody exports
from, and Excel as master data.

Where it is going: [`docs/vision.md`](docs/vision.md). What belongs where: [`docs/architecture.md`](docs/architecture.md).

The repository is two things at once:

- **A living company.** The plant is designed to run every night, one simulated work week per night (built so far: the simulator core, an asset register, a historian on InfluxDB, a maintenance log with a simulated Copilot, weekly shift reports, MTTR, MTBF and cost, and generators for the status block and the grapevine; the nightly launcher runs them on the night host at 22:00, one sim week per night, from 2026-12-20; the on-call engineer is a rules stand-in). Maintenance staff and operators are software agents
  with personalities, management and outside parties are played in conversation, and the maintenance manager (the repo owner) sets the goals
  and makes the calls. Every decision is a file in [`decisions/`](decisions/).
- **A research bench.** Questions about the company are answered as pre-registered studies with simulated ground truth, healthy twins and
  locked seeds, so a claim can be checked rather than believed. Two studies are finished ([below](#completed-studies)).

<!-- status:start -->
**Status:** chapter 1 (baseline) · sim week 1 · maturity: data 1 · human capital 2 · internal 1 · external 1.

Latest decisions: [status block acceptance](decisions/2026-12-20-status-block-acceptance.md); [spend acceptance](decisions/2026-12-20-spend-acceptance.md); [skylink is input](decisions/2026-12-20-skylink-is-input.md).

Built and checked so far: [Grapevine check, the last pipeline step](reports/grapevine-check.md); [Historian check, step 3](reports/historian-check.md); [MTTR, MTBF and cost from the log, step 6](reports/kpi-check.md); [Local-model Copilot check](reports/local-copilot-check.md); [On-call engineer check](reports/oncall-check.md); [Spend counter check](reports/spend-check.md); [Maintenance log and Copilot check, step 4](reports/worklog-check.md).

Open for the owner: 3 items in `inbox/`.

*This block is updated by the night run.*
<!-- status:end -->

## Why

Smart Maintenance is not a technology. Bokrantz et al. (2020) define it, from interviews and focus groups with more than 110 experts in over
20 firms, as an organisational design for managing maintenance in environments with pervasive digital technologies, with four dimensions:
**data-driven decision-making, human capital resource, internal integration and external integration.**

Most demonstrations stop at the first dimension: sensors, a model, a dashboard. WaterCo tries to exercise all four in one place, where the
truth is known. When a failure is caught early, did the data do it, or the technician who heard it? When a pilot dies, was it the model or the
planning meeting? A simulation cannot settle those questions for real plants, but it can make them concrete, repeatable and inspectable.

The Smart Maintenance concept was developed in manufacturing. Whether it transfers to a utility, with 24/7 supply, remote unmanned assets and
regulatory quality requirements, is itself one of the open questions here.

## How it works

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
[`org/characters.md`](org/characters.md). Vision, principles and roadmap are in [`org/maintenance-strategy.md`](org/maintenance-strategy.md). The tiered meeting
structure, built on TPM, is in [`org/meetings.md`](org/meetings.md).

## Roadmap

Chapters with gates, not dates. Each chapter must move at least one Smart Maintenance dimension, and none may fall behind.

1. **Baseline** (now): a maintenance log, MTTR, MTBF, total maintenance cost.
2. **Measure what matters:** a production target, specific energy (kWh/m³), losses per asset.
3. **Condition monitoring:** criticality analysis first, then the right technique per failure mode. Gate: the first failure caught early, with evidence.
4. **Data products and governance:** a master asset register, naming, ownership.
5. **Decision support:** prediction, digital twin, joint maintenance and production planning.
6. **Agentic maintenance:** the system proposes, people decide.

Progress on each dimension is scored at the end of every chapter. The score is a simple self-assessment inspired by the Smart Maintenance
measurement instrument (Bokrantz, 2019), not the validated instrument itself.

## Method

WaterCo follows [Skylink Station](https://github.com/MartinTheGuitarMan/skylink-station) and keeps its method:

This is the follow-up to [Skylink Station](https://github.com/MartinTheGuitarMan/skylink-station), and keeps its method and lessons:
- **Simulate with ground truth.** Every pump, demand pattern, wear ramp and sensor fault is drawn from a seed and logged, so every
  alarm can be checked.
- **Pre-register before code.** Criteria, thresholds and guesses are written down first and changed only by dated amendments; locked
  test seeds stay unread until the verdict. Wrong guesses stay in the record.
- **Healthy twins.** Every degraded run has a twin without the wear, identical until onset.
- **Online learning adapts slow wear away; a reference must be checked before it is trusted.** Skylink's slow-wear test (C9)
  missed 5 of 23 runs because sensor faults poisoned its reference.
- **Rules first, small models for the residue, the big brain to teach.** Per-run flow is arithmetic; models only where rules run out.
- **Loop engineering.** The owner is CEO/CTO, Claude is lead engineer and project manager, small local models are the workers.

## Completed studies

### Study 1 and 1b: virtual pump sensors

**Can changes in tank level alone act as "virtual sensors" that detect pump degradation, early enough to act and without crying wolf?**

The idea in one line: a tank keeps its own accounts. Level change × tank area = inflow − outflow, so every pump start and stop
leaves a mark in the level's slope, and the size of that mark is the pump's flow. A worn pump moves less water against the same lift.

Start with the most basic version: **tank levels only**, no pump on/off signals, no current, no setpoints, and see how far it goes.
Richer signals are later arms, each pre-registered on its own.

Status: **study 1 answered, 2026-11-07: not shown.** On the 15 locked seeds the primary arm detects 63 % of 20 % wear and 47 % of 10 % wear
(bars 90 % and 70 %), with 0.01 false alarms per pump-month and the right pump every time. The same method without the 30 % demand check on the
reference detects every 20 % and 10 % run (100 %), so levels alone can see pump wear when the reference is not starved; as pre-registered,
that is a finding next to the verdict, not the verdict. Numbers: [`reports/verdict-study1.md`](reports/verdict-study1.md). Criteria, arms and seeds: [`docs/success-criteria.md`](docs/success-criteria.md).

Study 1b answered, 2026-11-14: **Yes with a light check.** A new study on 30 new locked seeds changed one thing: the reference check screens sensor faults only
and no longer rejects runs because demand moved. The primary arm (b-light) detects 100 % of 20 % wear and 100 % of 10 % wear (bars 90 % and 70 %),
65 % of 5 % wear, with 0.03 false alarms per pump-month and the right pump every time, and every pump got a reference (the full check: 54 %, and 52 % and 47 % detected).
The demand check was the cause (C5 supported, 48 points). This does not overturn study 1's verdict, which stays "not shown, as registered". Numbers:
[`reports/verdict-study1b.md`](reports/verdict-study1b.md). Criteria: [`docs/success-criteria-1b.md`](docs/success-criteria-1b.md).

## Limitations

Read these before citing anything from this repository.

- **Everything is simulated and invented.** No real plant, utility, vendor or person. Numbers come from a simulator built to be plausible,
  not calibrated against field data.
- **People are parameters.** Logging habits, trust in AI and appetite for change are modelled as a handful of numbers per character. The
  human side of maintenance is the hardest part to simulate, and this is a sketch of it, not a model of it.
- **Agent decisions are model outputs.** They are logged, reviewable and can be overruled, but they are not evidence of how people decide.
- **One plant, one author.** A practitioner's sandbox, not peer-reviewed research. Pre-registration protects the studies against moving
  goalposts; it does not make the simulator right.
- **Transfer is not shown.** A result here is a hypothesis for a real plant, not a finding about one.

## Contribute

The board has accepted the proposal for adopting Smart Maintenance, and **you are the External Integration part.**
Follow the story, pitch a character, a plot twist, a failure mode or a technology. Vendors are welcome, under fictional names.
See [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Layout

- `org/`: characters, maintenance strategy.
- `decisions/`: one file per decision. If it is not there, it has not been decided.
- `inbox/`: decisions waiting for the maintenance manager.
- `reports/`: weekly reports, KPIs, study verdicts.
- `docs/`: handoffs, the chronicle, the simulation roadmap, design notes, pre-registrations (`success-criteria*.md`), the daily loop.
- `JOURNAL.md`, `BACKLOG.md`: what was tried and found; what is next.
- `src/wpc/`, `tests/`: code. `make test` runs the tests.

## References

- Bokrantz, J., Skoogh, A., Berlin, C., Wuest, T. & Stahre, J. (2020). Smart Maintenance: an empirically grounded conceptualization.
  *International Journal of Production Economics*, 223, 107534. https://doi.org/10.1016/j.ijpe.2019.107534
- Bokrantz, J., Skoogh, A., Berlin, C., Wuest, T. & Stahre, J. (2020). Smart Maintenance: a research agenda for industrial maintenance
  management. *International Journal of Production Economics*, 107547. https://doi.org/10.1016/j.ijpe.2019.107547
- Bokrantz, J. (2019). *Smart Maintenance – maintenance in digitalised manufacturing*. Doctoral thesis, Chalmers University of Technology.
