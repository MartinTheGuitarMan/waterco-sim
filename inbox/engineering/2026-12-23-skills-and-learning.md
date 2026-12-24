status: ready
kind: sim
needs: inbox/engineering/2026-12-23-traits-belong-to-the-package.md, docs/design/matrix-core-v2.md, inbox/engineering/2026-12-23-failures-reach-the-water-c-pipes.md

# Skills are general, how a person applies them is not, and people learn

## Want
"Pump maintenance is a general skill. How Leif applies it..." (owner, 2026-12-23). Three things to keep apart:

| What | Where | Example |
|---|---|---|
| **The skill** | Matrix, a catalogue in `ontology/sim.yaml` | pump maintenance: which jobs need it, what a good job does for the pump, what goes wrong without it |
| **The person's version of it** | package, hidden side | how far they have come, and their habits: by ear or by checklist, slow and thorough or quick |
| **What happened this time** | the run | this pump, this night, this result |

Today people have two numbers, mechanical and electrical. Pump maintenance is a skill of its own, and so are electrical work, instruments and dosing. Start with the few that today's jobs need.

**Learning.** A skill grows with practice, and faster beside somebody who has it and shares it. It fades slowly without use. That is the same everywhere. How fast somebody learns, and how
willingly somebody else teaches, is individual.

## Done when
- The checks with their numbers are in `decisions/skills-and-learning-acceptance.md`, committed before the code. Name a published learning curve, or say that the shape is invented.
- Each job in the ontology names the skill it needs. A job that needs a skill missing from the catalogue is refused.
- Two people with the same level and different habits do the same job in measurably different ways, over many seeds.
- With learning switched off, results are the same as before.
- Paired with someone skilled who shares, a beginner improves faster than alone, and faster than with someone skilled who does not share. Pairing costs hours: two people on one job.
- Nobody passes the top of the scale, and nobody gets better at what they never do.
- Who works with whom is a company fact with a start week, never a rule in the code.
- Levels are hidden truth. The company sees jobs, times and what people write.
- Live from the next sim week that has not run when it is merged. Finished weeks are unchanged.

## Limits
- A skill is not a method. TPM is a way of working that a company may take up (sim roadmap, "Methods as skills"); pump maintenance is something a person can do.
- Do not give anybody at WaterCo a benefit from a pairing until the company side says when it started.
- No tiredness, morale or trust here; those are separate.
- After the physics in the queue, never before it.
