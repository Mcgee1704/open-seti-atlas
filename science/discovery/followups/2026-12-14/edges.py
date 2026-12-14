"""Profile the slope of boundary events around the fixed original event midpoint."""

import csv
import numpy as np
import observe
from observe import OUT, read, table, load_scan
from recurrence import forced, series
from search import MID

observe.manifest = read(OUT / "samples.json")
records = []
with (OUT / "leads.csv").open() as fp:
    for event in csv.DictReader(fp):
        if abs(float(event["rate_hz_s"])) != 2:
            continue
        scans = load_scan("C26", event["window_id"], None, None)
        for scan, (data, f, h) in scans.items():
            z = series(data)
            df = h["foff"] * 1e6
            dt = h["tsamp"]
            origin = MID + (float(event["anchor_mhz"]) - f) * 1e6 / df
            length = round(float(event["duration_s"]) / dt)
            for rate in np.arange(-80, 81) / 20:
                fit = forced(z, origin, rate, length, dt, df, True, False)
                if fit:
                    records.append(
                        dict(
                            candidate_id=event["candidate_id"],
                            source_scan=event["scan"],
                            test_scan=scan,
                            rate_hz_s=rate,
                            **fit,
                        )
                    )
if records:
    table(OUT / "edges.csv", records)
