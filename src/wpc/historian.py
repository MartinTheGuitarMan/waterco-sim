"""Write sim points as InfluxDB line protocol. The writer is injected, so tests need no server."""
import json
import urllib.request
from datetime import timezone

import numpy as np


def lines(res, lo_h, hi_h):
    """Line-protocol lines for the sim hours [lo_h, hi_h): one line per asset and time, all its tags as fields."""
    base = int(res.start.replace(tzinfo=timezone.utc).timestamp())
    t = np.array(res.t)
    idx = np.where((t >= lo_h) & (t < hi_h))[0]
    by = {}
    for (asset, tag), v in res.series.items():
        by.setdefault(asset, {})[tag] = np.array(v)
    for asset, tags in by.items():
        meas, tagkv = ("plant", f"site={asset}") if asset == res.site else ("asset", f"asset_id={asset}")
        for i in idx[t[idx] < res.gone.get(asset, np.inf)]:   # what is not there sends nothing
            fields = ",".join(f"{k}={tags[k][i]:.6g}" for k in sorted(tags))
            yield f"{meas},{tagkv} {fields} {base + int(round(t[i] * 3600))}", len(tags)


def write_week(res, week, writer, batch=5000):
    """Send one sim week through writer(list_of_lines). Returns the number of values written."""
    buf, total = [], 0
    for line, n in lines(res, 168.0 * week, 168.0 * (week + 1)):
        buf.append(line)
        total += n
        if len(buf) >= batch:
            writer(buf)
            buf = []
    if buf:
        writer(buf)
    return total


def influx_writer(creds, url="http://127.0.0.1:8086"):
    def write(batch):
        req = urllib.request.Request(f"{url}/api/v2/write?org={creds['org']}&bucket={creds['bucket']}&precision=s",
                                     data="\n".join(batch).encode(), method="POST",
                                     headers={"Authorization": "Token " + creds["token"], "Content-Type": "text/plain"})
        urllib.request.urlopen(req, timeout=300).read()
    return write
