# 2026-12-24: Nobody writes work orders from the sofa, what "done" means (set before the code)

TLDR: Setting the checks for when a log entry is written before the code, because today a day tech writes on a Sunday; when it is built, people write while they are at work.

Item: `inbox/engineering/2026-12-24-no-sofa-writing.md`. Sim layer only.

- **At work** means: on the day shift of a working day and not sick or on leave, or called in and still on the job. It is the same rule that decides who can be given a job, asked from one place.
- The time somebody would have written, by habit, is drawn as before. If they are at work then, nothing changes. If not, the entry is written when their next shift begins.
- Somebody who leaves the company before that shift writes when the job ends, so that no entry is lost.

## Checks
1. **Always at work.** Over 20 seeds and half a year with the full core, every entry from the start week on is written while its author is at work. The same check on the old way finds entries that are not, so it can fail.
2. **Never too early.** No entry is earlier than the end of its work, nor earlier than the author's habit would have it.
3. **Habit kept.** Entries that were in working time have the same time as before, to the minute. The text of every entry is the same as before.
4. **Not lost, not twice.** Every entry is in exactly one week's report, also when it lands in a later week than its job.
5. **The company's files decide.** With other shift hours in `org/how-we-work.csv`, the entries follow them. Somebody who has left is handled.
6. **Finished weeks stay.** Every entry the reports of sim weeks 1 to 5 show on seed 11, sofa entries included, is the same with and without the change, and so are their replay digests.

Start week: 6, `log-1-at-work`.

## Amendment, 2026-12-26
TLDR: Check 3 counts `running again` as a time and not as text, because WaterCo's log has that field from sim week 8 and what people write there may depend on when they write (`decisions/measure-mttr-acceptance.md`).
- An entry that moves may have another `running again`. All its other fields are the same as before.
- An entry that does not move is the same in every field, `running again` included.
- No other check is changed, and nothing in the sim.
