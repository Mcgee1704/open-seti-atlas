"""Exploratory frequency controls, rotating complete 32-window groups independently by scan."""

from itertools import combinations
import numpy as np
from observe import HERE, read, write
from recurrence import csv_events

rng = np.random.default_rng(20261214)
replicates = 20000
totals = np.zeros((replicates, 3, 2), dtype=np.int32)
actual = np.zeros((3, 2), dtype=np.int32)
classes = ["two_targets", "mixed", "two_references"]
for base in [
    HERE,
    HERE / "extension",
    HERE / "next",
    HERE / "next/remainder",
    HERE / "third",
]:
    meta = read(base / "samples.json")
    groups = {}
    for e in csv_events(base / "events.csv"):
        if not e["exceeds"]:
            continue
        scan = e["scan"]
        b, c = map(int, e["window_id"].split("-b")[1].split("-f"))
        n = meta[scan]["header"]["shape"][0]
        offset = (
            e["offset_bin_at_scan_midpoint"]
            + e["rate_hz_s"]
            * (e["start_row"] + e["duration_rows"] / 2 - n / 2)
            * e["dt_s"]
            / e["df_hz"]
        )
        groups.setdefault(b, []).append(
            (int(scan) - 45, (c // 1024) % 32, offset, e["rate_hz_s"])
        )
    for b, events in groups.items():
        shifts = rng.integers(0, 32, (6, replicates))
        for a, beta in combinations(events, 2):
            s, i, x, v = a
            t, j, y, w = beta
            if s == t or abs(x - y) > 1:
                continue
            category = s % 2 + t % 2
            match = (i + shifts[s] - j - shifts[t]) % 32 == 0
            totals[:, category, 0] += match
            similar = abs(v - w) <= 0.1000001
            if similar:
                totals[:, category, 1] += match
            if i == j:
                actual[category, 0] += 1
                actual[category, 1] += int(similar)
out = []
for k, label in enumerate(classes):
    for col, test in enumerate(["frequency", "frequency_and_slope"]):
        scores = totals[:, k, col]
        out.append(
            dict(
                pair_type=label,
                criterion=test,
                observed=int(actual[k, col]),
                surrogate_mean=float(scores.mean()),
                surrogates_with_any=int((scores > 0).sum()),
                trials=replicates,
            )
        )
write(HERE / "rotations.json", out)
