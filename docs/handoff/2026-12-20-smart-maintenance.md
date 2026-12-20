# WaterCo — Handoff: Smart Maintenance chapter (decided 2026-12-20)

## Purpose
WaterCo is a fictional municipal water company on its smart maintenance journey.
The repo is a living simulation plus story: the company, its data and its digital side evolve chapter by chapter.
Uses: public write-ups, test bench for CBM methods (deterministic + ML + GenAI), local-first agent experiments, demo data (made-up vibration data).

Ground rules
- Physics + open data + own code only. No real plant, company, product or person.
- Licences: code Apache-2.0 or MIT, data CC BY (decide before going public).
- Nothing is secret — cloud models are allowed — but strategy is **local first**.

## Roles
| Who | Role |
|---|---|
| Owner | Maintenance Manager — strategy, goals, final gate on decisions |
| Chat assistant (the consultancy) | Helps the owner with the company side: meetings, decisions, characters, strategy, posts. Plays management and everyone outside maintenance (CEO, CFO, production manager, quality lab, procurement, IT/OT, vendors, CBM firm, AI startup, board) when needed |
| Code assistant (the simulation engineering department) | Builds and changes the simulation: sim, data, dashboards, tooling |
| Agents | Specialists (vibration analyst, reliability eng., data eng.) |
| Local agents / minions | Operators and first-line techs at the edge |

Maintenance org (defined by the owner)
- **Maintenance Manager** — strategy and goals
- **Maintenance Engineers (2)** — mech/reliability + electrical/instrumentation/automation; advise on strategy, design and run maintenance processes, innovation, improvements
- **Maintenance Techs (6)** — 2 mech, 2 electrical/instrumentation, 2 combo; execution, corrective + preventive, work with engineers. Daytime + rotating on-call
- **Operators (~7–8, five-shift)** — 2 day / 1 night; basic maintenance (TPM autonomous maintenance), cooperate with techs/engineers

## Company frame 2027 (set by management)
1. Delivery: avg 1,000 m³/h compliant water, 1,500 m³/h peak capacity at all times; no unplanned supply interruption
2. Quality: 100% compliance (turbidity, residual chlorine, pH, micro as lagging)
3. Energy: specific energy −5% vs baseline (~0.45 kWh/m³ — sim value)
4. Cost: maintenance budget 15 MSEK/yr incl. staff, flat
5. Smart maintenance: demonstrated value within 12 months

Maintenance goals (owner, chapter 1)
- Basic MTTR and MTBF
- Total cost of maintenance
- Simple logging of maintenance activities in Excel — nothing else yet
- First digital helper: Copilot, to improve log quality

## The plant
- Serves ~100,000 people. 24/7 production.
- 2 treatment lines (redundancy).
- ~15–20 critical rotating assets: raw water pumps (3, N+1), backwash pumps + blowers, dosing pumps, high-lift pumps (4).
- Network: 6–8 unmanned booster stations (2–3 pumps each, duty/standby), 2–3 reservoirs/water towers, telemetry over 4G/radio that sometimes drops.
- Asset hierarchy starts with a `site` level even though there is one site (more plants may come with demand).

## Maturity at start: Chapter 1
Calendar-based PM, SCADA nobody exports from, Excel as master data.
Data always starts bad — that is intended.

Maintenance log (Excel) fields
- Asset ID (**dropdown** from asset list)
- Symptom
- Cause
- Fix
- Time (simple — no reported/started/finished split for now)
- Spare parts used

Copilot helper (simulated)
- Played by a local model or Haiku.
- Fills missing fields, standardises wording, nudges on missing spares.
- Has a configurable rate of "too creative" completions (invented causes) — measurable. Point: AI can improve log quality without improving its truth.

## Story arc (loose, evolves)
1. Reactive/calendar → 2. Measure output (target, kWh/m³, OEE-like) → 3. Condition monitoring (vibration, temp, process) → 4. Data products + governance → 5. Prediction / decision support / digital twin → 6. Agentic (system proposes, human gates).
Include failures: pilot purgatory, vendor lock-in, bolted-on sensors.
CBM ≠ vibration: vibration is one technique among several.

## Technical setup
- **Sim runs on the night host.** The day host may add local model capacity (see open questions — conflicts with the current rule never to compute on the day host).
- **Hard rule: the sim must not depend on ai-henchmen (mcp-minion).** The sim core (plant physics, degradation, fault injection, historian writes, log generation) runs standalone. ai-henchmen is the foundation for the agent layer, which consumes the sim through interfaces (historian, log, MCP tools) — swappable brains, no coupling back into the core.
- Historian: **InfluxDB** + Grafana. Verify early that long-range queries (30+ day trends) work on the chosen InfluxDB version — InfluxDB 3 Core is tuned for recent data; alternatives: InfluxDB 3 Enterprise at-home licence, InfluxDB 2.x OSS, or Core + downsampling.
- Clock is a parameter: real time (1:1) or accelerated. Real time is fun; default to something calm.
- Fault injection: scheduled + random, **seeded/reproducible**, so the same "year" can be rerun with different agent setups. Ground truth is known (when degradation really started).
- Reliability on the night host: launchd services, restart on crash/reboot, sleep off, log rotation.
- Measure resource use of local models/agents rather than assuming.

## Tempo — keep it fun
- Realistic fault rates (a handful of corrective WOs per week), not a crisis per hour.
- Shift reports ("what happened overnight") rather than live alarm floods.
- Routine runs on its own; decisions above the on-call mandate take a default (status quo) and land in `inbox/` — the owner's answer applies from the next night.
- Occasional deliberate drama for the story.

## Night run — one work week per night
- launchd job on the night host: starts ~22:00, ends ~07:00 with the weekly report in `reports/`.
- ~9 real hours = 168 sim hours (≈19x; 1 sim hour ≈ 3 real minutes). A sim year ≈ 52 real days.
- The night host is free for other work during the day.
- Start month is a config value — choose it so the July peak lands when the owner has time for it.
- Vibration at 19x: store summary features (RMS, envelope, defect-frequency bands) continuously; generate raw waveforms only for selected events.
- The sim never waits for the owner overnight (see on-call below). The owner's decisions from the day apply from the next night.

## On-call maintenance engineer — the sim must not hinge on the owner
- Sara and Jocke rotate on-call, one sim week each.
- Mandate (configurable):
  - **Decide directly:** corrective work, switch to standby pump, call in a tech, spares up to ~20 kSEK.
  - **Decide with the production manager:** planned stops that do not threaten delivery or reservoir levels.
  - **Always act, explain afterwards:** safety and quality (off-spec water, risk to personnel).
  - **Above the mandate:** status quo (or production manager's preference) + an `inbox/` item for the owner.
- Personality from `org/characters.md` shapes choices: Sara bolder, Jocke conservative (calls people in, protects the control system).
- Every on-call decision is logged in the weekly report with reasoning; The owner can review and overrule (an overrule is itself a story event).
- Model: local model first; escalate to Sonnet when escalation criteria are met; Opus only for rare hard nights. Keep cloud cost bounded.
- Realism: small probability the on-call engineer messages the owner "just so you know" even within mandate.

## Inference stack — owned by the IT department
- In the story: Henrik Ståhl, IT Platform Engineer, keeps the local inference stack on top of performance.
- Agents talk to an **OpenAI-compatible endpoint**; engine, URL and model live in config — swapping Ollama / LM Studio / mlx-lm / Rapid-MLX / whatever wins next is a one-line change.
- Benchmark harness in the repo (e.g. `scripts/bench/`): measures throughput and latency with **several concurrent agents** (the plant's real load), tool-calling reliability, and memory use — on the night host and the day host. Results to `reports/bench/`, so engine switches are decisions with numbers.
- Don't assume limits — re-measure when a new engine or model appears.

## Model ladder (local first)
1. Deterministic: rules, thresholds, physics models
2. Local models/agents: operators, first-line triage, rounds, WO drafts
3. Cloud escalation: Haiku (volume) → Sonnet (specialists, most Code work) → Opus (hard cases, architecture, chief-engineer calls). Fable optional as rare external auditor.
Escalation criteria: low local confidence, cross-asset/site context needed, high consequence (expensive stop, safety, peak), unseen fault pattern.
KPI: escalation rate — share solved locally over time.

## Repo conventions
- `main` = how WaterCo runs today.
- Initiatives/pilots = branches (e.g. `pilot/vib-pump2`). Merge = rolled out. Unmerged = pilot purgatory, kept as history.
- Tags = chapters (e.g. `ch1-baseline`).
- Keep pilot branches short; rebase often.
- skylink-station learnings feed the edge layer (booster stations = edge deployments).

## Operating model — how the org works
Chat and Code share no memory, so **the repo is the company's memory**.
- `org/` — roles and `characters.md` (cast with personalities + sim parameters: log_quality, log_delay, ai_trust, change_appetite). Chat uses the sheets in meetings; sim agents read the same sheets so behaviour in data matches behaviour in story.
- `decisions/` — one short file per decision (date, who, why). **If it is not in `decisions/`, it is not decided.**
- `inbox/` — decisions waiting for the owner; the sim runs on a default until the owner answers.
- `reports/` — shift reports and weekly KPIs (MTTR, MTBF, total maintenance cost).

Flow: sim produces events → local agents handle routine (rounds, triage, log entries with Copilot) → escalation ladder → `inbox/` → the owner decides → Code implements on a branch → merge = rolled out.

Rhythms (when the owner feels like it, not scheduled):
- Morning coffee: read the shift report.
- Maintenance meeting in chat: Claude plays management and the rest of the cast (and voices maintenance staff when asked); output goes to `decisions/`.
- Build session in Code: implements decisions, updates the Hub.

Who decides what
- Owner: strategy, priorities, anything that costs money or stops production.
- Consultancy (chat assistant): advises the owner on the company side, and plays what the world outside maintenance does (demand, budget, vendors, incidents).
- Code: how things are built, within the owner's decisions.
- Agents: routine within set limits; escalate when out of depth.

**Code is the execution layer for change, not for operations.** Code builds, implements decisions, runs pilots and does engineering analysis on request. The plant (sim, historian, local agents) runs as services on the night host (and day host, if allowed) and never needs a Code session to be open.

## First build steps (suggestion)
0. Repo skeleton: `org/` (add `characters.md`), `decisions/`, `inbox/`, `reports/`; record today's decisions in `decisions/`.
1. Asset register (site → plant/network → line/station → asset) and dropdown list.
2. Sim core: flows, demand curve (daily + seasonal), pumps with simple physics, degradation + seeded faults.
3. InfluxDB + Grafana on the night host; check long-range query behaviour.
4. Maintenance log generator (Excel/CSV) with realistic messiness, plus simulated Copilot helper.
5. Shift report generator.
6. MTTR / MTBF / total maintenance cost calculation from the log.

## Meeting cadence (see `org/meetings.md`)
- Tier 1 (daily, sim time): operators + techs + duty engineer — agents; minutes to `reports/meetings/`.
- Tier 2 (weekly, sim time): techs + engineers — agents; next week's plan + agenda for tier 3.
- Tier 3 (when the owner calls it): engineering + owner — in chat; agenda kept ready in `inbox/`; outcomes to `decisions/`.
- Tier 4 (about once a sim month): owner + company management — in chat; outcomes to `decisions/`.
- Foundation: TPM pillars for *how*, Smart Maintenance dimensions for *what*.
- Reminders: the morning report shows "Tier 3 due" (item above mandate in `inbox/`, or ~2 sim weeks since last) and "Tier 4 due"
  (~4 sim weeks since last), getting more insistent in character each night it is skipped. Intervals in config.
- Coffee machine: the owner can chat informally with any character in chat. Grounded by a nightly `reports/grapevine/YYYY-WW.md`
  (per character: what they noticed, heard or did not log, drawn from ground truth + character sheet; some ahead of the data, some wrong).
  Nothing is decided there. The grapevine holds ground truth, so studies, agents and detection arms must not read it unless pre-registered.

## Living docs — the docs evolve with the company
- **Docs are part of done.** A change to how WaterCo works is not merged until the docs it affects are updated. Checked like tests.
- **Generated status block in the README**, between markers (e.g. `<!-- status:start -->` / `<!-- status:end -->`), updated by the night
  run: current chapter, sim week, maturity per dimension, latest decisions, open `inbox/` items. Nothing outside the markers is touched.
- **Strategy changes by amendment.** `org/maintenance-strategy.md` (and `org/meetings.md`) get a dated Amendments section linking the
  decision; vision, principles and roadmap are not rewritten in place. Same discipline as the pre-registration.
- **Company chronicle:** `docs/chronicle.md`, one short entry per sim month or chapter: what happened, what broke, what was learned.
- **Nightly doc lint:** dead links, missing files, status that contradicts the sim (e.g. README says chapter 1, sim is in chapter 2).
  Flagged in the morning report, never fixed silently.
- Principle: generated parts are owned by the sim, hand-written parts by people, and nothing in between goes stale unnoticed.

## Suggested CLAUDE.md amendments (dated, with a link to `decisions/2026-12-20-chapter-rules.md`)
- Cloud escalation allowed, local first (replaces "offline, local models only, no cloud" for the smart maintenance chapter).
- Night run allowed; skylink-station is completed, so its night window no longer applies.
- The day host may be used for compute after asking the owner first.
- New rule: **docs live with the company** — docs are part of done; generated blocks only between markers; strategy changes by
  dated amendment; nightly doc lint flags drift in the morning report.

## Decisions on the CLAUDE.md conflicts (owner, 2026-12-20)
1. **Cloud escalation: allowed.** Local first; escalate to cloud models when the escalation criteria are met. CLAUDE.md's "offline, local models only, no cloud" gets amended for this chapter.
2. **Night run: allowed.** skylink-station is completed, so its night window no longer applies. CLAUDE.md's "daytime, outside Skylink's night window" gets amended.
3. **Day host: may be used, but ask the owner first.** Each use of the day host for compute needs the owner's go.

Still open
4. **Pre-registration.** This chapter's criteria, metrics and seeds go into `docs/success-criteria.md` (new section or amendment) before code.
5. **Name.** The story company is now "WaterCo"; repo and docs say Water Plant Co. Rename in docs, or keep both?
