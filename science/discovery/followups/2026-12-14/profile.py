"""Plot the strongest initial track at fixed receiver frequencies across all pointings."""

import numpy as np
from observe import HERE, read, write, load_scan, recurrence
import observe
from search import MID

observe.manifest = read(HERE / "samples.json")
lead = read(HERE / "selection.json")
scans = load_scan("C26", lead["window_id"], None, None)
fit = next(
    e
    for e in recurrence.csv_events(HERE / "events.csv")
    if e["scan"] == lead["scan"] and e["window_id"] == lead["window_id"]
)
images = {}
for scan, (power, f, h) in scans.items():
    center = round(MID + (lead["anchor_mhz"] - f) / h["foff"])
    bins = np.arange(center + 60, center - 61, -1)
    hz = (f + (bins - MID) * h["foff"] - lead["anchor_mhz"]) * 1e6
    dt = h["tsamp"]
    images[scan] = recurrence.series(power)[:, bins].round(4).tolist()
write(
    HERE / "profile.json",
    dict(
        candidate=lead,
        dt_s=dt,
        offset_hz=hz.tolist(),
        start_row=fit["start_row"],
        duration_rows=fit["duration_rows"],
        residual=images,
    ),
)
