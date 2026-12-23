status: hold
kind: sim
needs: decisions/2026-12-21-walkdown.md

# The company's own asset register, apart from the real plant

TLDR: The sim gets a company register that can differ from the real plant and change over time, because today one function is both, so the company cannot decide how to take in what the walkdown finds.

On hold until dated changes (`2026-12-22-dated-changes`) is built and merged. Then set `status: ready`.

## Want
Today `assets.build()` answers two questions: what exists in the plant, and what the company has on its list. Split them.
- **The plant** is what exists. The simulated machines, wear and faults read this.
- **The company register** is what WaterCo believes, week by week. The work log, the on-call rules, the KPIs and the Copilot helper read this.
- The register changes only through entries the company decides: add an asset, remove one, set or change its class, correct a detail. Each has a start week and a decision file, using the dated changes list.
- The register may be incomplete or wrong. The sim carries that out as decided and does not correct it.

## Done when
- With no entries, everything is as today: the replay digests of the weeks already run, the reports and the work log list are the same.
- Tests with invented entries show each of these: assets added in two steps in different weeks; an asset never added; a wrong class; an asset that does not exist; one removed while it still stands in the plant.
- A fault on an asset missing from the register still happens. The work log can only name what is on the register, so the entry is vague or wrong, and scoring still knows the truth.
- On-call uses the class the company has given, also when it is wrong or missing.
- KPIs that count assets count the register of that week.
- An old log entry stays readable after its asset leaves the register.
- An entry that starts in a week already run is refused, and a resume across a start week works.
- New assets have no wear or faults of their own until a later step gives them some, and a check names them.
- Company reports and pages never show the difference between the register and the plant, except through a walkdown report.

## Limits
- Do not add any entry. When, in what order and how correctly the finds go in is for the owner and Chat.
- The walkdown report never updates the register by itself.
- No warnings, hints or corrections to the company about a wrong register.
- Studies 1 and 1b, the pilot and their seeds stay on the starting list.
