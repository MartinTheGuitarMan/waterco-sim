# 2026-12-20: Historian (step 3), what "done" means (set before the install)

- **Who:** Claude Code; the owner approved the step ("Go with suggested action").
- **Choice:** InfluxDB 2.10.1 OSS, already installed on the night host (empty), not InfluxDB 3 Core, because the handoff's worry is 30+ day trend queries and 2.x is built for them. Grafana 13.1.3 already runs there for other work; this step does not change its configuration. If 2.x fails a check below, InfluxDB 3 with downsampling is the next candidate.
- **Setup rules:** bound to 127.0.0.1 only; credentials and token live in a 600-mode file on the night host, never in the repo; started by hand first, a launchd service only after the checks pass and the owner says so; the sim runs on the night host, not the day host.
- **Acceptance checks (script `scripts/historian_check.py`, results in `reports/historian-check.md`):**
  1. The server answers on 127.0.0.1 and not on the network interface.
  2. 90 sim days (5-minute step, every asset and plant tag) load, and the stored point count equals what the sim wrote.
  3. Hourly means of `storage_pct` over 30 days and over 90 days come back in under 10 seconds each and match the sim's own hourly means within 1e-6 relative.
  4. One pump's vibration trend over 60 days, hourly, under 10 seconds, matching the sim.
  5. After restarting the server, the point count is unchanged.
  6. A planted wrong check (comparing against a shifted series) fails the comparison.
- **Not in this step:** a Grafana datasource or dashboards, a launchd service, the maintenance log, retention and downsampling policy.
