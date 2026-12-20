#!/bin/sh
# One night of WaterCo on the night host (one sim work week). Started by launchd at 22:00; safe to run by hand.
# Outputs and state go to ~/waterco-data/company, the historian credentials are read from ~/waterco-data/creds-company.
cd "$(dirname "$0")/.." || exit 1
export PATH=/opt/homebrew/bin:$PATH
OUT=${WATERCO_OUT:-$HOME/waterco-data/company}
exec nice -n 15 .venv/bin/python -m wpc.nightrun --root . --out "$OUT" --creds "$HOME/waterco-data/creds-company" >> "$HOME/waterco-data/night.log" 2>&1
