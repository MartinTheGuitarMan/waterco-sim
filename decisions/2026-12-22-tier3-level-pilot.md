# 2026-12-22 — Tier 3: pilot "Can the tanks tell us how the pumps are doing?", and Viktor's sandbox

Decided by: Maintenance Manager (owner). Proposal: Sara Lindqvist (`inbox/2026-12-21-tier3-level-virtual-sensors.md`).

## Decision
**Approved as a pilot.** Run as described in the proposal: a new pre-registered study inside WaterCo, criteria, arms, metrics and
seeds committed before any code, new locked seeds, a healthy twin for every degraded run and a twin without the method, on its own
branch (`pilot/level-virtual-sensors`). Merged into how WaterCo works only if it earns it.

Pilot lead: Sara. Plausibility arithmetic and review: Maria. Reality check from the floor: Leif and Jocke ("can you hear it?",
"what happens when the link drops?") are questions the pilot must answer, not objections to wave away.

## Viktor's sandbox (owner's add-on)
Viktor wants to build; the company wants what he builds to be trustworthy. He gets a safe, official place to do it:

1. **Read-only.** A copy of the historian (levels, alarms) and the work-order log, exported to the sandbox. Nothing he runs can write to
   the historian, the register, the alarm system or the on-call sheet.
2. **His own space, in the open.** A sandbox folder on the pilot branch. Scripts and notebooks are committed, so anyone can rerun them.
3. **Build data and held-back data.** He builds on the older weeks. The newest weeks are held back and only opened for the pilot's
   verdict, by Sara, once the criteria are frozen. He never tunes on them.
4. **AI helpers allowed, and labelled.** Copilot and local models may write code and text; anything they wrote says so. A number
   counts only if a script computes it from the data. Models propose, rules decide.
5. **Review before use.** Nothing from the sandbox reaches a work order, an alarm or a decision without Maria or Sara reviewing it.
6. **Show, don't tell.** Viktor presents what he found at tier 2, including what didn't work.

## Notes
- The sandbox comes the day after the "…Mostly" in the chlorine debrief. That is the point: give the most AI-keen person on the team a
  place where being fast is safe, and where checking is the habit.
- Engineering: the pre-registration and the sandbox setup come first, each in its own commit.
