# Local-model Copilot check (2026-12-20)

Criteria set first: `decisions/2026-12-20-local-copilot-acceptance.md`. One simulated year, seed 2, model `gemma3:4b` through Ollama on the night host, proposals accepted in every arm that has a Copilot.

| Arm | Log completeness | Corrective jobs | Cause right | Cause wrong | Spares cost, truth (SEK) | Spares cost, log (SEK) | Missing (SEK) | Wrong (SEK) | Seconds |
|---|---|---|---|---|---|---|---|---|---|
| as written | 0.59 | 129 | 78 | 15 | 430,650 | 459,050 | 188,400 | 216,800 | 0 |
| rules, creativity 0.0 | 0.74 | 129 | 106 | 23 | 430,650 | 691,150 | 0 | 260,500 | 0 |
| rules, creativity 0.3 | 0.74 | 129 | 99 | 30 | 430,650 | 691,150 | 0 | 260,500 | 0 |
| local model gemma3:4b | 0.74 | 129 | 101 | 28 | 430,650 | 658,150 | 0 | 227,500 | 630 |

Local arm: 124 model calls, 129 valid answers, 0 rejected, 0 failed, 0 answered by the rules Copilot instead, 0 skipped with the server marked down.
Valid share of corrective jobs: 100% (criterion: at least 90% to count as run).
Spend ledger: 0.00 of 20.00 USD used in 2026-12; 0 calls fell back to the rules stand-ins.

Read honestly:
- **It ran.** All 129 corrective jobs got a valid answer (the criterion was 90%), none rejected and none needed the fallback. The whole year took 10.5 minutes on the night host for 124 model calls (about 5 seconds each); a repeat costs nothing because of the cache.
- **Quality sits between "no helper" and the rules helper.** Wrong causes: 28 of 129 (22%) for the local model, 15 (12%) with no helper, 23 (18%) for the rules helper at creativity 0.0, 30 (23%) at 0.3. So the 4B model is about as wrong as an over-creative rules helper. Right causes rise from 78 to 101, because the helper fills blanks the technicians left.
- **The rules baseline is not clean.** At creativity 0.0 it still gets 23 wrong, because it defaults to "bearing" when the entry gives no hint. The comparison with the model is therefore against a baseline that is itself not neutral.
- **Spares cost moves the wrong way for all helpers.** Missing spares drop to zero in every Copilot arm (the helper always fills them), but wrong causes book the 38,000 SEK motor in the wrong cases: the log total goes from 459,050 SEK (truth 430,650) to 658,150 for the model and 691,150 for the rules helper. A helper that fills everything makes the books too high, not just fuller.
- **One seed, one year.** The gaps between the model (28 wrong) and rules at 0.3 (30 wrong) are not a result; only the pattern is, and the seeded year is the same for all arms, so the comparison is fair but thin.
