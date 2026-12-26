"""Historian check (step 3): load a simulated stretch into InfluxDB 2.x and test long-range queries.

Run on the night host:  .venv/bin/python scripts/historian_check.py load CREDS_FILE [DAYS]
                        .venv/bin/python scripts/historian_check.py recount CREDS_FILE
Credentials stay in the file (mode 600) outside the repo. Acceptance: decisions/2026-12-20-historian-acceptance.md.
"""
import csv
import io
import json
import socket
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone

import numpy as np

from wpc import world

URL = "http://127.0.0.1:8086"
STATE = "historian-check.state.json"


def creds(path):
    return dict(l.strip().split("=", 1) for l in open(path) if "=" in l)


def post(path, body, c, ctype="text/plain"):
    req = urllib.request.Request(URL + path, data=body.encode(), method="POST",
                                 headers={"Authorization": "Token " + c["token"], "Content-Type": ctype,
                                          "Accept": "application/csv"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read().decode()


def flux(q, c):
    t0 = time.time()
    out = post(f"/api/v2/query?org={c['org']}", json.dumps({"query": q, "type": "flux"}), c, "application/json")
    rows = [r for r in csv.reader(io.StringIO(out)) if r and not r[0].startswith("#")]
    head = rows[0]
    return head, [r for r in rows[1:] if r and r[0] != "" or len(r) > 3 and r != head], time.time() - t0


def values(head, rows, col="_value"):
    i, j = head.index(col), head.index("_time")
    return {r[j]: float(r[i]) for r in rows if len(r) > i and r[i] not in ("", col) and r[j] != "_time"}


def load(c, days):
    start = datetime(2027, 1, 4, tzinfo=timezone.utc)
    res = world.run(seed=7, start=start.replace(tzinfo=None), hours=24 * days, step_min=5)
    t = np.array(res.t)
    by = {}
    for (asset, tag), v in res.series.items():
        by.setdefault(asset, {})[tag] = np.array(v)
    base = int(start.timestamp())
    total, batch, t0 = 0, [], time.time()
    for asset, tags in by.items():
        meas, tagkv = ("plant", f"site={asset}") if asset == res.site else ("asset", f"asset_id={asset}")
        for i in range(len(t)):
            fields = ",".join(f"{k}={tags[k][i]:.6g}" for k in sorted(tags))
            batch.append(f"{meas},{tagkv} {fields} {base + int(round(t[i] * 3600))}")
            total += len(tags)
            if len(batch) >= 5000:
                post(f"/api/v2/write?org={c['org']}&bucket={c['bucket']}&precision=s", "\n".join(batch), c)
                batch = []
    if batch:
        post(f"/api/v2/write?org={c['org']}&bucket={c['bucket']}&precision=s", "\n".join(batch), c)
    return res, by, total, time.time() - t0, base


def count(c):
    q = f'from(bucket:"{c["bucket"]}") |> range(start: 0, stop: 2100-01-01T00:00:00Z) |> group() |> count()'
    head, rows, dt = flux(q, c)
    return int(float(rows[0][head.index("_value")])), dt


def hourly_sim(a):
    return a.reshape(-1, 12).mean(axis=1)


def trend(c, measurement, tagfilter, field, base, days):
    q = (f'from(bucket:"{c["bucket"]}") |> range(start: {base}, stop: {base + days * 86400}) '
         f'|> filter(fn:(r)=> r._measurement=="{measurement}" and r._field=="{field}"{tagfilter}) '
         f'|> aggregateWindow(every: 1h, fn: mean, createEmpty: false, timeSrc: "_start") |> keep(columns:["_time","_value"])')
    head, rows, dt = flux(q, c)
    return [float(r[head.index("_value")]) for r in rows if len(r) > 3 and r[head.index("_value")] not in ("", "_value")], dt


def rel_err(got, want):
    n = min(len(got), len(want))
    return float(np.max(np.abs(np.array(got[:n]) - want[:n]) / np.maximum(np.abs(want[:n]), 1e-9))), len(got), len(want)


def main():
    mode, cpath = sys.argv[1], sys.argv[2]
    c = creds(cpath)
    if mode == "recount":
        n, dt = count(c)
        want = json.load(open(STATE))["points"]
        print(f"5. after restart: stored {n}, written {want} -> {'PASS' if n == want else 'FAIL'} ({dt:.1f}s)")
        return
    days = int(sys.argv[3]) if len(sys.argv) > 3 else 90
    ip = subprocess.run(["ipconfig", "getifaddr", "en0"], capture_output=True, text=True).stdout.strip()
    ok_bind = True
    if ip:
        s = socket.socket(); s.settimeout(3)
        ok_bind = s.connect_ex((ip, 8086)) != 0
        s.close()
    print(f"1. loopback only (LAN address refuses port 8086): {'PASS' if ok_bind else 'FAIL'}")
    res, by, total, dt, base = load(c, days)
    n, qdt = count(c)
    json.dump({"points": total, "base": base, "days": days}, open(STATE, "w"))
    print(f"2. loaded {days} sim days, {total} values in {dt:.0f}s; stored {n} -> {'PASS' if n == total else 'FAIL'}")
    results = []
    for d in (30, 90):
        if d > days:
            continue
        want = hourly_sim(by[res.site]["storage_pct"])[: d * 24]
        got, qt = trend(c, "plant", "", "storage_pct", base, d)
        e, ng, nw = rel_err(got, want)
        print(f"3. storage_pct hourly means, {d} days: {ng}/{nw} windows, max rel error {e:.2e}, query {qt:.2f}s -> "
              f"{'PASS' if ng == nw and e < 1e-3 and qt < 10 else 'FAIL'}")
        results.append((ng == nw, e, qt))
    pump = "WC1-PL-HL-HLP01"
    want = hourly_sim(by[pump]["vib_rms_mm_s"])[: 60 * 24]
    got, qt = trend(c, "asset", f' and r.asset_id=="{pump}"', "vib_rms_mm_s", base, 60)
    e, ng, nw = rel_err(got, want)
    print(f"4. {pump} vibration hourly, 60 days: {ng}/{nw} windows, max rel error {e:.2e}, query {qt:.2f}s -> "
          f"{'PASS' if ng == nw and e < 1e-3 and qt < 10 else 'FAIL'}")
    shifted = np.roll(want, 5)
    e2, _, _ = rel_err(got, shifted)
    print(f"6. planted shifted series is rejected (error {e2:.2e}): {'PASS' if e2 > 1e-3 else 'FAIL'}")


main()
