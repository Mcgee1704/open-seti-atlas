"""Export a derived, normalized six-pointing cutout around the strongest in-band C target event."""

import argparse, gzip, json
from pathlib import Path
import numpy as np
from search import MID
from recurrence import load, series, csv_events

if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--root", type=Path, required=True)
    a.add_argument("--dir", type=Path, required=True)
    o = a.parse_args()
    events = csv_events(o.dir / "events.csv")
    e = max(
        (
            r
            for r in events
            if r["band"] == "Ci" and r["method"] == "shape" and r["role"] == "ON"
        ),
        key=lambda r: r["score"],
    )
    obs = load("Ci", e["window_id"], o.root, None)
    a, center, h = obs[e["scan"]]
    df = e["df_hz"]
    dt = e["dt_s"]
    ref = (
        center
        + (
            e["offset_bin_at_scan_midpoint"] * df
            + e["rate_hz_s"]
            * (e["start_row"] + e["duration_rows"] / 2 - len(a) / 2)
            * dt
        )
        / 1e6
    )
    result = dict(
        selection=e,
        frequency_mhz=ref,
        unit="log-power robust row scale, temporal median removed, rounded to 0.01",
        scans={},
    )
    for s, (arr, c, head) in obs.items():
        channels = np.arange(
            MID + round((ref - c) * 1e6 / df) - 64,
            MID + round((ref - c) * 1e6 / df) + 65,
        )
        if channels.min() < 0 or channels.max() >= arr.shape[-1]:
            raise ValueError(s)
        freq = (c - ref) * 1e6 + (channels - MID) * df
        ix = np.argsort(freq)
        vals = series(arr)[:, channels[ix]]
        result["scans"][s] = dict(
            role="ON" if int(s) % 2 else "OFF",
            tstart_mjd=head["tstart"],
            dt_s=dt,
            relative_hz=freq[ix].tolist(),
            normalized_power=np.round(vals.astype("f8"), 2).tolist(),
        )
    with (o.dir / "waterfall.json.gz").open("wb") as f:
        f.write(
            gzip.compress(
                json.dumps(result, separators=(",", ":"), allow_nan=False).encode(),
                mtime=0,
            )
        )
