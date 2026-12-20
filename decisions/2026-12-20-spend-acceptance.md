# 2026-12-20: Spend counter, what "done" means (set before the code)

TLDR: Setting the checks for the cloud spend counter first, because the owner asked for it and approved a 20 USD monthly cap (`2026-12-20-cost-cap-and-data-licence.md`); no model-backed arm may call the cloud without passing through it.

- **What it is:** `src/wpc/spend.py`, standalone, no network. An append-only ledger (`spend.jsonl`, one JSON line per call: time, month, model, tokens in and out, USD, purpose label) and a gate that says whether a cloud call may be made. It never calls a model itself.
- **Prices:** list prices per million tokens from the Claude docs on 2026-12-20: Haiku 5.5 0.10 in and 0.50 out (prompts up to 100,000 tokens; 0.50 and 2.50 above), Sonnet 5.5 2 and 10, Opus 5.5 4 and 20. Local models are free. A model not in the table is refused, never guessed.
- **Cap:** 20 USD per calendar month, a parameter with that default. A call is allowed only if the month's spend plus the worst case for this call (all input tokens plus the maximum output tokens) stays within the cap. Fail closed: if the ledger cannot be read, no cloud call is allowed.
- **Fallback:** `guarded(...)` runs the cloud function when allowed and the rules stand-in otherwise, and writes a zero-cost "blocked" line so the report can say how often it fell back.
- **Acceptance checks (`tests/test_spend.py`, all must pass):**
  1. **Prices:** cost equals tokens times the listed price for each model, including Haiku's higher price above 100,000 prompt tokens; an unknown model raises.
  2. **Local is free:** a local model costs 0 and is never blocked, even over the cap.
  3. **Cap:** a call that could push the month over the cap is refused, one that fits is allowed, and a new month starts from zero.
  4. **Persistence:** a second ledger instance on the same file sees the same total.
  5. **Fail closed:** a planted corrupt line and a planted negative token count both raise, and the gate then refuses cloud calls.
  6. **Fallback:** over the cap, `guarded` calls the fallback and not the cloud function, and a blocked line is written with 0 USD.
  7. **Actual, not estimated:** the recorded cost uses the tokens the call reports, not the worst case used for the gate.
  8. **No content:** a ledger line holds only the fields above; a prompt or reply text passed in is not stored.
  9. **Visible and wired:** the weekly shift report has a "Cloud spend" section (month to date, cap, blocked calls), the night launcher passes it in from `out/spend.jsonl`, and the launcher's own checks still pass. Money already spent stays in the ledger even if a night fails.
