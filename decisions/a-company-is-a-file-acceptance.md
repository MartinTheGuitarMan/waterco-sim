# 2026-12-26: A company is a file, what "done" means (set before the code)

TLDR: Setting the keys and the checks for one short file that names a company and points to its tables before the code, because "new company = new file" is the plainest test of whether the Matrix stands on its own.

Item: `inbox/engineering/2026-12-26-a-company-is-a-file.md`. A pure move for WaterCo: no value changes, no start week. One new package, PyYAML, loaded the safe way only.

## The file
`waterco.yaml` at the package's root. All paths are relative to the folder the file lies in.

| Key | What | Needed |
|---|---|---|
| `name` | what the company is called | yes |
| `kind` | `waterworks`, the only kind the Matrix knows | yes |
| `first day` | the date of sim week 1, a Monday | yes |
| `company side` | `how we work`, `crew`, `who they are`, `spares`, `assets`, `criticality` | yes, and the tables must be there |
| | `register`, `pairs`, `checks`, `approved jobs`, `maturity` | the key is optional, and so is the table: the company makes it when it decides something |
| `hidden side` | `people` (a table) and `plant` (a folder) | yes |
| `rules from week` | the list of dated changes | no. Without it every rule holds from week 1 |

- **An optional table that is there but not named stops the run,** if it lies where WaterCo keeps it (`org/`). Otherwise a decision could be written down and silently not happen. `waterco.yaml` names them all from the start.
- **The night's state** gets `company file`: the company's name. A state without it is WaterCo's, from before this change.
- **Without a file** a folder means `waterco.yaml` in that folder, so `--root .` on the night host is as before.

## Checks
1. **Same history.** Digests of sim weeks 1 to 8 and all files of eight nights on seed 11 are as on the branch before, except that the state has the company's name.
2. **The night goes on.** A state saved by the code before, after five nights, is accepted and night six is the same. No script on the night host changes.
3. **New company, new file.** Kalla, the invented second waterworks, lies in a folder of its own in the same checkout, with other names for its tables, and runs eight weeks from `kalla.yaml`. Both companies' results are the same alone and one after the other in the same process.
4. **No mixing.** Kalla's state with WaterCo's file, and the other way round, is refused and nothing is written.
5. **The file is checked.** Unknown key, missing key, a key twice, unknown kind, a table that is not there, a path outside the package, one table on both sides, a first day that is no Monday: each stops the run with the file and the key, and five planted at once come together.
6. **No second truth.** The only value in the file that is not text is the first day.
7. **Hidden stays hidden.** What the company side is given has no path from the hidden side. A planted one is found.
8. **Own rules.** Kalla without a list has every rule from week 1. A change in WaterCo's list does not change Kalla.
9. **Docs follow.** `docs/architecture.md` shows the file and says in five lines how to start a company.
