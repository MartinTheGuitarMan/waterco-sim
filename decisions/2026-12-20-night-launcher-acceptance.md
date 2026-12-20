# 2026-12-20: The nightly launcher, what "done" means (set before the code)

- **Who:** Claude Code; the owner asked me to run the list ("Just run your todo list until you need to stop for my decisions. We have everything lined up").
- **Scope:** `src/wpc/nightrun.py` and `scripts/night_run.sh`. One night is one sim work week. State (week, reminder bookkeeping) lives in a small file outside the repo's tracked files on the night host. Each night it re-runs the seeded year up to the end of the week (about a second per sim week, so history is continuous without saving a half-finished sim), then writes that week's shift report, grapevine, KPI table, a status block copy, and the week's points to the historian. The repo's own README is not touched by the night run; the status block copy goes to `status.md` next to the reports.
- **Rules:** a night is skipped, not failed, when free memory is under 40 %; one run at a time (lock file, stale locks cleared); the week only advances after every output is written; the same night id never runs twice.
- **Acceptance checks (in `tests/test_nightrun.py`, all must pass):**
  1. **Continuity.** Three nights in a row give a week 3 report, grapevine and KPI table byte for byte equal to those of a direct run of week 3 in one go.
  2. **Idempotent.** The same night id twice: the second is skipped, the state and every file are unchanged.
  3. **Atomic.** If a step fails (planted in the grapevine step), the week does not advance and no partial files for that week remain; the next night retries the same week.
  4. **Memory gate.** Below the threshold the night is skipped with a reason and the week does not advance.
  5. **Lock.** A second run while the first holds the lock refuses; a lock left by a dead process is cleared.
  6. **Historian.** With a stand-in writer, the points written for a night are exactly the values of that week's series, once each, and none from other weeks.
  7. **Reminders.** A tier 3 line that is due and not acknowledged gets stronger on each later night; acknowledging it (`ack tier3`) resets it.
  8. **Speed.** Ten nights run in under 60 seconds.
  9. **Standalone.** The module's source has no import of ai-henchmen, minions, MCP or a model client.
- **Not in scope:** the on-call engineer, a model-backed Copilot, pushing anything from the night host, editing the repo's README from the night run.
