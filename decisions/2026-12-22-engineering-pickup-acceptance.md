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

## Amendment, 2026-12-24: an item can wait for another item to be built
Asked for by the owner. TLDR: An item that needs another item now waits until that one is done, because the tool only looked for the file and would have taken skills before traits, and the graph viewer before the physics.

9. **Waits for the work, not the file.** If `needs` names a file in `inbox/engineering/`, that item must say `status: done` on `main`. While it says anything else, or is missing, the item is listed as waiting.
10. **Done is said in one place.** The pull request that finishes an item sets its `status: done`, so the owner's merge makes it true. A done item is never offered and never listed as in progress.
11. **Only `main` counts.** An item marked done on a chat branch or a local branch does not release anything.
12. **The queue of today comes out in the right order.** With each item marked done in turn, the tool offers: failures reach the water (stations), chlorine, pipes, then the others, with traits before skills.
Nothing else changes: other `needs` still only have to be on `main`.

## Amendment, 2026-12-24: package checksums in the lock file
Approved by the owner ("Yes, exception and push"). TLDR: The guard lets the package index's own addresses and checksums in `uv.lock` through, because it read 279 of them as tokens and stopped a clean branch.

13. **Only there, only that.** In `uv.lock`, an address under `https://files.pythonhosted.org/packages/` with its hash path, and a `sha256:` sum of 64 hex digits, are taken out of the line before it is read.
    What is left of the line is still checked: a token, an email or a home path in `uv.lock` is refused, and so is a sum or address like that in any other file.

## Amendment, 2026-12-28: a merge from main is not the branch's own work
Asked for by the owner ("fix the guard"). TLDR: The guard no longer blames a branch for what `main` brought in through a merge, because it refused a clean branch over a company decision the owner had already merged.

14. **What came from `main` passes.** A branch that merges `main`, where `main` has changed a guarded path, edited a decision or holds a line the guard would refuse, is not refused for it.
15. **What the merge itself does is still the branch's.** In a merge commit, a file that is like none of the sides is checked for its path, and a line that is on none of the sides is read for leaks. Also when a later commit takes it away.
16. **Undoing `main` is a change too.** The finished branch is also compared with `main` directly: a merge that drops `main`'s change to a guarded path or a decision is refused.
17. **Other branches count.** Commits that come in from a branch that is not on `main` are checked one by one, as before.
