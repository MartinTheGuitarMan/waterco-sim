# 2026-12-31: Is the line 2 pH dosing pump there, what "done" means (set before the code)

TLDR: Setting the checks and the rule for the answer before the code, because the walkdown and the maintenance log disagree about `WC1-PL-L2-DOS03` and the owner said yes to sending somebody to look; when it is built, an ordered check gets an answer the whole sim agrees with.

Item: `inbox/engineering/2026-12-30-is-the-dosing-pump-there.md`.

## The rule for the answer (set before anybody works it out)
`random.Random("line 2 pH dosing pump").choice(["yes", "no"])`, drawn once. Even odds: neither the walkdown nor the log counts for more.

## How it works
- **Facts from a week on** are in `hidden/plant/facts-dated.csv`: `asset_id, question, answer, note, from_week`. `facts.csv` is not touched.
- **The question** `is it there` has the answer `yes` or `no`, nothing else.
- **The start week is sim week 13.** Weeks 1 to 10 have run when this is written, and 11 and 12 run before a merge can be counted on.
- **From the start week the answer is the truth** for the whole sim, whether or not anybody has asked.
  - `yes`: the machine goes on as before, and a walkdown from that week finds it.
  - `no`: the machine does not run, wear, fault or get work. What was open on it is dropped. Its place in `machines.csv` stays, so no other machine gets another number.
- **An order for the fact** can only begin in the start week or later.

## Checks (`tests/test_there.py`, invented facts on copies of the package; both answers are tried)
1. **Same history.** With the fact, a run is the same as without it up to the start week. The night accepts the new row after weeks have run, and remembers each row once its week has run.
2. **It is answered.** An order with `is it there` by two named people gives one answer, the one in the file, in the weekly report's ordered checks.
3. **It agrees.** With `no`, from the start week the machine never runs, starts or draws current, and has no defect, PM, check, job under way or log entry. It is not in the walkdown's plant. With `yes`, the run is unchanged and the walkdown's plant has it.
4. **The old weeks stand.** A walkdown without a week, and everything before the start week, is as before.
5. **The others do not move.** With either answer no other machine gets other dice, another number in `machines.csv` or another PM day. Other work may be done at another time, since nobody is busy with a machine that is gone.
6. **Still refused:** an order for a question with no answer, or one that begins before the fact does; a fact row changed or removed after its week has run; a new row that begins in a week already run; an answer to `is it there` that is not `yes` or `no`; a row for a machine the plant does not have.
7. **No language model** is needed.

## Not part of this
The company's order in `org/`, its asset list, and what anybody in the sim makes of WO-00045 or the walkdown report.

## Amendment 1 (2026-12-31): the check itself is in the log
TLDR: Check 3 said a machine that is not there has no job and no log entry, but sending somebody to ask is a job with an entry, so the check now excepts that.

3. **Read as:** no defect, PM, check after a false report, other job or log entry for work on it. A check the company orders on it is carried out and logged: `is it there` answers `no`, and any other such check says there is nothing there.
