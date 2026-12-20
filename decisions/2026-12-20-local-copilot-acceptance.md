# 2026-12-20: Local-model Copilot, what "done" means (set before the code)

TLDR: Setting the checks for a Copilot backed by a small local model first, because the owner has no cloud model today and said to go with the local option ("Go with suggestions. Things will go coco and then we will adapt."); it is scored against the rules Copilot on the same seeded year.

- **Scope:** `src/wpc/copilot_local.py`: `LocalCopilot` with the same `propose(entry, kind) -> (suggestion, invented)` interface as the rules Copilot in `worklog.py`. It asks a model served by Ollama on the night host (`gemma3:4b`, 127.0.0.1:11434, standard library only, no ai-henchmen) to fill missing or terse fields of a log entry. Nothing else about the sim changes. No cloud call; the model is booked in the spend ledger as `local:gemma3-4b` at 0 USD.
- **What the model may see:** the entry as written (asset, symptom, cause, fix, spares), the asset's type from the register, and whether the job is a PM or corrective work. Never the true fault type, the onset, the truth events or the grapevine. (The rules Copilot is handed the true type as `kind`; the local one must use only "pm or not".)
- **What it may answer:** JSON with only the keys `symptom`, `cause`, `fix`, `spares`, short strings, `spares` from the price list. Anything else is rejected and the rules Copilot answers instead; every rejection and fallback is counted.
- **Whether a proposal is wrong** is decided only on the side (truth) file at write time, by mapping the model's cause text to a fault type by keyword and comparing with the true type; unmappable text counts as wrong. The Copilot itself never knows.
- **Cache:** answers are cached by hash of (model, prompt, seed) in a file beside the ledger, so the nightly re-run of the whole year does not call the model again and earlier weeks stay identical. The cache holds prompts and answers, no ground truth.
- **Acceptance checks (`tests/test_copilot_local.py`, fake transport, no server needed):**
  1. **Interface:** drops into `build_log` in place of the rules Copilot; suggestions only use the four keys.
  2. **No ground truth:** the prompt is identical whatever true type the caller passes as `kind` (only "pm" differs); the true type's words never appear in it.
  3. **Validation:** planted bad answers (not JSON, extra keys, a string over 160 characters, a non-string, an instruction aimed at the reader, an unknown spare) are each rejected, the rules Copilot answers, and the counters say so.
  4. **Mapping:** keyword mapping turns "worn bearing" and "bearings" into the bearing cause, "motor burnt out" into the winding cause, and leaves "gremlins" unmapped; on the side file the unmapped one counts as wrong, a correct one as right.
  5. **Cache:** a second pass over the same entries makes zero model calls and gives an identical log.
  6. **Ledger:** every model call books a `local:` line with its token counts and 0 USD.
  7. **Model down:** a transport that raises or times out gives the rules Copilot's answers, the log still completes, and the fallback count shows it.
- **Real run (a report, not a unit test):** one simulated year, seed 2, on the night host with the real `gemma3:4b`, compared with the log as written, the rules Copilot at creativity 0.0 and 0.3 (`accept_all` so the effect of the proposals shows). Reported: share of calls valid, completeness, share of causes right and wrong, spares cost against the truth, time per call. There is no pass threshold for "good" because it is a comparison; it counts as run if at least 90% of the calls give a valid answer, otherwise the report says the model is unusable at this size. Whatever comes out is reported as is.

## Amendment 1 (2026-12-20, before the code was run)
- **Premise wrong:** check 2 said the true type's words never appear in the prompt. The prompt lists the spare-part vocabulary ("bearing set", "seal kit", "motor") and the entry may hold terse cause words the technician wrote, so the words can appear.
- **Replaced by:** the true type is never an input. The prompt is byte-identical for any `kind` other than "pm", checked with two different true types on the same entry.
- **Also settled:** on a PM the rules Copilot answers without a model call, since there is nothing to infer; and after 3 failed calls in a row the model is treated as down for the rest of the run (counted as `circuit_open`) so a dead server does not cost a timeout per entry.
