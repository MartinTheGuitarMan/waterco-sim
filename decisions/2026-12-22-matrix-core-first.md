# 2026-12-22 — A solid matrix core comes first

Decided by: the owner. Sim layer only; the company never sees this. Basis: `docs/design/matrix-core-v2.md`.

TLDR: Building a solid sim core before other new sim capabilities, because today maintenance cannot prevent a failure, work has no flow, and
people only appear when the log is written.

## What the Matrix is
**A platform of enablement and physical limitations** (owner, 2026-12-22). It makes things possible, and it sets what they cost in time, people, parts and
physics. It never says what WaterCo should do, never rewards a good strategy and never rescues a bad one. Results come from what the company does within
the limits.

**Model and enable. Never interfere** (owner, 2026-12-22). The Matrix models the world and makes things possible in it. It does not steer, help, punish or
smooth over. People may follow a policy badly; the sim may not improve it for them.

**No company facts in the Matrix's code** (owner, 2026-12-22). How WaterCo works is written in WaterCo's own files, and the sim reads them. The test: *could the
maintenance manager change this with a decision?* Then it is a company fact.
- **Company facts, in company files:** who works there and with what, shifts, on-call rota, mandates, PM intervals, priorities, stock levels, setpoints,
  meeting rhythm, how KPIs are counted, what the log looks like.
- **Matrix facts, in the sim:** how things wear, what a pump can deliver, how much water people use, what a part costs and how long it takes to arrive, how
  well a person really does the job, how the plant really looks when the register is wrong.
- **A company file may be wrong.** The sim reads what the company believes and compares it with nothing. The gap shows in what happens.

**The loop.** Something happens in WaterCo that would not happen in a real plant → the Matrix is corrected → WaterCo gets more realistic → the next
unrealistic thing shows. The question is always "would this happen in a real plant?" If no, it is the Matrix's to fix. If yes, it stays, however
annoying, and it is the company's problem.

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

## The level pilot is not affected
It has already run, on its own station simulator, not on the core that changes here: locked run and verdict 2026-12-22, on branch
`pilot/level-virtual-sensors`. The verdict stands as run. Merging that branch, and what the company takes from it, are the owner's to decide.

## Amendment, 2026-12-23: three places for a fact
Proposed by the consultancy when packages came up; the owner accepts it by merging. The rule "no company facts in the Matrix's code" stands, but two places are not enough. Ask:
1. **Is it the same in every plant?** Then it is the **Matrix**: a start wears a seal.
2. **If not, does the company know or decide it?** Yes: the **package, company side**: the register, the PM interval, the setpoint, which pump runs. No: the **package, hidden
   side**: the true plant, true skills, demand, part prices and delivery times.
The list above puts the hidden side in the sim. It stays there for now and stays hidden, but it is not physics and moves to the package when packages are built.

## Amendment, 2026-12-23: physics always has priority
Decided by the owner. When physics and anything else wait in the engineering queue, physics goes first. A gap in the physics is fixed before new features are built on it.
Next in line: failures reach the water (`inbox/engineering/2026-12-23-failures-reach-the-water.md`).
