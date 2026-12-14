"""Rank blc26 crossings against other pointings and local median-line controls."""

import csv
import numpy as np
import observe
from observe import OUT as HERE, load_scan, read, write, table, recurrence, LIMIT
from search import MID

observe.manifest = read(HERE / "samples.json")
events = recurrence.csv_events(HERE / "events.csv")
tests = list(csv.DictReader((HERE / "recurrence.csv").open()))
leads, controls = [], []
for event in events:
    if event["role"] != "ON" or not event["exceeds"]:
        continue
    key, scan = event["window_id"], event["scan"]
    subset = [r for r in tests if r["window_id"] == key and r["source_scan"] == scan]
    f = float(subset[0]["anchor_mhz"])
    identifier = f"GBT-61027-blc26-{scan}-{key}"
    ranks = []
    for sc, (data, center, header) in load_scan("C26", key, None, None).items():
        origin = round(MID + (f - center) / header["foff"])
        indices = origin + np.arange(-480, 481, 12)[:, None] + np.arange(-2, 3)
        # Read adjacent origins from the same raw block for off-centre anchors.
        if indices.min() < 0 or indices.max() >= data.shape[1]:
            block, offset = map(int, key.split("-b")[1].split("-f"))
            choices = observe.survey.CENTERS
            cube = np.load(observe.CACHE / f"{sc}-{block}.npy", mmap_mode="r")
            profile = []
            for group in indices:
                c = min(choices, key=lambda x: abs(x - (offset + group[2] - MID)))
                loc = group + offset - c
                if loc.min() >= 0 and loc.max() < data.shape[1]:
                    profile.append(
                        np.median(cube[choices.index(c)][:, loc], axis=0).max()
                    )
                else:
                    profile.append(np.nan)
            profile = np.array(profile)
        else:
            profile = np.median(data, axis=0)[indices].max(axis=1)
        n = int(np.isfinite(profile).sum())
        rank = int((profile >= profile[40]).sum())
        if int(sc) % 2 == 0 and n == 81 and rank <= 4:
            ranks.append(sc)
        controls.append(
            dict(
                candidate_id=identifier,
                scan=sc,
                rank=rank,
                available=n,
                median_peak=float(profile[40]),
            )
        )
    row = dict(
        candidate_id=identifier,
        window_id=key,
        scan=scan,
        anchor_mhz=f,
        rate_hz_s=event["rate_hz_s"],
        duration_s=event["duration_rows"] * event["dt_s"],
        score=event["score"],
        reference_lines=len(ranks),
    )
    for mode, name in [
        ("fixed_event_midpoint", "fixed"),
        ("continuous_drift", "drift"),
    ]:
        for role in ["ON", "OFF"]:
            scores = [
                float(r["score"])
                for r in subset
                if r["test_scan"] != scan
                and r["hypothesis"] == mode
                and r["role"] == role
                and r["score"]
            ]
            row[f"{name}_{role}_covered"] = len(scores)
            row[f"{name}_{role}_above"] = sum(x > LIMIT for x in scores)
            row[f"{name}_{role}_max"] = max(scores, default=None)
    row["eligible"] = (
        row["fixed_OFF_covered"] == 3 and not row["fixed_OFF_above"] and len(ranks) < 2
    )
    leads.append(row)
leads.sort(
    key=lambda r: (
        r["eligible"],
        r["eligible"] and r["fixed_ON_above"] > 0,
        r["score"],
    ),
    reverse=True,
)
table(HERE / "leads.csv", leads)
table(HERE / "median-lines.csv", controls)
write(HERE / "selection.json", leads[0])
