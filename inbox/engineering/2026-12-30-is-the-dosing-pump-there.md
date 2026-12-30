status: draft
kind: sim
needs: decisions/2026-12-29-check-orders.md, decisions/2026-12-29-asset-list.md, inbox/engineering/2026-12-25-a-check-the-company-orders.md

# Is the line 2 pH dosing pump there?

TLDR: WaterCo can send somebody to see whether the line 2 pH dosing pump exists, and gets an answer that the rest of the sim agrees with, because the walkdown and the maintenance log say different things about it today.

The owner said yes on 2026-12-30 to sending somebody to look.

## What is there today, read from the code on 2026-12-30
- **Two sources disagree.** The walkdown reported `WC1-PL-L2-DOS03` as scrapped years ago. The log has a routine service on it in sim week 8 (WO-00045).
- **The company cannot ask.** A check of kind `fact` needs a line in `hidden/plant/facts.csv`, and there is none for this pump. An order without it stops the night.
- **A new line there stops the night too.** WaterCo has asked for facts since sim week 9, so that week is remembered with the file as it was. Tried on a copy with an invented life.

## Want
- **Facts from a week on.** A fact can be added later without touching the weeks that have run.
- **The question** `is it there`, for `WC1-PL-L2-DOS03`.
- **One truth.** What the sim runs, what a walkdown would find and what the person who goes there says agree from the start week. If that means a machine stops or starts to exist, its work, its dose and its luck follow.
- **The answer is set by a rule** written in the checks before anybody works it out.

## Done when
The checks are in `decisions/is-the-dosing-pump-there-acceptance.md`, committed before the code. At least:
1. **Same history.** Every finished week is identical, and the night accepts the new fact.
2. **It is answered.** An order with `is it there` for this pump, by two named people, gives one answer in the weekly report's ordered checks.
3. **It agrees.** From the start week the answer, the machines the sim runs and the walkdown's plant say the same about this pump. No service is done on a machine that is not there.
4. **The old weeks stand.** Entry WO-00045 and the walkdown report stay as written. Nobody in the sim explains them.
5. **The others do not move.** Whatever the answer, no other machine's luck changes.
6. **Still refused:** a question the sim has no answer to, and a fact changed for a week that has run.

## Limits
- **Do not tell the answer** in the pull request, the journal or the report to the owner. WaterCo finds out by going there.
- `org/` is not touched. WaterCo orders the check itself, for a week after this is merged, and decides itself what happens to its asset list.
