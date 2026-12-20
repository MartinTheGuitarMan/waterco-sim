# 2026-12-20: Grapevine generator (the coffee machine), what "done" means (set before the code)

- **Who:** Claude Code; the owner approved building the pipeline ("let's build what we have in the pipeline"). Design: `org/meetings.md`, "The coffee machine".
- **Scope:** `src/wpc/grapevine.py` writes, per sim week, `reports/grapevine/YYYY-WNN.md` (what each character noticed, heard, or did not log, in plain lines) and a truth file `YYYY-WNN.truth.json` that labels every line `true`, `ahead` (a real fault still early, before the data shows it) or `false` (a rumour about nothing). Characters and their numbers are read from `org/characters.md`: attentiveness is `observation_quality` for operators and `log_quality` for engineers and techs.
- **Hard rule:** the files hold ground truth. Nothing in `src` outside this module may refer to them, and reading them through `read_grapevine` fails unless the caller states a pre-registered arm.
- **Acceptance checks (in `tests/test_grapevine.py`, all must pass):**
  1. The same inputs give the same files.
  2. A "noticed" line is about a fault that is active that week (began before the week's end and not repaired before its start), and only in the character's domain: mechanical faults for mechanical techs and Sara, winding faults for electrical techs and Jocke, any for operators.
  3. A "not yet logged" line exists exactly for the jobs that character did that week whose log time falls after the week's end, and for none else. Over many weeks Pelle has more than Maria.
  4. Over at least 200 rumours the share labelled `false` is within 0.1 of the configured rate (default 0.2); a false rumour names an asset that has no active fault that week.
  5. Over a year some noticed lines are `ahead` (severity under 0.3 at the week's end), and a more attentive character notices more real faults than a less attentive one over many weeks.
  6. Every line in the markdown has exactly one label in the truth file, and the counts agree.
  7. `read_grapevine` without a pre-registered arm raises; no other module under `src/wpc` mentions the grapevine.
- **Not in scope:** the chat voice, a nightly scheduler, dialogue.

## Amendment, same day, when the launcher was added
- **What happened:** check 7 said no other module under `src/wpc` may mention the grapevine. The nightly launcher (`nightrun.py`) calls the generator to write the weekly files, so the full suite failed on that check.
- **Change:** the launcher is the one allowed caller, as a writer only. The check now says: no module other than `grapevine.py` and `nightrun.py` mentions it, and `nightrun.py` never calls `read_grapevine` and never reads a grapevine or truth file. The rule it protects is unchanged: detection arms, agents and analyses do not read ground truth.
- **Not changed:** checks 1 to 6.
