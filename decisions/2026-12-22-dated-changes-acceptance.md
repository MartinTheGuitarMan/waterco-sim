# 2026-12-22: Dated changes, what "done" means (set before the code)

TLDR: Setting the checks for the list of dated changes before the code, because every step of the matrix core needs a start week and today the only one is written into the on-call rule.

Item: `inbox/engineering/2026-12-22-dated-changes.md`. Context: `decisions/2026-12-22-matrix-core-first.md`.

- **The list:** `decisions/dated-changes.csv`, one line per change: `name,week,decision`. It sits with the decisions because every line rests on one. An engineering branch
  can add a line at the end; moving or removing one is refused by `wpc.pickup guard`, so that stays with the owner.
- **The code:** `src/wpc/changes.py`. `applies(name, hour)` is the one question; there are no start weeks anywhere else.
- **Checks (`tests/test_changes.py`):**
  1. Replay digests, seed 11, before the work: week 1 `bf289d75ee044fb7`, week 2 `b085ddbde38ec1f0`, week 3 `cefbe6fc2d06478e` (first 16 characters). The same after.
     They are compared by hand and noted in the journal, not stored in a test: other approved work may change a week that has not run.
  2. The on-call rule starts where the list says: with the entry at another week, the rule starts that week. No start week is left in `oncall.py`.
  3. Refused with a message that names the line: a missing field, a week that is not a whole number from 1 up, the same name twice, a decision file that does not exist, a wrong header, no list at all.
  4. A name that is not on the list raises an error.
  5. The night run remembers which entries the finished weeks ran with. It refuses, with exit code 1 and before any file is written, when an entry was added, moved or removed so that a finished
     week is affected; the message names the change and the week. A change that only touches later weeks passes. A state from before this work has no memory, and is accepted as it is.
  6. A week run night by night across a start week equals the same week run directly.
  7. An invented second change works with one line in a list and one `applies` call.
  8. Reports, KPIs, the dashboard and the public state file do not show the list.
- **Not in this step:** the plant switch, any new entry, and the company's own dated facts (`2026-12-22-company-facts-out-of-code`), which can use the same guard.
