# 2026-12-22 — A solid matrix core comes first

Decided by: the owner. Sim layer only; the company never sees this. Basis: `docs/design/matrix-core-v2.md`.

TLDR: Building the maintenance physics before other new sim capabilities, because today maintenance cannot prevent a failure and
everything built on top would rest on that.

## Decision
1. **Matrix core v2 is approved as the direction.** Steps 1 (virtual age, PM that works) and 2 (inspections, early repair) are in place before chapter 2.
2. **Order:** step 1, step 2, then crew hours and backlog, spares and lead times, and root causes that return. One item at a time.
3. **Other new sim capabilities wait until steps 1 and 2 are in:** WNTR, the sim ontology, the map and 3D views, Miravo, Autopilot and reruns from
   other start states. They stay on the roadmap.
4. **Not affected:** bug fixes, the list of dated changes (the core needs it), and what the company has already decided.
5. **Built switched off.** Each step gets its start week from the owner. No week that has already run changes.

## Open
- The level pilot (`decisions/2026-12-22-tier3-level-pilot.md`) measures wear, and the core changes how wear behaves. The owner decides whether
  the pilot runs on today's core or waits for step 1. Until then the pilot stands as decided.
