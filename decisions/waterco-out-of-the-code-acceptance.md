# 2026-12-26: The rest of WaterCo out of the code, what "done" means (set before the code)

TLDR: Setting the checks for moving WaterCo's plant from the code to its package files before the move, because another company cannot use the Matrix while WaterCo lives in it; when it is done, nothing that happens at WaterCo has changed.

Item: `inbox/engineering/2026-12-25-waterco-out-of-the-code.md`. A pure move: no value changes, no start week.

## Where things go
| What | File |
|---|---|
| The starting asset list | `org/assets.csv`, which holds it already. The class still comes from `org/criticality.csv` |
| The machines the sim runs, in the order that decides their chances | `hidden/plant/machines.csv` |
| The plant as a walkdown finds it | `hidden/plant/as-found.csv`, with notes from `asset-notes.csv` |
| Normal size, load, current, vibration and temperature of each type | `hidden/plant/machine-types.csv` |
| The demand's size, peaks and season; water used in the plant; hours to refill the storage | `hidden/plant/works.csv` |
| Storage volume and each station's share of the demand | already in `nodes.csv` and `links.csv`; the second copy goes |
| Travel time | `hidden/plant/travel.csv`, by unit, area or site: the nearest one above a machine counts |
| Part prices, promised and real delivery times | `hidden/plant/parts.csv` |

- **One root.** `company.load(folder)` gives a company with everything that belongs to it, and every default path comes from `package.py`.
- **Ids mean nothing.** Site, area and unit are read from the columns and the parents. An id has no space, comma, semicolon, equals sign or bar, because other files and the historian use those.
- **An area is `plant` or `network`.** Those two words are the Matrix's, like `booster pump`: they are part of the way through a waterworks.

## Checks
1. **Same history.** On seed 11, replay digests of sim weeks 1 to 8 are as on the branch before. All files of eight nights are too, byte for byte, with and without the rules Copilot, and so is the walkdown report.
2. **The night goes on.** A state saved by the code before, after five nights, is accepted, and night six gives the same files as without the change.
3. **Not in the code.** A test finds no id from any WaterCo list, and nothing that starts with the site's id, in `src/wpc/` or `ontology/`. Exceptions are named with a reason. It finds a planted one.
4. **Another waterworks.** Invented, ids without dashes, other numbers of pumps and stations, other demand and distances, from files alone, for eight weeks with every dated change live. Water and chlorine add up to 1e-9, and reports, KPIs and rumours are written with no WaterCo id in them.
5. **The files decide.** For each file above, one change in it changes the result.
6. **No hidden default.** A missing file, a missing column, an unknown machine type, a duplicate id and a missing parent stop the run with the file and the row, and several problems in one file come together.
7. **Finished weeks stay.** A change to any moved file after a week has run with it is refused before anything is written. The class column in `org/assets.csv` is not counted, since the class comes from elsewhere.
8. **Hidden stays hidden.** No hidden path, demand number, travel time or real delivery time is in a report, KPI file, page or the published state.
9. **Docs follow.** `docs/architecture.md` and both READMEs under `hidden/` say what is true afterwards.
