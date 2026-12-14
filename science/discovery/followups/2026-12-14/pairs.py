"""Exploratory peak coincidences among all six pointings; swaps preserve each whole scan."""

import csv
from collections import defaultdict
from itertools import combinations
from observe import HERE, read, write, table

directories = [
    HERE,
    HERE / "extension",
    HERE / "next",
    HERE / "third",
    HERE / "next/remainder",
]
groups = defaultdict(list)
windows = set()
for directory in directories:
    if not (directory / "selection.json").exists():
        continue
    meta = read(directory / "samples.json")
    with (directory / "events.csv").open() as fp:
        for e in csv.DictReader(fp):
            window = e["window_id"]
            scan = e["scan"]
            windows.add(window)
            if e["exceeds"] != "True":
                continue
            n = meta[scan]["header"]["shape"][0]
            slope = float(e["rate_hz_s"])
            df = float(e["df_hz"])
            dt = float(e["dt_s"])
            delta = (
                float(e["offset_bin_at_scan_midpoint"]) * df
                + slope
                * (int(e["start_row"]) + int(e["duration_rows"]) / 2 - n / 2)
                * dt
            )
            groups[window].append(
                (scan, delta, slope, float(e["center_mhz"]) + delta / 1e6, abs(df))
            )
pairs = []
for window, events in groups.items():
    for a, b in combinations(events, 2):
        pairs.append(
            dict(
                window_id=window,
                scan_a=a[0],
                scan_b=b[0],
                mhz_a=a[3],
                mhz_b=b[3],
                slope_a=a[2],
                slope_b=b[2],
                separation_hz=abs(a[1] - b[1]),
                within_bin=abs(a[1] - b[1]) <= a[4],
                similar_slope=abs(a[2] - b[2]) <= 0.1000001,
            )
        )
table(HERE / "pairs.csv", sorted(pairs, key=lambda p: p["separation_hz"]))
scans = [f"{i:04d}" for i in range(45, 51)]
hits = [p for p in pairs if p["within_bin"] and p["similar_slope"]]
allocations = []
for targets in combinations(scans, 3):
    allocations.append(
        dict(
            targets=targets,
            pairs=sum(p["scan_a"] in targets and p["scan_b"] in targets for p in hits),
        )
    )
write(
    HERE / "pairs.json",
    dict(
        windows=len(windows),
        comparisons=len(pairs),
        frequency_only=sum(p["within_bin"] for p in pairs),
        hits=hits,
        allocations=allocations,
    ),
)
