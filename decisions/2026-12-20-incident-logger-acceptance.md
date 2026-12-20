# 2026-12-20: Sim incident logger, what "done" means (set before the code)

TLDR: Building a small logger that writes every sim failure twice, as a technical entry in `JOURNAL.md` and as an in-world entry in `docs/chronicle.md`, because Chat's roadmap rule says sim incidents become company events and must be logged both ways; it never counts as a study result.

- **Scope:** `src/wpc/incidents.py`. The night run (on the night host, where the repo checkout must stay clean) appends incidents to `out/incidents.jsonl`; `scripts/morning.sh` pulls the file and `python -m wpc.incidents apply` writes the two entries into the repo's `JOURNAL.md` and `docs/chronicle.md`, newest first in the chronicle. Kinds: `memory_skip` (the night did not start), `copilot_down` (the model server failed, rules answered), `copilot_rejected` (the model gave answers that failed validation), `night_error` (the night crashed). Each kind has a fixed technical wording and a fixed in-world wording, no free text from the sim.
- **Acceptance checks (`tests/test_incidents.py`, plus two in `tests/test_nightrun.py`):**
  1. **One per kind and night:** recording the same kind twice for the same night gives one line (the hourly memory retry must not spam).
  2. **Both logs:** `apply` adds a technical entry marked "sim incident" to `JOURNAL.md` and an in-world entry marked *(sim incident)* to the chronicle, under its header and above older entries, and says in the technical entry that it is not a study result.
  3. **Idempotent:** applying the same file twice adds nothing the second time.
  4. **Unknown kind** raises; **no personal paths:** nothing written contains `/Users/`.
  5. **Wired:** a night skipped by the memory gate, a night with the Copilot server down and a night where the Copilot's answers were rejected each leave the matching line; a normal night leaves none and its other outputs are unchanged.
  6. **Morning script** runs `apply` after pulling, and the repo files stay unchanged when there are no incidents.
