"""Audit both selected time windows and their direct power support."""

import numpy as np
import observe
from observe import OUT, read, write, table, load_scan, recurrence
from search import MID

observe.manifest = read(OUT / "samples.json")
key = "C26-b20-f48128"
scans = load_scan("C26", key, None, None)
fits = [
    e
    for e in recurrence.csv_events(OUT / "events.csv")
    if e["window_id"] == key and e["exceeds"]
]
assert len(fits) == 2
origin = 7255.237402922345
images = {}
support = []
for scan, (power, f, h) in scans.items():
    center = round(MID + (origin - f) * 1e6 / (h["foff"] * 1e6))
    bins = np.arange(center + 36, center - 37, -1)
    hz = (f + (bins - MID) * h["foff"] - origin) * 1e6
    dt = h["tsamp"]
    images[scan] = recurrence.series(power)[:, bins].round(5).tolist()
    for e in fits:
        z = recurrence.series(power)
        for t in range(e["start_row"], e["start_row"] + e["duration_rows"]):
            slope = e["rate_hz_s"]
            x = (
                MID
                + e["offset_bin_at_scan_midpoint"]
                + slope * (t - (len(z) - 1) / 2) * dt / e["df_hz"]
            )
            j = round(x) + np.arange(-7, 8)
            sub = (np.arange(9) + 0.5) / 9 - 0.5
            w = np.mean(
                np.sinc(j[:, None] - x - slope * dt / e["df_hz"] * sub) ** 2, axis=1
            )
            w /= np.linalg.norm(w)
            support.append(
                dict(
                    source_scan=e["scan"],
                    test_scan=scan,
                    row=t,
                    offset_hz=(f - origin) * 1e6 + (x - MID) * e["df_hz"],
                    weighted_residual=float(z[t, j] @ w),
                    raw_peak=float(power[t, j].max()),
                )
            )
table(OUT / "pair-support.csv", support)
write(
    OUT / "pair-profile.json",
    dict(dt_s=dt, offset_hz=hz.tolist(), residual=images, fits=fits),
)
for e in fits:
    v = np.array(
        [
            r["weighted_residual"]
            for r in support
            if r["test_scan"] == r["source_scan"] == e["scan"]
        ]
    )
    print(e["scan"], v.round(3), v.sum() / np.sqrt(len(v)), e["score"])
    assert abs(v.sum() / np.sqrt(len(v)) - e["score"]) < 1e-4
