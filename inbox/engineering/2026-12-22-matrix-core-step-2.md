status: ready
kind: sim
needs: decisions/2026-12-22-matrix-core-first.md, decisions/matrix-core-step-1-acceptance.md

# Matrix core, step 2: defects can be noticed, and early repair pays

## Want
A defect shows signs before it fails (design sections 2.3 and 2.4). Someone may notice: an operator on a round, a tech at a job, or an inspection. They may
also miss it, notice and say nothing, or report something that is not there. A defect that is known can be repaired before it fails.
Use the traits already in the cast file (`observation_quality`, `reports_early`). Start week as in step 1.

## Done when
- The checks with their numbers are in `decisions/matrix-core-step-2-acceptance.md`, committed before the code.
- A defect found early costs fewer hours and less downtime than the same defect, same seed, run to failure (check 4).
- With nobody noticing anything, the result is the same as step 1 alone.
- Better observers find more defects and find them earlier; the chance grows as the defect does.
- False alarms and missed defects both happen, at rates set beforehand, and each one can be listed from the truth.
- What each person could notice depends on the failure mode and on being there. Nobody notices anything at a station they did not visit.
- The noticing links (mode, sign, who can sense it) are in `ontology/sim.yaml`, and a test refuses a mode with no sign (check 14).
- Replay digests before the start week are unchanged (check 9), and no company text shows a defect nobody noticed (check 16).

## Limits
- Rules and seeds only. No language model decides who notices what.
- Which inspections WaterCo does, and how often, is a company decision. Keep today's rounds and jobs as they are; do not add an inspection programme.
- No crew limits, spares or root causes yet.
- If a check fails, report it. Do not tune until it passes.
