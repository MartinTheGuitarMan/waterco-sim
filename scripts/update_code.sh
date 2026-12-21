#!/bin/sh
# Bring this checkout up to GitHub's main (the single source of truth), fast-forward only. Never stops a night.
# The remote is WATERCO_CODE_REMOTE or the URL in ~/waterco-data/reports-remote. After an update the new code must import;
# if not, go back to the commit we came from. Prints one line saying what it did.
cd "$(dirname "$0")/.." || exit 0
REMOTE=${WATERCO_CODE_REMOTE:-$(cat "$HOME/waterco-data/reports-remote" 2>/dev/null)}
SMOKE=${WATERCO_SMOKE:-".venv/bin/python -c 'import wpc.nightrun'"}
[ -n "$REMOTE" ] || { echo "update_code: no remote set, skipped"; exit 0; }
[ -z "$(git status --porcelain --untracked-files=no)" ] || { echo "update_code: working tree is dirty, skipped"; exit 0; }
before=$(git rev-parse HEAD)
git fetch -q "$REMOTE" main 2>/dev/null || { echo "update_code: remote unreachable, skipped (at $(git rev-parse --short HEAD))"; exit 0; }
new=$(git rev-parse FETCH_HEAD)
[ "$new" != "$before" ] || { echo "update_code: up to date at $(git rev-parse --short HEAD)"; exit 0; }
if git merge-base --is-ancestor "$new" "$before"; then echo "update_code: this checkout is ahead of the remote, skipped (at $(git rev-parse --short HEAD))"; exit 0; fi
git merge --ff-only -q "$new" 2>/dev/null || { echo "update_code: not a fast-forward, skipped (at $(git rev-parse --short HEAD))"; exit 0; }
if ! sh -c "$SMOKE" >/dev/null 2>&1; then
  git reset -q --hard "$before"
  echo "update_code: the new code did not import, rolled back to $(git rev-parse --short HEAD)"
  exit 0
fi
echo "update_code: updated $(echo $before | cut -c1-7) -> $(git rev-parse --short HEAD)"
