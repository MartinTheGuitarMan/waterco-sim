#!/bin/sh
# Build the public dashboard into site/ from the reports branch on GitHub plus the public company files here. Publishes nothing.
set -eu
cd "$(dirname "$0")/.."
git fetch -q origin reports
tmp=$(mktemp -d)
git archive origin/reports | tar -x -C "$tmp"
.venv/bin/python -m wpc.dashboard --reports "$tmp" --repo . --out site
rm -rf "$tmp"
