status: ready
kind: sim
needs: inbox/engineering/2026-12-23-failures-reach-the-water-b-chlorine.md

# Failures reach the water, part C: pipes leak

## Want
Part C of `2026-12-23-failures-reach-the-water.md`, which says what to build on and how the parts divide.

**C. Pipes leak.** Pipes age, start to leak, and a leak grows until somebody finds and repairs it. More pressure pushes more water through the same hole.
- *How* pipes leak is the Matrix: the same for every company. Name the published model it follows.
- *Where* they leak is WaterCo: its pipes (length, material, age, zone) are company data in a file, invented. The physics, those pipes and chance give the leak. Nobody writes one into the story.
- That there *is* a leak is hidden truth. WaterCo knows only what a meter, a wet street or a customer tells it.

## Done when
- The checks with their numbers are in `decisions/failures-reach-the-water-c-acceptance.md`, committed before the code. The published leak model is named there.
- The leaked water is a named loss in the balance, per zone. With leaks switched off, results are the same as after part B.
- No pipe, zone or company name in the sim's code. Another pipe file gives other leaks from the same code.
- Old pipes leak more often than new ones, and higher pressure gives a larger flow through the same hole, by the amounts the named model says. Pressure comes from WNTR.
- The balance may be off by floating-point rounding only (relative error at most 1e-9), and a run that breaks it stops with a message. No correction term that makes it fit.
- Live from the next sim week that has not run when it is merged, on the list of dated changes. Digests of finished weeks are unchanged.
- The company sees only what an instrument it has, a lab sample or a customer would tell it. List in the pull request what that is.
- The week runs with every language model switched off.

## Limits
The limits of `2026-12-23-failures-reach-the-water.md` hold here too.
