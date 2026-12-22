# Tier 3 agenda item: "Can the tanks tell us how the pumps are doing?" (proposed by Sara)

**Decided 2026-12-22: approved as a pilot, with a sandbox for Viktor** (`decisions/2026-12-22-tier3-level-pilot.md`). Engineering: close this item once the pre-registration is committed.

**Engineering, 2026-12-22:** the pre-registration is proposed in `docs/success-criteria-pilot-levels.md` and waits for the owner's approval. This item closes when it is approved. Open for Chat: which station plays the pilot station (section 9), and Ola's answers, which the sandbox rules start from.

## The proposal (Sara Lindqvist, reliability engineer)
"We already log the level in every reservoir and the water tower. A tank keeps its own books: level change × area = inflow − outflow.
Every pump start leaves a mark in the slope, and the size of the mark is the pump's flow. A worn pump moves less water against the same
lift. So: can we see pump wear from the levels we already have — without buying a single sensor?"

Around the table:
- **Maria:** "That's the plausibility check the criticality workshop already decided on for the level transmitters. Same arithmetic."
- **Viktor:** "I could script that in an afternoon."
- **Jocke:** "And what happens when the station link goes down?"
- **Leif:** "I can hear a worn pump. Your tank can't."

## What a yes means
- A pilot, run as a **new pre-registered study** inside WaterCo: does the result of study 1b (level-only detection works with a light
  reference check) hold up in a living organisation? Studies 1 and 1b keep their verdicts as run.
- What the company adds that the lab lacked: maintenance that resets wear mid-run, level transmitters that drift or freeze, telemetry
  drop-outs at the stations, weather- and event-driven demand, and a maintenance log written by people (and Copilot).
- **New locked seeds** (the old ones have been read), a healthy twin for every degraded run, and a twin without the method.
- Criteria, arms, metrics and seeds pre-registered before any code, in their own commit.
- Runs on its own branch (e.g. `pilot/level-virtual-sensors`); merged into how WaterCo works only if it earns it.
- Story placement: chapter 2–3, zero-hardware condition monitoring, before the criticality-driven choice of techniques.

## Decision needed
Approve, reject, or send back with questions. If approved: engineering writes the pre-registration first.
