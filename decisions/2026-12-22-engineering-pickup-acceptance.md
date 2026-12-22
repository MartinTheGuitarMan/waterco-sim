# 2026-12-22: Engineering picks up its own work, what "done" means (set before the code)

TLDR: Setting the checks for the engineering pickup before the code, because the owner asked for more automation and the item is on the sim roadmap; a session should find ready work by itself, build it on a branch and leave the merge to the owner.

- **Split.** The company decides, the sim enables. Company matters stay in `decisions/`; work for engineering is one file per item in `inbox/engineering/` (format in its README). The pass is described in `docs/engineering-pass.md`.
- **Scope:** `src/wpc/pickup.py` with two commands. `next` finds the item to build. `guard` says whether a finished branch may leave the machine. Both are rules, no model. Scheduling the pass, branch protection on GitHub and the standing OK to push `eng/*` are the owner's and are not part of this step.
- **Checks (`tests/test_pickup.py`, local git repos, no network):**
  1. Only items with `status: ready` and all required parts are offered; a draft is skipped silently, a ready item with a part missing is reported with what is missing, never offered.
  2. Items are read only from the owner's repo: `origin/main` and `origin/chat/*`. An item on any other branch, or only in the working tree, is not seen.
  3. An item that has an `eng/<name>` branch, here or on the remote, is not offered again. Otherwise the oldest item goes first, one at a time.
  4. An item that names a decision not yet on `main` waits, and the answer says for which file.
  5. An item marked `kind: company` or `kind: mixed` is never offered; it is listed as going back to the owner and Chat.
  6. `guard` refuses: a branch not named `eng/...`; a change to a guarded path (study criteria, `org/`, `CLAUDE.md`, `LICENSE`, `.github/`, the pickup and publishing guards themselves, an existing decision file other than by adding lines at its end); a home path, email address, or key in any commit's added lines or message, also when a later commit removes it; a commit whose author is not the no-reply identity; a branch that is behind `main`.
  7. `guard` passes a clean branch, and lists what it checked.
  8. Neither command writes to the repo, pushes or merges.
- **Limit.** The guard is a fence for mistakes, not for a hostile session. The gate that counts is the owner's merge.
