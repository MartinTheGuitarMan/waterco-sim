# Historian check, step 3 (2026-12-20)

Setup: InfluxDB 2.10.1 OSS on the night host, bound to 127.0.0.1:8086, started by hand (no launchd service yet). 90 sim days, seed 7, 5-minute step, every asset and plant tag. Script: `scripts/historian_check.py`. Criteria set first: `decisions/2026-12-20-historian-acceptance.md`.

| # | Check | Result |
|---|---|---|
| 1 | Answers on loopback only | PASS (the LAN address refuses port 8086) |
| 2 | 90 days load, stored count equals written | PASS: 3,784,320 values written and stored, load took 7 s |
| 3a | `storage_pct` hourly means, 30 days | PASS: 720 of 720 windows, max relative error 7.7e-7, query 0.01 s |
| 3b | the same, 90 days | PASS: 2,160 of 2,160 windows, 7.7e-7, 0.06 s |
| 4 | One pump's vibration, hourly, 60 days | PASS: 1,440 of 1,440 windows, 2.1e-6, query 0.01 s |
| 5 | Same count after restarting the server | PASS: 3,784,320 |
| 6 | A planted shifted series is rejected | PASS (error 37 against a 1e-3 limit) |

Read honestly:
- Long-range queries are not a problem on InfluxDB 2.x at this size. InfluxDB 3 is not needed for this.
- The error in 3 and 4 comes from the six significant digits written to the database, not from the queries. Check 3 meets the 1e-6 set in advance (7.7e-7); the vibration trend in 4 reaches 2.1e-6, which the criteria did not give a number for. The script's own limit was 1e-3.
- A first run failed because the default query range stops at "now" and the simulated year lies in the future; the count query now sets an explicit stop. The data was loaded twice with the same timestamps, so the second load overwrote the first (counts unchanged).
- Size: about 120 MB for 90 days, so a sim year is about 0.5 GB; the night host had 49 GB free.
- Not done: a launchd service (the server will not survive a reboot), a Grafana datasource, retention and downsampling.
