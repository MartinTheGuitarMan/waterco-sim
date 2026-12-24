status: ready
kind: sim
needs: docs/architecture.md, decisions/matrix-core-step-5-acceptance.md, inbox/engineering/2026-12-23-failures-reach-the-water-c-pipes.md

# A graph viewer

## Want
See the graphs, not only read about them (owner, 2026-12-23). `src/wpc/graph.py` already links cause, defect, who noticed, job, part and next defect, but nobody can look at it.
One page, first version with two views:
1. **What can be:** `ontology/sim.yaml` as a graph: pump types, failure modes, jobs, parts, causes.
2. **What happened to one pump,** in time order, with a switch between *what the company sees* (the jobs) and *the truth* (causes, defects, seen but not told, came back as).

The first sketch, from a demo life (seed 101, one year, the full core from week 1, high-lift pump 4): five jobs that all look fixed. Behind three of them is one misalignment, put right in the fourth.

## The spoiler rule
- **Never the live run.** Its truth is for nobody to see, the owner included. The viewer shows demo lives: other seeds than the live one, and the page says so.
- The build refuses the live seed, with a test. The data in the page is checked for it too.
- People are shown by role, not by name: true habits belong to the hidden side.
- Do not pick a demo story about an asset the company is investigating.

## Done when
- The checks are in `decisions/graph-viewer-acceptance.md`, committed before the code.
- Every node and link in the page exists in the graph it was built from, and the number of them is the same.
- It works on a phone: readable without zooming sideways, tap a node to see its six questions (what, where, when, who, how, why), and "not known" where the graph has no answer.
- It is a static page without a server, linked from the dashboard under "Behind the matrix", never among the company's news.
- A still picture of the pump view is written for the README.

## Limits
- A viewer only: it reads what a run wrote, and nothing in the core reads it.
- No graph database. A small library is fine if its licence allows it and it is kept in the repository.
- After the physics in the queue, never before it.
