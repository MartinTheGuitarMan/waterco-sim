# 2026-12-22: Engineering may push its own branches, the owner merges

TLDR: Recording the owner's standing OK for engineering branches, because every push needed a separate go and a pull request cannot be opened without one; `main` stays the owner's.

Decided by: owner, 2026-12-22 ("Yes", to the four points below).

- **Merged:** the engineering pickup (`docs/engineering-pass.md`).
- **Standing OK:** a pass may push `eng/*` branches and open pull requests after `python -m wpc.pickup guard` passes and the sensitive-text scan is clean. These branches are public as soon as they are pushed.
- **`main` on GitHub is protected:** no direct pushes, also not by the owner's own login; changes come through pull requests. The owner merges.
- **Schedule:** one engineering pass a day on the day host.
- **Not covered:** any other branch, merges, locked seeds, study criteria, spending, company matters.
