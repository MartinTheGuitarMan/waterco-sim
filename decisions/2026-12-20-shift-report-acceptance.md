# 2026-12-20: Weekly shift report (step 5), what "done" means (set before the code)

- **Who:** Claude Code; the owner approved the step ("Go with suggestions").
- **Scope:** `src/wpc/report.py` writes `reports/weekly/YYYY-WNN.md`, one per sim week (one per night run): what the plant did, what the people logged, the tier 3 and tier 4 reminders, and a doc lint. It reads the sim run, the maintenance log and the inbox. It does **not** read the grapevine or any ground truth that the plant staff could not see.
- **What the report may show:** supply (delivered share, lowest storage level, shortfall steps), pump trips (a pump out of service is visible to everyone), the log entries written that week, reminders, doc lint. **Never:** when a fault began, its severity, or any fault that has not tripped and has not been logged.
- **Reminders (config, defaults):** tier 3 is due when an inbox item carries the line `Above mandate: yes`, or 2 sim weeks have passed since the last tier 3; tier 4 is due after 4 sim weeks. A skipped reminder gets a stronger line each night (four steps, then it stays at the last).
- **Doc lint:** dead relative links in `README.md`, `docs/` and `org/`, and a README status block that names a different chapter than the sim. It only reports; it never edits a file.
- **Acceptance checks (in `tests/test_report.py`, all must pass):**
  1. The same inputs give the same report text.
  2. Only the requested week appears; the number of log entries listed equals the log rows whose logged time falls in that week.
  3. Delivered share and lowest storage level in the text equal the values computed from the run, and a tampered number in the text is rejected by the parser.
  4. Every pump trip that began in the week is listed with asset and time, none is missing; for a run where the only fault is a non-tripping one, the faulty asset and the fault type are not mentioned before it is logged; no onset hour appears anywhere.
  5. Tier 3 and tier 4 appear exactly when their rules say, the four skip steps are all different, and the intervals come from the config.
  6. The doc lint flags a planted dead link and a planted wrong chapter, and leaves every file byte for byte unchanged.
  7. The module's source never mentions the grapevine.
- **Not in scope:** MTTR and MTBF (step 6), the on-call decisions, the README status block generator, the grapevine, a chat voice for the report.

## Amendment, 2026-12-22 (set before the code)
TLDR: The shift report carries one line while the asset walkdown runs, because the owner confirmed it is under way (`inbox/2026-12-22-matrix-findings-week-2.md`, item 5). Check 8: from sim week 2 until a walkdown report (`reports/walkdown-*.md`) exists the report says "Asset walkdown under way, report in week 3." ("report outstanding" after week 3); before week 2 and once the report exists it says nothing; no number from the true plant appears.
