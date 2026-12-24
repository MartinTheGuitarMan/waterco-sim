# 2026-12-24: People, the general in the Matrix, the individual in the package, what "done" means (set before the code)

TLDR: Setting the checks for moving WaterCo's people out of the Matrix's folder before the code, because another company could not use the Matrix while WaterCo's techs live in it; nothing that happens in the sim changes.

Item: `inbox/engineering/2026-12-23-traits-belong-to-the-package.md`. A pure move.

- **`hidden/`** is the package's hidden side: true whether anybody at WaterCo knows it or not. `hidden/people.csv` holds the true traits with the reason for each. The pipe network of parts A to C, which was in `plant/`
  and has not run yet, moves to `hidden/plant/`, so that there is one such place. A README says what belongs there.
- **`ontology/sim.yaml`** says which traits exist, their range and what each does.
- **`org/`** keeps what it has. No trait is changed.

## Checks
1. **One place.** The path to the hidden side is written once in the code.
2. **No names.** No first name, family name or nickname from `org/crew.csv` or `org/characters.md` is in any file under `src/wpc/` or `ontology/`. The test finds a planted name.
3. **Another crew.** An invented crew with other names, of another size and with other traits, runs eight weeks through the core with no change to the code; every job is done by one of them.
4. **Refused with a clear message:** a tech without traits, a trait the Matrix does not know, a trait that is missing, a value outside its range. All problems are named at once.
5. **Nothing moved but the files.** The replay digests of sim weeks 1 to 8 on seed 11 are the same as before, and so is the walkdown report. The traits are the same numbers.
6. **Hidden stays hidden.** No path or value from `hidden/` in the reports, KPIs, grapevine, the published state or the dashboard's sources.
7. **Finished weeks stay.** The night refuses a change to the true traits after a week has run with them, as it does for the pipe network.
