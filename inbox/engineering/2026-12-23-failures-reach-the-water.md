status: ready
kind: sim
needs: decisions/2026-12-22-matrix-core-first.md, decisions/matrix-core-step-5-acceptance.md

# Failures reach the water

## Want
A pump that fails must matter to the water, or nothing WaterCo does about it matters. Read in `src/wpc/world.py` on 2026-12-23: delivered water depends only on the raw water
and high-lift pumps. A booster station with every pump stopped changes nothing for its customers, and a stopped or weak dosing pump changes nothing in the water.
Three parts, one pull request each, in this order:

**A. Stations and zones.** Each booster station supplies its share of the demand. When its pumps cannot carry the flow, that zone gets less water. Pressures and flows come from WNTR (below).

**B. Chlorine.** Residual chlorine in the water follows from flow, dose and time: the dosing pumps add it in proportion to what they really deliver, mixing in the tank smooths it, and it decays on the way
out to the zones. A weak or stopped dosing pump lowers the residual after a delay, and it recovers after a repair. Coagulant, pH and turbidity later.

**C. Pipes leak.** Pipes age, start to leak, and a leak grows until somebody finds and repairs it. More pressure pushes more water through the same hole.
- *How* pipes leak is the Matrix: the same for every company. Name the published model it follows.
- *Where* they leak is WaterCo: its pipes (length, material, age, zone) are company data in a file, invented. The physics, those pipes and chance give the leak. Nobody writes one into the story.
- That there *is* a leak is hidden truth. WaterCo knows only what a meter, a wet street or a customer tells it.

## Build on what exists (owner, 2026-12-23: "steal it")
Use [WNTR](https://github.com/USEPA/WNTR) (Revised BSD) for flow, pressure, leaks and chlorine. Do not write our own hydraulics. The consultancy tried version 1.5.0 on a small invented
network on 2026-12-23: a stopped station emptied only its own zone, a leak flowed and was counted, chlorine decayed on the way. What it showed:
- **Read every step.** With results every 15 minutes, water seemed to vanish, because the solver takes shorter steps when a tank fills. With `report_timestep = 'ALL'` the balance closed to rounding.
- **Two solvers.** `WNTRSimulator` has the leaks, `EpanetSimulator` has the water quality. Show that leaks and chlorine work together, and check the chlorine balance, which was not tested.
- **Time.** About 2 s for one week of a ten-node network, against 0.4 s for the whole sim week today. Measure it; keep the network small.
- Not tested: feeding pump wear and running pumps from our core into it, and running it on the night host.

How the parts divide:
- **The law is ours:** a small check in the sim core that anything conserved adds up. It knows no water, and it does not trust the engine.
- **The flow is the engine's:** WNTR sits behind one narrow interface, so another medium can get another engine later. Build only the water one now.
- **The ageing is ours already:** a pipe is an asset, a leak is a failure mode, with the core's Weibull and virtual age. No second ageing model.
- **The network is the package's:** WaterCo's stations, tanks, pipes and zones in a file. Invented, not copied from a published example.

If WNTR turns out not to fit, stop and say why before building anything of our own.

## Done when
- The checks with their numbers are in `decisions/failures-reach-the-water-acceptance.md`, committed before the code. For B, a published model for mixing and decay is named there.
- **A:** all pumps at one station out gives less water in that zone and in no other. A standby that takes over gives no loss. With no failures, the delivered share is the same as today.
- **A:** water adds up in every time step and over the whole run: in = out + change in storage. Every loss has a name and a place it goes.
- **B:** with all pumps healthy the residual stays inside a band set beforehand. One line's hypochlorite pump at half flow lowers it by about the share that is missing, not at once, and it comes back after the repair.
- **B:** chlorine adds up in every time step and over the whole run: added = change in the water + decayed + delivered + lost with named water losses.
- The balance may be off by floating-point rounding only (relative error at most 1e-9), and a run that breaks it stops with a message. No correction term that makes it fit.
- The company sees only what an instrument it has, a lab sample or a customer would tell it. True zone supply and true residual stay in the sim until then. List in the pull request which
  instruments WaterCo has for this, and what it therefore cannot see.
- Live from the next sim week that has not run when it is merged, on the list of dated changes. Digests of finished weeks are unchanged.
- The week runs with every language model switched off.

- **C:** the leaked water is a named loss in the balance, per zone. With leaks switched off, results are the same as after part B.
- **C:** no pipe, zone or company name in the sim's code. Another pipe file gives other leaks from the same code.
- **C:** old pipes leak more often than new ones, and higher pressure gives a larger flow through the same hole, by the amounts the named model says. Pressure comes from WNTR.

## Conservation of mass
Do not cheat it (owner, 2026-12-23). Two places in today's code to look at first:
- `V = min(V, VMAX)` throws water away when the storage is full. A full tank must overflow, as a named loss, or make the pumps stop.
- `raw_total * 0.98` loses 2 % of the raw water without saying where. Give it a name (backwash and process water), or let the backwash pumps use it.
Demand that is not met is not water: it is counted as missing supply, never as a flow.

## Limits
- Limits for water quality are the company's and the authority's, not physics: put none in the sim's code.
- Every parameter is invented and says so. No real network, no published plant data.
- Do not add alarms, samples or reports to the company. What to measure is its decision.
- If a check fails, report it. Do not tune until it passes.
