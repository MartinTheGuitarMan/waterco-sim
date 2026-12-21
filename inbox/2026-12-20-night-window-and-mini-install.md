# The night run on the night host: engineering status (2026-12-21)

TLDR: Closing the open items about the night host's services and the cost cap, because they are done or decided; the Grafana datasource is the one item still open, and it is engineering's to do.

1. ~~Same night window as Skylink.~~ Resolved 2026-12-20: Skylink is completed and paused; the night run has the window (`decisions/2026-12-20-night-window-acceptance.md`: starts 23:30, retries hourly until 07:00).
2. ~~Mini launchd service.~~ Done 2026-12-21: InfluxDB and the night launcher run as boot-time system daemons on the night host (`se.waterco.influxdb`, `se.waterco.night`, 23:30), installed with the owner's OK; the old login agents sit beside them as `.off-2026-12-20`. Checked 2026-12-21: both loaded, InfluxDB healthy.
3. ~~Cloud cost.~~ Decided 2026-12-20: 20 USD a month, hard stop (`decisions/2026-12-20-cost-cap-and-data-licence.md`); the spend counter is built.
4. **Still open (engineering): a WaterCo datasource in Grafana on the night host.** The owner's OK stands; no datasource exists yet and the admin login there is still rejected, so it waits for a working login.
5. **Still open (the owner, a credential): the reports push.** Code is on the night host and off; it starts when `~/waterco-data/reports-push.on` and `~/waterco-data/reports-remote` exist (`decisions/2026-12-21-reports-branch-acceptance.md`).
