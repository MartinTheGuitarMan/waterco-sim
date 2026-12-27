status: ready
kind: sim
needs: docs/architecture.md, inbox/engineering/2026-12-25-waterco-out-of-the-code.md, inbox/engineering/2026-12-26-every-event-its-own-luck.md

# A company is a file

TLDR: One short YAML file names a company and points to its tables, and the Matrix runs whatever file it is given, because "new company = new file" is the plainest test of whether the Matrix stands on its own.

The owner's idea, 2026-12-26: "A company = YAML file". Pure Matrix; WaterCo never hears of it. The tables have to be out of the code first, so this comes after `2026-12-25-waterco-out-of-the-code.md`, which ends with
one package root and a second waterworks as a test. This item puts a front door on that.

## Want
A file at the package's root, for WaterCo `waterco.yaml`. In spirit, with the exact keys set in the checks:

```yaml
name: WaterCo
kind: waterworks            # the Matrix must know this kind; it knows one today
first day: 2027-01-04

company side:               # what they have, believe and have decided
  how we work: org/how-we-work.csv
  crew: org/crew.csv
  register: org/assets.csv
  # ... and the other tables in org/

hidden side:                # how it really is
  people: hidden/people.csv
  plant: hidden/plant

rules from week: decisions/dated-changes.csv
```

- **The file is the only way in.** The night, the replay and the trials take a company file. Without one they take `waterco.yaml`, so nothing on the night host has to change.
- **The big lists stay tables.** The file says where they are. It repeats no number that a table already holds: not the crew's size, not the count of pumps, not the demand. Two places for one fact drift apart.
- **Two sides, kept apart.** The file names which tables are on which side and gives no hidden value itself. Code that makes something for the company gets the company side only.
- **The seed is not in the file.** The same company can live many lives. The seed belongs to the run and stays in the night's state, as `docs/architecture.md` says: Matrix + package + seed + decisions.
- **A company of its own time.** WaterCo's list of rules and start weeks is WaterCo's history. A new company names its own list, or none, and then every rule holds from its week 1.

| Where | What |
|---|---|
| **Matrix** | reads and checks a company file; knows which kinds of company it can run |
| **Package** | the file itself, at the root. No table changes or moves |
| **Run** | the night's state remembers which company it belongs to |

## Done when
The checks, with their numbers, are in `decisions/a-company-is-a-file-acceptance.md`, committed before the code. At least:
1. **Same history.** Through `waterco.yaml`, the replay digests, weekly reports and KPI files of every sim week that has run are the same as before, byte for byte.
2. **The night goes on.** A state saved before this change is accepted as WaterCo's, and the next week runs. No change to the scripts on the night host.
3. **New company, new file.** The second waterworks from the item before runs eight weeks from its own file, in the same checkout, with no change to the code. Neither company's result changes because the other exists.
4. **No mixing.** A night state from one company is refused with another company's file, before anything is written.
5. **The file is checked.** An unknown key, a missing one, a kind the Matrix does not know, a table that is not there, a path outside the package, the same table on both sides: each stops the run. The message names
   the file and the key, and all problems come at once.
6. **No second truth.** A test finds no number in the file that a table also gives.
7. **Hidden stays hidden.** What the company side is given holds no path or value from the hidden side, and a planted one is found.
8. **Own rules.** With no list of start weeks, every rule holds from week 1. WaterCo's list has no effect on another company.
9. **Docs follow.** `docs/architecture.md` shows the file, and says in five lines how to start a company.

## Limits
- **One new package: PyYAML.** Today `ontology/sim.yaml` is written as JSON so that none is needed, but nobody wants to write a company in JSON. Load it the safe way only. An engineering pass may not install anything on its own, so
  setting this item to `ready` is also the owner's yes to this one package, on the day host and the night host.
- `org/` and `hidden/` keep their names, places and contents.
- Not an ontology. The owner decided on 2026-12-23 that there is one, `ontology/sim.yaml`, and no `ontology/company.yaml`. This file says which company, never what can exist.
- One kind of company: a waterworks. A second kind is a later step in `docs/architecture.md`.
- The dashboard and the reports branch stay WaterCo's.

## Later, as an item of its own
**An almost empty file.** "Small waterworks, five stations, tired pumps", and the Matrix invents the rest. It is left out because it is another kind of work: somebody must first decide what a typical small waterworks and its people
look like, which `docs/architecture.md` leaves open on purpose until there is a second company, and this item is a pure move. Two things to settle then: the invented tables are written out once as ordinary files, so that they can be read and changed by hand; and the seed that invents a company is not the seed
that runs it.
