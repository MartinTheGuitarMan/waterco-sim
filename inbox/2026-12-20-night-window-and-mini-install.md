# Waiting for the owner: the night run meets Skylink's night

1. ~~Same night window as Skylink.~~ Resolved 2026-12-20: Skylink is completed and paused (the owner: "For now. Pause Skylink. It's actually completed..."); its Mini jobs were already off, so the 22:00 to 07:00 window is free. Night run only (the owner: "Night run only, go on with step 2").
2. **Mini launchd service.** InfluxDB 2.10.1 is running on the night host by hand (127.0.0.1 only, data in `~/waterco-data`), so it stops at a reboot. A launchd service for it, and for the night launcher later, changes that machine and needs the owner's OK. Grafana there (13.1.3, already running for other work) has no WaterCo datasource yet; adding one needs the owner's OK too.
3. **Cloud cost.** The on-call model escalates to Sonnet and Opus; set a monthly cap before the first run.
