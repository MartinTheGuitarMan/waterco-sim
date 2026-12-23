# 2026-12-22: Company facts out of the code, what "done" means (set before the code)

TLDR: Setting the checks for moving WaterCo's own facts out of the code, because the maintenance manager must be able to change how the company works without touching the sim.

Item: `inbox/engineering/2026-12-22-company-facts-out-of-code.md`. Rule: `decisions/2026-12-22-matrix-core-first.md`.

- **The files:** `org/how-we-work.csv` (one fact per line: `fact,value,from_week,note`) and `org/crew.csv` (one person per line, with role, trades and on-call habit).
  A change is a new line with a later `from_week`; the old line stays. The code knows which facts it needs and what kind of value each is, never the value.
- **Checks (`tests/test_company.py`):**
  1. Every fact in the item's table is read from one of the two files, and is no longer a constant in `src/wpc/`.
  2. Changing a file changes what happens: PM interval (other jobs), rota (another engineer decides), mandate (escalated or not).
  3. A value with a later `from_week` applies from that week and not before.
  4. The night run remembers the values its finished weeks ran with, and refuses a file that would give a finished week another value. The message names the fact and the week. Nothing is written.
  5. Refused with a message that names the line or the fact: a missing file, a missing fact, a value of the wrong kind, a fact with no value for week 1, the same fact twice for one week, an unknown fact.
  6. Same history: replay digests of sim weeks 1 to 3 as in `decisions/2026-12-22-dated-changes-acceptance.md`, and every report file of those weeks byte for byte the same (compared by hand, noted in the journal).
  7. No cast member's name stands in a string in `src/wpc/`. One exception, named in the test: the true plant's note on who installed the unapproved gateway, which is the sim's truth.
- **Left where it is, for the owner to place:** how long on-call jobs take to start (seeded), hours a job really takes (truth), spare part prices (the sim's, by the decision), the text styles in the log.
