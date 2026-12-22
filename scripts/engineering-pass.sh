#!/bin/sh
# One engineering pass on the day host (docs/engineering-pass.md), started once a day by launchd; safe to run by hand.
#   scripts/engineering-pass.sh          run a pass if there is work
#   scripts/engineering-pass.sh --look   only say what it would do
#   scripts/engineering-pass.sh --check  also check that Claude answers, then stop
# Rules decide whether there is work; Claude starts only if there is. It works in a worktree of its own, never in this checkout.
set -eu
export PATH=$HOME/.local/bin:/opt/homebrew/bin:/usr/bin:/bin:$PATH
# the main checkout, also when this file runs from the pass's own worktree (launchd runs that copy: merged code only)
ROOT=$(cd "$(git -C "$(dirname "$0")" rev-parse --path-format=absolute --git-common-dir)/.." && pwd)
WT=$ROOT/.claude/worktrees/engineering-pass
LOCK=$ROOT/.git/engineering-pass.lock
cd "$ROOT"
echo "== $(date '+%F %H:%M') engineering pass"
if ! mkdir "$LOCK" 2>/dev/null; then
  if kill -0 "$(cat "$LOCK/pid" 2>/dev/null || echo 0)" 2>/dev/null; then echo "another pass is running"; exit 0; fi
  echo "removing the lock of a pass that died"
fi
echo $$ > "$LOCK/pid"; trap 'rm -f "$LOCK/pid"; rmdir "$LOCK"' EXIT
git fetch -q --prune origin || { echo "GitHub not reachable, nothing done"; exit 0; }

[ -d "$WT" ] || git worktree add -q --detach "$WT" origin/main
cd "$WT"
if [ -n "$(git status --porcelain)" ]; then echo "the pass's worktree has unfinished work, stopping: look at $WT"
  osascript -e 'display notification "The engineering pass left unfinished work and will not start." with title "WaterCo"' 2>/dev/null || true
  exit 1
fi
git checkout -q --detach origin/main
uv sync -q --frozen

NEXT=$(.venv/bin/python -m wpc.pickup next)
ITEM=$(printf '%s' "$NEXT" | .venv/bin/python -c 'import json,sys; i=json.load(sys.stdin)["item"]; print(i["name"] if i else "")')
OWNER=$(gh repo view --json owner --jq .owner.login)
# pull requests of ours where the owner said something after the last commit (a pass itself never comments)
ASKED=
for n in $(gh pr list --state open --limit 100 --json number,headRefName,isCrossRepository \
    --jq '.[] | select((.isCrossRepository | not) and (.headRefName | startswith("eng/"))) | .number' || echo failed); do
  [ "$n" != failed ] || { echo "cannot list the pull requests, stopping"; exit 1; }
  hit=$(gh pr view "$n" --json comments,reviews,commits --jq "(.commits | last | .committedDate) as \$last
    | [(.comments[] | select(.author.login == \"$OWNER\") | .createdAt), (.reviews[] | select(.author.login == \"$OWNER\") | .submittedAt)]
    | any(. > \$last)") || { echo "cannot read pull request $n, stopping"; exit 1; }
  [ "$hit" != true ] || ASKED="$ASKED$n "
done
echo "$NEXT"
echo "item: ${ITEM:-none}; pull requests with new comments from the owner: ${ASKED:-none}"
case "${1:-}" in
  --look) exit 0 ;;
  --check) claude -p "Reply with the single word ready." --model haiku; exit 0 ;;
esac
[ -n "$ITEM$ASKED" ] || { echo "nothing to do, Claude not started"; exit 0; }

claude -p "You are the engineering department of the WaterCo sim, on an unattended pass. Work only in this worktree. Read CLAUDE.md and docs/engineering-pass.md and follow the pass exactly, once.
Pull requests with new comments from the owner: ${ASKED:-none}. Next item: ${ITEM:-none}. Do the pull requests first; take the item only if there were none.
The owner gave a standing OK to push eng/* branches and open pull requests (decisions/2026-12-22-engineering-standing-ok.md), only after wpc.pickup guard passes and a local sensitive-text scan of the outgoing commits is clean. Never push anything else, never merge, never comment on a pull request.
Nobody can answer you. If you must stop, leave the worktree clean, and add one line saying what you need to needs_martin in $ROOT/status.json (never commit that file). End with a report of at most eight lines." \
  --model sonnet --permission-mode auto
