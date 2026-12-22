status: ready
kind: sim
needs: decisions/2026-12-22-matrix-core-first.md, decisions/matrix-core-step-2-acceptance.md

# Matrix core, step 3: a real person does the work, when they can

## Want
Work moves through the states in design section 2b, and a person does it (section 2c). Today the repair happens first and a technician is drawn at random
afterwards. Turn that round: a job waits until someone with the right skill is on shift and free, has travelled there, and has done it. How long
it takes and how well it is done depend on that person. If this is too much for one pull request, split it and say how.

## Done when
- The checks with their numbers are in `decisions/matrix-core-step-3-acceptance.md`, committed before the code.
- Any fault can be traced from first sign to closed job, with a person, a time and a reason at each step (check 10).
- Nobody is in two places, off shift (unless called in) or on a job they lack the skill for (check 11).
- The same week with a different crew gives a different result, in the direction the cast file says (check 12).
- With a stretched crew the backlog grows; with a full crew it stays level.
- Skill at the work and quality of the log are separate traits. New traits are proposed in the pull request, from each person's background in the cast
  file, for the owner to approve.
- The week runs to the end with every language model switched off (check 15).
- One traced week is attached, in plain words, for the owner to read and mark (check 13).
- Replay digests before the start week are unchanged (check 9).

## Limits
- Traits never follow from age, gender or origin as such.
- The company keeps its Excel log and its fields. The states live in the sim; do not add them to anything the company uses.
- No morale or fatigue yet, and no spares or root causes.
- Priority between jobs follows today's on-call rules and tier 1; do not invent a policy.
- If a check fails, report it. Do not tune until it passes.
