#!/bin/sh
# One night of WaterCo on the night host (one sim work week). Started by launchd at 23:30; safe to run by hand.
# Outputs and state go to ~/waterco-data/company, the historian credentials are read from ~/waterco-data/creds-company.
# If the memory gate skips the night, try again every hour until WATERCO_STOP_HOUR (07:00 local time).
cd "$(dirname "$0")/.." || exit 1
export PATH=/opt/homebrew/bin:$PATH
OUT=${WATERCO_OUT:-$HOME/waterco-data/company}
LOG=${WATERCO_LOG:-$HOME/waterco-data/night.log}
# the night keeps the date it began on, also for a try after midnight; else the next evening would count as "already ran"
export WATERCO_NIGHT=${WATERCO_NIGHT:-$(date +%Y-%m-%d)}
PY=${WATERCO_PY:-"nice -n 15 .venv/bin/python -m wpc.nightrun --root . --out $OUT --creds $HOME/waterco-data/creds-company --night $WATERCO_NIGHT"}
WAIT=${WATERCO_RETRY_SECS:-3600}
STOP=${WATERCO_STOP_HOUR:-7}
# GitHub's main is the single source of truth: bring this checkout up to it first (fast-forward only), then re-read this script.
if [ -z "${WATERCO_UPDATED:-}" ]; then
  before=$(git rev-parse HEAD 2>/dev/null)
  ${WATERCO_UPDATE_CMD:-sh scripts/update_code.sh} >> "$LOG" 2>&1 || true
  export WATERCO_UPDATED=1
  [ "$before" = "$(git rev-parse HEAD 2>/dev/null)" ] || exec sh "$0" "$@"
fi
# still inside the night window: evening (from 12:00) or before the stop hour
inside() { h=${WATERCO_HOUR:-$(date +%-H)}; [ "$h" -ge 12 ] || [ "$h" -lt "$STOP" ]; }
# Publish the reports after a night that ran (never fails the night). Off until the owner creates the switch file.
PUSH=${WATERCO_PUSH_CMD:-".venv/bin/python -m wpc.reportspush --src $OUT --remote \$(cat $HOME/waterco-data/reports-remote) --label night"}
SITE=${WATERCO_SITE_CMD:-".venv/bin/python -m wpc.sitepush --repo . --remote \$(cat $HOME/waterco-data/reports-remote) --out $OUT --label night"}
publish() { case "$1" in *'"ran": true'*) [ -n "${WATERCO_PUSH_CMD:-}" ] || [ -f "$HOME/waterco-data/reports-push.on" ] || return 0
  eval "$PUSH" >> "$LOG" 2>&1 || true
  eval "$SITE" >> "$LOG" 2>&1 || true ;; esac; }
while :; do
  res=$($PY 2>&1); rc=$?
  printf '%s\n' "$res" >> "$LOG"
  publish "$res"
  case "$res" in *'"reason": "free memory '*) ;; *) exit $rc ;; esac
  inside || exit 0
  sleep "$WAIT"
  inside || exit 0
done
