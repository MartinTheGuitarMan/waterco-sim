# 2026-12-22 — A solid matrix core comes first

Decided by: the owner. Sim layer only; the company never sees this. Basis: `docs/design/matrix-core-v2.md`.

TLDR: Building a solid sim core before other new sim capabilities, because today maintenance cannot prevent a failure, work has no flow, and
people only appear when the log is written.

## Decision
1. **What the core is:** one that enables a proper maintenance flow and system. Physics, flow and people, not physics alone.
2. **Realistic things and people are a main pillar of the Matrix.** A new capability that makes either less believable does not go in.
3. **Matrix core v2 is approved as the direction,** in five steps, one item at a time: ageing and PM that works; noticing, inspections and early repair;
   the work-order flow with people; parts and waiting; root causes that return.
4. **The core comes before chapter 2, and before other new sim capabilities:** WNTR, the map and 3D views, Miravo, Autopilot and reruns
   from other start states. They stay on the roadmap. **The sim ontology is the exception:** it grows with the core, one step at a time.
5. **Not affected:** bug fixes, the list of dated changes (the core needs it), and what the company has already decided.
6. **No waiting for better physics.** A physics step goes live from the next sim week after the owner merges it; the merge is the go. No chapter, story or
   meeting has to come first. Weeks that have already run never change, and the weekly report marks the week the physics changed, because KPIs
   before and after are not comparable.
7. **It is a sim, not a glorified chat.** With every language model switched off, the company still runs. Models may write, speak and
   propose; rules decide what happens.
8. **Colour, never facts.** A character may add tone and opinion. Anything said about a pump, a part, a job or a measurement comes from the sim, seen
   the way that person could see it. If the sim does not know, neither do they.
9. **Physics just is.** It needs no story reason and no company decision, so engineering can always work on it. The queue is kept filled. It still comes as
   one item at a time, with checks before code and the owner's merge.

## Open
- The level pilot (`decisions/2026-12-22-tier3-level-pilot.md`) measures wear, and the core changes how wear behaves. The owner decides whether
  the pilot runs on today's core or waits for step 1. Until then the pilot stands as decided.
