# 2026-12-26: MTTR from the alarm and the log, what "done" means (set before the code)

TLDR: Setting the checks for the new time in the log before the code, because the company wants MTTR measured; when it is built, the figure runs from the alarm to the time a tech wrote.

Item: `inbox/engineering/2026-12-26-measure-mttr-from-the-log.md`. Company decision: `decisions/2026-12-26-mttr.md`.

## How it works
- **Column:** `running again` in `log fields` (`org/how-we-work.csv`). It is on the form for every entry written from its start week on. Routine PM and checks where nothing was found leave it empty: nothing was down.
- **What a person writes** starts from the end of the job. All numbers are invented, set here before the first run. `q` is the person's log quality, `wait` the hours from the end of the job to the entry.
  - Left empty with probability 0.4 × (1 - q).
  - Otherwise the time of writing instead of the real one with probability 0.3 × (1 - q).
  - Otherwise remembered with a normal error of 0.1 × (1 - q) × `wait` hours, at most 2 hours as standard deviation.
  - Then rounded: to the minute at q 0.9 or more, to 5 minutes at 0.6 or more, else to 30 minutes. Never later than the entry itself.
- **Alarm:** a stop as the shift report lists it, asset and time to the minute.
- **Matching,** from the log's text and the alarms only. Entries are taken in the order they are dated. A job entry (not a routine PM, not "nothing found") takes the latest free alarm on its asset that is not after its `running again` time, or not after its own date when that field is empty. An empty field uses up the alarm, so a later job is not measured from an old stop.
- **The figure for a week:** the mean of `running again` minus the alarm, over entries dated in that week. Beside it: stops measured, of the stops that got an entry that week, and how many stops have no entry yet. On its own line: jobs on pumps that never stopped.

## Checks
1. **Off is off.** Without the column in the file, the log, the shift report and the KPI table are the same as on the code before, letter for letter.
2. **Text stays.** With the column on, every other field of every entry is the same as with it off, over 10 seeds.
3. **No truth in the figure.** With every truth field scrambled except the alarm times, the published KPI text is unchanged, and the true MTTR moves.
4. **It can be wrong.** Over 10 seeds the log's MTTR differs from the true one. With a cast at quality 1 and no delay, every measured stop is within a minute of the truth.
5. **Bad times are not used.** Empty, and before every alarm on that asset: not in the average, and "stops measured" is lower.
6. **Right pump.** Hand-made cases: two stops on one pump, two pumps at once, an empty field followed by a later job, an entry on the wrong asset.
7. **Old entries stay old.** With a start week, entries dated before it have an empty field. A stop alarmed before it and logged after it can be measured.
8. **Never per person.** The shift report and the grapevine are the same with the column on and off, and no KPI text holds a name from the crew file.
9. **No stops, no number.** A week without a measured stop says "no stop measured".
10. **The page follows.** The published KPI file and the dashboard card show the number and the count, and the note about one time field is gone. Weeks before the start week keep it.
11. **Finished weeks stay.** The replay digests of sim weeks 1 to 6 are the same as on `main` on the same machine, and a start week that has already run is refused.
