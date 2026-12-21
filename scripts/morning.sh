#!/bin/sh
# Morning coffee: copy the night host's company outputs to runs/company here and show the newest shift report.
# Read-only on the night host. NIGHT_HOST is the ssh name (environment or .env), as in night-sync.sh.
set -eu
cd "$(dirname "$0")/.."
[ -n "${NIGHT_HOST:-}" ] || NIGHT_HOST=$(sed -n 's/^NIGHT_HOST=//p' .env ../skylink-station/.env 2>/dev/null | tail -1)
HOST=${NIGHT_HOST:?set NIGHT_HOST}
mkdir -p runs/company
rsync -a --exclude lock --exclude '.tmp-*' "$HOST:waterco-data/company/" runs/company/
# write any sim incidents from the night into JOURNAL.md and the chronicle (once each)
.venv/bin/python -m wpc.incidents apply --root . --from runs/company/incidents.jsonl
latest=$(ls -t runs/company/reports/weekly/*.md | head -1)
echo "== $latest"; cat "$latest"
echo; echo "== reports push:"; cat runs/company/reports-push.json 2>/dev/null || echo "(no push result yet)"
echo; echo "== site push:"; cat runs/company/site-push.json 2>/dev/null || echo "(no site push result yet)"
echo; echo "== inbox:"; ls runs/company/inbox/*.md 2>/dev/null || echo "(nothing waiting)"
# keep the README status block in step with the night host (only the text between its markers changes)
week=$(python3 -c "import json; print(json.load(open('runs/company/state.json'))['week'])")
.venv/bin/python -c "from wpc import status; status.update_readme('.', $week)"
echo; echo "README status block updated to sim week $week (review with git diff README.md)"
