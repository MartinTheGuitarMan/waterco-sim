status: ready
kind: sim
needs: decisions/matrix-core-step-3-acceptance.md, inbox/engineering/2026-12-23-failures-reach-the-water-c-pipes.md

# People: the general in the Matrix, the individual in the package

## Want
The Matrix knows how people work in general. Who they are is WaterCo's, or any other company's we run later (owner, 2026-12-23). Today the true traits of WaterCo's techs are in
`ontology/people.csv`, in the Matrix's own folder. Seen on 2026-12-23: `src/wpc/ontology.py` reads that path, and `src/wpc/assets.py` line 203 has a WaterCo name in the code.

| Where | What |
|---|---|
| **Matrix** (`ontology/sim.yaml`) | which traits exist, their ranges, and what they do: how skill, care and night affect the work |
| **Package, company side** (`org/`) | who works there, role, shift, what the company believes they can do |
| **Package, hidden side** (new folder) | each person's true traits, and why |

## Done when
- The checks are in `decisions/traits-belong-to-the-package-acceptance.md`, committed before the code.
- The true traits are in a folder for the package's hidden side, with a short README that says what belongs there. The path is set in one place.
- A test fails if a name from the package's crew or cast is in `src/wpc/` or `ontology/`.
- A made-up second crew with other names, another size and other traits runs through the core without a change to the code.
- A person without traits, or with a trait the Matrix does not know, is refused with a clear message.
- Pure move: the same seeds give the same result before and after, finished weeks included.

## Limits
- Do not change any trait. The values are still a proposal for the owner.
- The hidden side reaches no report, KPI, dashboard or other company output.
- After the physics in the queue, never before it.
