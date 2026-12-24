status: ready
kind: sim
needs: inbox/engineering/2026-12-23-failures-reach-the-water.md

# Failures reach the water, part B: chlorine

## Want
Part B of `2026-12-23-failures-reach-the-water.md`, which says what to build on and how the parts divide.

**B. Chlorine.** Residual chlorine in the water follows from flow, dose and time: the dosing pumps add it in proportion to what they really deliver, mixing in the tank smooths it, and it decays on the way
out to the zones. A weak or stopped dosing pump lowers the residual after a delay, and it recovers after a repair. Coagulant, pH and turbidity later.

## Done when
- The checks with their numbers are in `decisions/failures-reach-the-water-b-acceptance.md`, committed before the code. A published model for mixing and decay is named there.
- With all pumps healthy the residual stays inside a band set beforehand. One line's hypochlorite pump at half flow lowers it by about the share that is missing, not at once, and it comes back after the repair.
- Chlorine adds up in every time step and over the whole run: added = change in the water + decayed + delivered + lost with named water losses.
- The balance may be off by floating-point rounding only (relative error at most 1e-9), and a run that breaks it stops with a message. No correction term that makes it fit.
- Live from the next sim week that has not run when it is merged, on the list of dated changes. Digests of finished weeks are unchanged.
- The company sees only what an instrument it has, a lab sample or a customer would tell it. List in the pull request what that is.
- The week runs with every language model switched off.

## Limits
The limits of `2026-12-23-failures-reach-the-water.md` hold here too.
