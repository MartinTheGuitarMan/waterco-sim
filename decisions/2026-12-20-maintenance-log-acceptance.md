# 2026-12-20: Maintenance log and simulated Copilot (step 4), what "done" means (set before the code)

- **Who:** Claude Code; the owner approved the step ("Go with suggestions").
- **Scope:** `src/wpc/worklog.py`. From a sim run (truth events) it writes the chapter 1 maintenance log, the way the people in `org/characters.md` would write it, plus a simulated Copilot that fills and tidies entries. Six content fields as in the handoff: asset id (from the dropdown), symptom, cause, fix, time, spares. A separate truth sidecar (never part of the log) says the true cause, the author, whether Copilot touched the entry and whether it invented the cause.
- **Copilot here is a seeded stand-in, not a language model.** It guesses a cause from the symptom, nudges on spares, and with a configurable creativity rate proposes an invented but plausible cause. A model-backed Copilot is a later step and will be scored against this one.
- **Cast read from the file:** the log quality, log delay and AI trust of each tech come from `org/characters.md` (the `Sim:` lines), not from copies in code.
- **Work orders:** one corrective entry per sim fault, written when the repair happens; one routine entry per calendar PM (every 90 days per rotating asset, first date staggered by asset).
- **Acceptance checks (in `tests/test_worklog.py`, all must pass):**
  1. Every asset id in the log is in `org/asset-dropdown.txt`; every entry has exactly the six fields.
  2. Every corrective entry links to a sim fault of that asset, and its work time is after that fault's onset. Every fault repaired within the run has an entry (completeness of the log is about wording, not missing jobs).
  3. Same seed gives an identical log and sidecar; a different seed gives a different one.
  4. Log quality follows the cast: over at least 100 entries each, Maria's mean share of filled content fields is at least 0.3 above Leif's; Leif's entries are shorter (median characters of symptom plus cause plus fix at most half of Maria's).
  5. Log delay follows the cast: the median hours from repair to logging is at least 24 for Pelle and at most 6 for Sara.
  6. Copilot raises completeness: with Copilot on and everyone accepting, Leif's mean share of filled fields rises by at least 0.3.
  7. Creativity is measurable: among Copilot cause proposals (at least 200), the share marked invented is within 0.1 of the set rate, for rates 0 and 0.3; at rate 0 none is invented.
  8. Trust is respected: the share of Copilot suggestions accepted is at least 0.7 for Viktor and at most 0.2 for Maria.
  9. Changing a value in the cast file changes the behaviour (the cast is read, not copied).
  10. The validator catches a planted bad log: an unknown asset id, an entry with six empty fields, a seventh field, a work time before the fault.
- **Reported, not pass/fail:** the share of filled causes that are true before and after Copilot, to show whether the AI improved the log's truth or only its completeness.
- **Not in scope:** MTTR and MTBF (step 6), shift reports (step 5), a model-backed Copilot, an Excel file with a real dropdown (the CSV carries the same fields).
