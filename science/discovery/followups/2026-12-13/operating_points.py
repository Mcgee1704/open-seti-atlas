"""Secondary paired comparison at exactly matched empirical reference-exceedance counts."""

import argparse, csv, math
from collections import defaultdict
from pathlib import Path
import numpy as np
from search import write
from recurrence import csv_events
from summarize import table


def compare(events, trials):
    counts = []
    details = {}
    samples = list(csv.DictReader(trials.open()))
    for band in ("Ci", "Xi", "C", "X"):
        sub = [r for r in events if r["band"] == band]
        scans = sorted({r["scan"] for r in sub})
        methods = ["baseline", "expanded", "shape"]
        details[band] = {}
        for mode, cal, test in [
            ("posthoc_equal_6_of_128", scans[3::2], scans[3::2]),
            ("rotate_middle_OFF", scans[3:4], [scans[1], scans[5]]),
        ]:
            stats = {}
            flags = defaultdict(dict)
            for m in methods:
                vals = sorted(
                    r["score"] for r in sub if r["method"] == m and r["scan"] in cal
                )
                threshold = vals[math.ceil(0.95 * len(vals)) - 1]
                n = sum(v > threshold for v in vals)
                stats[m] = dict(
                    threshold=threshold,
                    cal=n,
                    cal_n=len(vals),
                    test=sum(
                        r["score"] > threshold
                        for r in sub
                        if r["method"] == m and r["scan"] in test
                    ),
                    test_n=sum(r["method"] == m and r["scan"] in test for r in sub),
                )
                for r in samples:
                    if r["band"] == band and r["method"] == m:
                        flags[
                            r["injected_duration"],
                            r["injected_amplitude"],
                            r["window_id"],
                        ][m] = (
                            r["localizes"] == "True" and float(r["score"]) > threshold
                        )
            details[band][mode] = stats
            for d, amp in sorted(
                {(d, a) for d, a, k in flags}, key=lambda x: tuple(map(int, x))
            ):
                selected = [
                    (k, v) for (dur, am, k), v in flags.items() if (dur, am) == (d, amp)
                ]
                blocks = sorted({k.split("-")[1] for k, v in selected})
                for m in methods:
                    gains = np.array(
                        [
                            np.mean(
                                [
                                    int(v[m]) - int(v["baseline"])
                                    for k, v in selected
                                    if k.split("-")[1] == block
                                ]
                            )
                            for block in blocks
                        ]
                    )
                    rng = np.random.default_rng(353501)
                    boot = gains[
                        rng.integers(0, len(blocks), size=(10000, len(blocks)))
                    ].mean(axis=1)
                    lo, hi = np.percentile(boot, [2.5, 97.5])
                    counts.append(
                        dict(
                            band=band,
                            mode=mode,
                            duration_rows=int(d),
                            amplitude=int(amp),
                            method=m,
                            recovered=sum(v[m] for k, v in selected),
                            total=len(selected),
                            gain_fraction=float(np.mean(gains)),
                            paired_block_bootstrap95_lo=lo,
                            paired_block_bootstrap95_hi=hi,
                            blocks=len(blocks),
                            only_method=sum(
                                v[m] and not v["baseline"] for _, v in selected
                            ),
                            only_baseline=sum(
                                v["baseline"] and not v[m] for _, v in selected
                            ),
                        )
                    )
    return details, counts


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--dir", type=Path, required=True)
    o = a.parse_args()
    d = o.dir
    details, counts = compare(csv_events(d / "events.csv"), d / "injections.csv")
    write(d / "operating-points.json", details)
    table(d / "operating-points.csv", counts)
