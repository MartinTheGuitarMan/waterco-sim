# The night run on the night host: engineering status (2026-12-21)

TLDR: Closing the last items about the night host (services, cost cap, Grafana datasource, reports push), because they are done; nothing is open here.

1. ~~Same night window as Skylink.~~ Resolved 2026-12-20: Skylink is completed and paused; the night run has the window (`decisions/2026-12-20-night-window-acceptance.md`: starts 23:30, retries hourly until 07:00).
2. ~~Mini launchd service.~~ Done 2026-12-21: InfluxDB and the night launcher run as boot-time system daemons on the night host (`se.waterco.influxdb`, `se.waterco.night`, 23:30), installed with the owner's OK; the old login agents sit beside them as `.off-2026-12-20`. Checked 2026-12-21: both loaded, InfluxDB healthy.
3. ~~Cloud cost.~~ Decided 2026-12-20: 20 USD a month, hard stop (`decisions/2026-12-20-cost-cap-and-data-licence.md`); the spend counter is built.
4. ~~Grafana datasource.~~ Done 2026-12-21: the provisioned datasource `WaterCo InfluxDB` (uid `waterco-influx`) works. The admin login never took the earlier reset (the reset ran against the wrong paths); it was reset again against the live database, and the default bucket was changed from `sim` (the old study data) to `company` (the historian). A query through Grafana returned the historian's points. The login is in `~/waterco-data/grafana-login` on the night host.
5. ~~Reports push.~~ Done 2026-12-21: the deploy key and the switch file are in place; the first push worked (`decisions/2026-12-21-reports-branch-acceptance.md`).
