status: draft
kind: sim
needs: decisions/2026-12-26-mttr.md, decisions/2026-12-20-kpi-acceptance.md

# Measure MTTR from the alarm and the log

TLDR: The log can carry the time a pump was running again, and MTTR is counted from the alarm to that time, because the company has decided to measure it and the log has only one time today.

WaterCo asked for this itself (`decisions/2026-12-26-mttr.md`), so the line "do not add a field" in `2026-12-24-no-sofa-writing.md` is fulfilled, not broken: it was the company's to find out, and it did.

## What is there today, read from the code
- **The alarm time is already something the company sees.** The shift report lists each stop as "tripped" with a time, to the minute (`src/wpc/report.py`). Nothing new has to be shown.
- **The running-again time is not.** The report only says that a pump is still out of service at the turn of a week. The sim knows when a job ended (`repair_h`), and that number is the truth. It must never reach a company figure.
- **The log's columns are a company fact** (`log fields` in `org/how-we-work.csv`), but the sim accepts only the seven it knows (`LOG_COLUMNS` in `src/wpc/company.py`) and stops the night on any other.
- `kpi.from_log` gets log rows and no truth. The published MTTR is a fixed sentence.

## Want
- **One new column the sim can write: `running again`.** WaterCo's file says if and from which week it is used. The sim follows.
- **A person writes the time, so it can be wrong or missing.** It starts from when the job ended, and then depends on how carefully that person fills in the log and how long they waited to write. It can be rounded, off or left empty.
- **MTTR from the log** = `running again` in the log minus the alarm, for each stop. The alarm belongs to the entry by asset and time, the way a person would match them: the latest alarm on that asset before the time written, not already used by another entry.
- **How many stops lie behind the number** stands next to it: stops measured, out of stops alarmed. An average of one must look like an average of one.
- **Jobs on pumps that never stopped** are counted on a line of their own and are not in the average.

| Where | What |
|---|---|
| **Matrix** | the log can hold the time, and people write it the way people do |
| **Package, hidden side** | nothing new |
| **Package, company side** | the new `log fields` line in `org/how-we-work.csv`, with its start week. WaterCo writes it, not this item |

## Done when
The checks, with their numbers, are in `decisions/measure-mttr-acceptance.md`, committed before the code, and `decisions/2026-12-20-kpi-acceptance.md` gets a dated amendment, because its check 10 says that MTTR cannot be measured. At least:
1. **Off is off.** Without a new column in the company's file, the log, the reports and the KPI files are the same as before, letter for letter.
2. **Text stays.** With the new column on, every other field of every entry is the same as before. The new time draws its chance from a stream of its own.
3. **No truth in the figure.** Scrambling every truth field except the alarm times the shift report already shows leaves the published figure unchanged. This extends check 8 of the KPI criteria.
4. **It can be wrong.** Over many seeds the log's MTTR differs from the true one. With careful people who write at once, the two are equal to the minute.
5. **Bad times are not used.** An empty time, or one with no alarm before it, is left out of the average and lowers the "stops measured" count.
6. **Right pump.** Two stops close together, on one pump and on two, are matched to the right alarm. An entry with the wrong asset is not matched by help from the truth.
7. **Old entries stay old.** Stops before the start week have no running-again time and are not filled in afterwards. A stop alarmed before the start week and logged after it is measured.
8. **Never per person.** No report, page or KPI file shows a repair time next to a name. The shift report lists entries by author, so the new time is not added to those lines.
9. **No stops, no number.** A week without a measured stop says so. It does not show 0 and does not say "one time field".
10. **The page follows.** The published KPI file and the dashboard card show the number and the count, and the card's note about one time field goes away once the column is in use.
11. **Finished weeks stay.** Nothing changes before the company's start week, and the replay digests are the same as on `main` on the same machine.

## Limits
- Waiting and repairing are not split, and there is no column for when the work started (owner, 2026-12-26: a later step, maybe after the strategy and targets workshop).
- `org/` is not touched here, and the pass's guard refuses it. **The order matters:** this code first, then WaterCo's line, both before the night of its start week. The other way round, the night stops on a column it does not know.
- The control system does not give a running-again time. Jocke is checking that, and the answer is the company's.
- The Copilot helper does not fill in the time.
- How well people remember a time is invented, set before the first run, and says so.
- No targets, no reminders to fill in the field, and no advice.
- The pull request says what was tested on other seeds, never what seed 11 will show.
- If a check fails, report it. Do not tune until it passes.
