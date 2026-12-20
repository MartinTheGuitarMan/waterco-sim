# Spend counter check (2026-12-20)

Criteria set first: `decisions/2026-12-20-spend-acceptance.md`. All nine checks pass (`tests/test_spend.py`, plus one in `tests/test_nightrun.py`).

What it does: books every cloud call in `spend.jsonl` (model, tokens, USD, a short purpose label, never text), refuses a call whose worst case would push the month past 20 USD, and runs the rules stand-in instead, writing a zero-cost "blocked" line. Local models are free. An unknown model, a negative count or a corrupt ledger line stops cloud calls (fail closed). The weekly shift report shows month to date, the cap and the number of fallbacks.

Limits, honestly:
- Prices are list prices typed in from the Claude docs on 2026-12-20; if they change, the table must be updated by hand. A discount or a price change is not seen.
- The gate bounds one call by its worst case, so the month can end at most one call's real cost under the cap, but it relies on the caller passing honest token estimates and the real token counts from the API.
- Nothing calls the cloud yet. This is the gate the model-backed Copilot must go through; a call that bypasses `Ledger.guarded` is not counted.
- The ledger lives next to the night run's outputs on the night host; it is not synced to the repo.
