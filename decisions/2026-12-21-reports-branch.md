# 2026-12-21 — The night run pushes its reports to a `reports` branch

Decided by: owner.

**Why:** the night launcher writes the shift report, grapevine, KPI table and status copy on the night host and pushes nothing. The
consultancy (chat) reads the repo before meetings and coffee-machine chats, and cannot reach the night host. The repo is the company's
memory, so the reports belong in it.

**What:**
- After a successful night, the night run commits that week's **reports only** (shift report, grapevine, KPI table, tier 1–2 minutes,
  status copy, inbox items it raises) to a branch named `reports` and pushes it, every morning.
- **Not pushed:** historian data, raw series, anything under the data directory, logs with paths, secrets. Locked study seeds and
  anything derived from them never leave the night host.
- The push uses its own commits on `reports` only; it never touches `main` or other branches. `main` stays human- and Code-merged.
- If the push fails (no network, auth), the night still counts as done; the next morning pushes the backlog. The morning report says
  whether the push worked.
- Clean-room and public rules apply: generic, invented, no personal paths or names.

**Open for the owner (unchanged):** the launchd services on the night host (InfluxDB, the night launcher) and the Grafana datasource,
see `inbox/2026-12-20-night-window-and-mini-install.md`. Without them the night run does not start by itself.
