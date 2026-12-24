# Work for engineering

One file per item, named `YYYY-MM-DD-short-name.md`. The company decides (`decisions/`), engineering builds what the sim needs for it.
Copy this, fill it in, and set `status: ready` when it may be built. Anything else is left alone.

```
status: draft
kind: sim
needs: decisions/2026-12-22-example.md

# Short title

## Want
What the sim should do, in plain words.

## Done when
How you will know. One line per check.

## Limits
What must not change. Say "none" if there are none.
```

- **status:** `draft`, `ready`, `hold` or `done`. The pull request that finishes an item sets `done`.
- **kind:** `sim` (engineering builds it), `company` or `mixed` (goes back to the owner and Chat: split it first).
- **needs:** decision files it rests on, separated by commas, or leave the line out. They must be on `main` before the item is picked up.
  Another item (`inbox/engineering/...`) counts only when it says `status: done` there.
- The item becomes branch `eng/<file name>` and a pull request. The owner merges, or comments what to change.
- A weakness in what the company uses is not a sim bug. Do not ask engineering to polish it unless the company decided to.
