status: ready
kind: sim
needs: decisions/2026-12-21-walkdown.md, decisions/2026-12-21-plant-switches.md, decisions/company-facts-acceptance.md, decisions/2026-12-22-dated-changes-acceptance.md, docs/architecture.md, inbox/engineering/2026-12-23-failures-reach-the-water-c-pipes.md

# The company's own asset register, apart from the real plant

TLDR: The sim gets a company register that can differ from the real plant and change over time, because today one function is both, so the company cannot decide how to take in what the walkdown finds.

Checked against `main` on 2026-12-25: dated changes and company facts are built and merged. `decisions/2026-12-21-plant-switches.md` said the whole register becomes
correct in one night; its amendment of 2026-12-25 replaces that with this item.

## Want
Today `assets.build()` answers two questions: what exists in the plant, and what the company has on its list. Split them.
- **The plant** is what exists. The simulated machines, wear and faults read this.
- **The company register** is what WaterCo believes, week by week. The work log, the on-call rules, the KPIs, the Copilot helper and the dashboard's asset list read this.
- The register changes only through entries the company decides: add an asset, remove one, set or change its class, correct a detail. Each has a start week and a decision file.
- The entries are company facts, so they go in a file of their own in `org/`, with `from_week` and the decision on each line, like the other company files. `decisions/dated-changes.csv` stays
  for rules of the sim. Without the file the register is the starting list, as `org/pairs.csv` works today, so this item adds nothing to `org/`.
- The register may be incomplete or wrong. The sim carries that out as decided and does not correct it.

## Done when
- With no entries, everything is as today: the replay digests of the weeks already run, the reports and the work log list are the same.
- Tests with invented entries show each of these: assets added in two steps in different weeks; an asset never added; a wrong class; an asset that does not exist; one removed while it still stands in the plant.
- A fault on an asset missing from the register still happens. The work log can only name what is on the register, so the entry is vague or wrong, and scoring still knows the truth.
- On-call uses the class the company has given, also when it is wrong or missing.
- KPIs that count assets count the register of that week.
- An old log entry stays readable after its asset leaves the register.
- An entry that is added, changed or removed so that it reaches into a week already run is refused before anything is written, and a resume across a start week works.
- New assets have no wear or faults of their own until a later step gives them some, and a check names them.
- Company reports and pages never show the difference between the register and the plant, except through a walkdown report.

## Limits
- The simulated machines stay as they are today. This item adds none and removes none.
- The true plant stays where it is in the code. Moving it to the package is its own step (`docs/architecture.md`, "The way there").
- Planned PM follows the machines today, not the register. Leave it so, and say it in the pull request; whether PM should follow the register is the owner's to answer.
- Do not add any entry. When, in what order and how correctly the finds go in is for the owner and Chat.
- The walkdown report never updates the register by itself.
- No warnings, hints or corrections to the company about a wrong register.
- Studies 1 and 1b, the pilot and their seeds stay on the starting list.
