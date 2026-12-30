# WaterCo Maintenance — Meeting cadence

A tiered meeting structure, as in Lean and TPM plants: each tier escalates what it cannot solve upwards and feeds decisions back down.
The sim runs one work week per night, so tiers 1–2 follow the sim clock and run themselves; tiers 3–4 involve the maintenance manager and
are asynchronous — the agenda is prepared, the meeting happens when the manager shows up.

## Foundation: TPM
Smart Maintenance says *what* the organisation needs to become (`org/maintenance-strategy.md`). TPM says *how* the work is done on the floor.
The pillars show up in the roles and chapters:

| TPM pillar | At WaterCo |
|---|---|
| Autonomous maintenance | Operators: cleaning, inspection, lubrication, first observations, tier 1 |
| Planned maintenance | Techs and engineers: PM programme, backlog, tier 2 |
| Focused improvement | Engineers: losses per asset, root cause, improvement proposals to tier 3 |
| Education and training | Know-how capture (before retirements), skills that grow with the tools |
| Quality maintenance | Water quality: conditions that keep the process in spec |
| Early equipment management | New stations and equipment designed for maintainability (later chapters) |
| Safety, health, environment | Above everything; acted on first, explained afterwards |
| Office TPM | Procurement, admin, data flows (later chapters) |

## Tier 1 — Operators, techs and the duty engineer
- **When:** daily, sim time. 15 minutes at the board.
- **Who:** shift operators, techs on shift, the engineer on duty.
- **Agenda:** safety first; yesterday's events and deviations; today's priorities; observations from rounds; anything blocking.
- **Output:** short minutes; open items that tier 1 cannot solve go to tier 2.
- **Runs:** by agents in the sim.

## Tier 2 — Techs and engineers
- **When:** weekly, sim time.
- **Who:** maintenance techs and both engineers.
- **Agenda:** work-order backlog; corrective vs preventive balance; spares; next week's schedule and who does what; on-call decisions from
  the week; escalations from tier 1.
- **Output:** next week's plan; the agenda for tier 3.
- **Runs:** by agents in the sim.

## Tier 3 — Engineering and the maintenance manager
- **When:** when the manager calls it (real time). The engineers keep an agenda ready in `inbox/`.
- **Who:** both engineers and the maintenance manager.
- **Agenda:** KPIs and trends; improvement proposals (focused improvement); escalations; anything above the on-call mandate; decisions needed.
- **Output:** decisions in `decisions/`; changes for engineering to build.
- **Runs:** in chat, with the engineers voiced by the consultancy (chat assistant). If no meeting is called, the engineers carry on within their mandate.

## Tier 4 — Maintenance manager and company management
- **When:** about once a sim month (every 4–5 nights), when the manager calls it.
- **Who:** maintenance manager; CEO, CFO, production manager, head of quality as needed.
- **Agenda:** KPIs against the company frame (delivery, quality, energy, cost); Smart Maintenance maturity per dimension; budget and
  investment requests; cross-functional issues (planned stops vs production peaks).
- **Output:** decisions in `decisions/`; changes to goals or budget.
- **Runs:** in chat, with management played by the consultancy (chat assistant).

## Reminders — the manager is not expected to remember
The morning (weekly) report carries a header line when a meeting with the manager is due:
- **Tier 3 due** when the engineers' agenda in `inbox/` has an item above the on-call mandate, or about two sim weeks have passed
  since the last tier 3. Line: "Tier 3 due. Agenda in `inbox/`."
- **Tier 4 due** when about four sim weeks have passed since the last tier 4. Line: "Tier 4 due. Agenda in `inbox/`."
- If the meeting is skipped, the line gets a little more insistent each night, in character ("Sara has added two items",
  "Annika is asking again"). The plant keeps running on defaults meanwhile; nothing waits for the manager.
- Intervals are config values. A phone push can be added later if the report is not enough.

## The coffee machine — informal channel
The manager can call any character for an informal chat ("coffee with Leif"), played in chat. Characters say what never reaches a report:
a pump that sounds off, a repair not yet logged, a rumour from the night shift.
- **Grounded, not improvised.** Each night the sim writes `reports/grapevine/YYYY-WW.md`: per character, what they noticed, heard or did
  not log that week, drawn from the simulator's ground truth and the character's sheet. Some of it is ahead of the data; some is wrong,
  as rumours are. A character only knows what their grapevine entry says.
- **Nothing is decided at the coffee machine.** Anything that matters goes to tier 1, tier 3 or `decisions/`.
- **Kept out of the studies.** The grapevine contains ground truth. Detection arms, agents and analyses must not read it unless a
  pre-registered arm says so (e.g. a study on the value of informal knowledge).

## Records
- Tier 1 and 2 minutes: `reports/meetings/YYYY-WW-tier1.md`, `reports/meetings/YYYY-WW-tier2.md` (sim week).
- Tier 3 and 4 agendas: `inbox/`; outcomes: `decisions/`.
- The weekly report links the week's minutes.

## Amendments
Format: `YYYY-MM-DD — what changed — why — link to decision`.
- 2026-12-30 — A Smart Maintenance assessment every quarter (sim time), just before a tier 4, first in sim week 13 — the scores were only set at the end of a chapter —
  [decision](../decisions/2026-12-30-maturity-assessments.md)
