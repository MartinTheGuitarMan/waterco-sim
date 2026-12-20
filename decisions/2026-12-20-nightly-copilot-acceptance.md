# 2026-12-20: The local-model Copilot in the nightly run, what "done" means (set before the code)

TLDR: Setting the checks for adding the local Copilot to the nightly run as a second log arm, because the owner said yes ("Ok.") to wiring it in from tonight; the nightly outputs must stay unchanged except for a second arm in the KPI file.

- **Scope:** `run_night` gets an optional `copilot_factory`. With it, each night builds the log a second time with the local Copilot (proposals accepted) and the weekly KPI file shows both arms, "as written" and "with the local Copilot", plus one line of Copilot counters (answers valid, rejected, fallbacks, down). The command line enables it by default (`--no-copilot` turns it off); `run_night` called without a factory behaves exactly as before. Ledger and answer cache live in the output folder (`spend.jsonl`, `copilot-cache.jsonl`), outside the night's temp folder, so earlier weeks stay identical and cost no model calls.
- **Acceptance checks (added to `tests/test_nightrun.py`, fake transport):**
  1. **Without it nothing changes:** a night without the factory gives byte-identical outputs to before (the existing continuity test).
  2. **Second arm:** with it, the KPI file holds both arms and the counters line; the first arm's figures equal the figures without the factory.
  3. **Model down:** a transport that fails still gives a complete night, the KPI file says how many answers fell back, and the memory gate and atomic write still apply.
  4. **Cache:** running the same week again, in a fresh output folder with the old cache, makes no model calls.
  5. **Ledger:** model calls are booked as `local:` lines at 0 USD in the same ledger the report reads.
  6. **Ground truth:** the cache file holds prompts and answers only, no fault type or truth words from the sim's truth events.
- **Real check:** week 2 runs on the night host tonight at 22:00 and the first morning read shows the second arm.
