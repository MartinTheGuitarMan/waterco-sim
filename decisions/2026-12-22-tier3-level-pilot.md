# 2026-12-22 — Tier 3: pilot "Can the tanks tell us how the pumps are doing?", Viktor's sandbox, Leif and Viktor, IT/OT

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

## Leif and Viktor team up (owner's add-on)
Leif retires; what he knows is mostly in his ears and hands, not in the log. Viktor is fast with data and AI, and short on years.
They pair up for knowledge transfer, both ways:

1. **Rounds together.** Viktor joins Leif on his station rounds. What Leif hears, smells and feels goes into a short note, in Leif's
   words, written by Viktor (no Copilot).
2. **Leif checks the data.** When the sandbox says a pump looks worn, Leif goes and listens before anyone believes it. When Leif says a
   pump sounds wrong, Viktor looks for it in the levels. Both are logged, hits and misses.
3. **Viktor shows Leif the data.** Leif sees what the tanks say about the pumps he knows. He may well spot what the numbers mean before
   the numbers do.
4. **The notes stay.** They go into the company's knowledge, by asset ID, so they are still there after Leif's last day.

## IT/OT in the loop (owner's add-on)
Ola Fransson (IT/OT) and Henrik Ståhl (IT platform) are in from the start, not told afterwards. To make it safe for them:

1. **They own the boundary.** Ola designs and runs the export: one way, from the plant side to the sandbox, never back. The sandbox has
   no network path to the control system and no credentials to it.
2. **They own the list.** Which tools and models may run in the sandbox, and whether plant data may ever leave the site (cloud
   models), is Ola's and Henrik's call. Default: local only.
3. **They hold the off switch.** Either of them can stop the export or close the sandbox at any time, without asking first.
4. **They write the rules with us.** Ola is asked first: "What would worry you?" His answers become sandbox rules before Viktor starts.
5. **Nothing reaches production around them.** Anything from the sandbox that would change an alarm, a setpoint or a system goes
   through IT/OT's normal change process.
6. **They see the show-and-tell.** Ola is invited to Viktor's tier 2 presentations.

## Notes
- The sandbox comes the day after the "…Mostly" in the chlorine debrief. That is the point: give the most AI-keen person on the team a
  place where being fast is safe, and where checking is the habit.
- Engineering: the pre-registration and the sandbox setup come first, each in its own commit.
