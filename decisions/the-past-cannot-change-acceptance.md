# 2026-12-28: The past cannot change unnoticed, what "done" means (set before the code)

TLDR: Setting the checks for the night's memory of finished weeks before the code, because a changed number can rewrite them today without a word.

Item: `inbox/engineering/2026-12-26-the-past-cannot-change.md`.

## What two weeks must share to be the same
- **A week** is the sim steps after the last step of the week before, up to its own last step. What happens between the last step and midnight belongs to the next week, as for the log.
- **Events**, one fingerprint per week, each by name and minute: fault began, failed, found, repaired (with who and how well); job states (also of jobs later withdrawn); who saw or missed what; operator rounds; ordered checks done; PM done;
  false reports; approved steps; alarms; parts ordered and delivered; pipe leaks began, called in, mended; causes that came and went; log entries written (author and every field), by the time they were written.
- **Sums**, per week: each measured tag over all pumps (each pump weighted by a fixed number from its name, so two pumps cannot swap unnoticed); demand, delivered, storage, shortfall; in the zones demand, supply, pressure, residual, store chlorine and leaked water.
- **The limit, set before the first run:** two sums are the same when they differ by at most 1e-8 of the larger one, and by at most 1e-8 when both are under 1. Events must be equal.

## Checks (`tests/test_past.py`)
1. **Same history.** Weekly reports and KPI files of all weeks run night by night are byte for byte the same as before the change. No rule, no start week.
2. **The night goes on.** A state without saved weeks is accepted; that night saves every finished week and says so in its result (the night log).
3. **Caught,** in an invented life, one test each: a number in the ontology, a trait in the cast sheet, a class in the criticality table, a rule in the code. Each night is refused, no file is written, the state is byte for byte as it was.
4. **Harmless passes:** another comment in a package file, a new file, a rule with a later start week. A faster way to the same result is check 5.
5. **Rounding passes:** noise of 1e-12 (relative) on what goes into the water engine.
6. **Growing is not changing:** 26 weeks, one at a time, no week refused.
7. **Says enough and no more:** the message is the week number and the names of the ingredients that changed. No asset, person, fault or number from the week.
8. **Stays on the night host:** planted saved entries are not in the published state, the reports branch or any file the night writes besides its state.
9. **Cheap:** at 52 weeks at most 2 seconds more per night; at most 2 kB of state per week (compact JSON).
10. Runs with every language model switched off.

## Known limit
It cannot say whether the finished weeks are what they were before its first night.
