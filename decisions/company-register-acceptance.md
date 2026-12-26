# 2026-12-26: The company's own asset register, what "done" means (set before the code)

TLDR: Setting the checks for a company register apart from the real plant before the code, because today one list is both; when it is built, WaterCo decides what stands on its own list, week by week, also when that is wrong.

Item: `inbox/engineering/2026-12-23-company-register.md`.

## How it works
- **The plant** stays `assets.build()`: machines, wear, faults, parts, PM and the instruments read it. **The company register** is the same starting list plus the company's entries, for the week that is asked about.
- **The file** is `org/register.csv`, one entry per line. The company makes it when it decides something. Without it the register is the starting list. Columns:
  `asset_id, entry, parent_id, asset_type, name, duty, criticality, rotating, installed, from_week, decision`.
  - `entry` is `add`, `change` or `remove`. In a `change` an empty cell means "as before", and `none` empties a class or a year. A `remove` has no other cells.
  - An asset type of `unit` adds a place that assets can stand in. Area and unit follow from the parent.
  - One entry per asset and week. `decision` is a file in `decisions/`.
- **Refused, with the line and all problems at once:** what cannot be carried out, such as adding what is listed, changing or removing what is not, a parent that is not listed, a class other than A, B or C, no decision file.
  **Not refused and not mentioned:** an entry that does not agree with the plant.
- **A log entry** can only name what is listed when it is written. If the machine is not, the writer picks the nearest thing on the list: same place and type, else same place, else same type, else anything. Their own words then
  give the kind of machine and no number. The choice is by chance, from a random stream of its own. This rule is invented.
- **On-call** goes by the class, type and standby the register gives. An asset that is not listed has no class and no known standby.
- **KPIs from the log** count the rotating assets on the register, week by week. The truth's figures count the machines.
- **The control system** has its own tags and does not read the register. Alarms, on-call lines and jobs waiting for parts name the pump as before, listed or not.

## Checks
1. **No entries, no change.** On seed 11, all files of sim weeks 1 to 8 are the same as on `main`, byte for byte, with and without the rules Copilot. The replay digests are the same.
2. **Invented entries.** Assets added in two steps in different weeks, one never added, a wrong class, an asset that does not exist, and one removed while it still stands in the plant: each shows from its week and not before.
3. **Faults do not care.** With a pump off the register the hidden truth is the same as with it on. Its entries name something that is listed. The truth column of the KPIs and the scoring still have the right pump.
4. **On-call follows the class given,** right, wrong or missing, from the week of the entry.
5. **KPIs count the register of that week.** A window over a change counts each week with its own number.
6. **Old entries stay readable.** Entries written before an asset leaves are the same as without the removal.
7. **Finished weeks stay.** An entry added, changed or removed so that it reaches into a week already run is refused and nothing is written. A night that resumes across a start week gives the same files as one that did not stop.
8. **New assets are only names.** They have no series, wear, faults or PM, and a sim-side check names them.
9. **Nobody is told.** With a wrong register, reports, KPI file and page have no line about it and no warning. The walkdown report is the same as before.
10. **Broken files are refused** before anything is written, each with a message that says what is wrong.
11. **Studies and pilot** do not read the register.

No start week is needed: without entries nothing changes, and each entry brings its own.
