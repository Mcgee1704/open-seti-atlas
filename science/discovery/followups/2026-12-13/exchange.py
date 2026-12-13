"""Enumerate six-pointing label allocations and measure repeatability at the same frequency."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations, product
from pathlib import Path
import numpy as np
from search import MID, write
from recurrence import csv_events, load, series, forced
from summarize import table


def task(args):
    band, key, events, root, wide = args
    obs = load(band, key, root, wide)
    scans = sorted(obs)
    clean = {s: series(a) for s, (a, _, _) in obs.items()}
    out = []
    for e in events:
        s = e["scan"]
        a, fc, h = obs[s]
        rate = e["rate_hz_s"]
        length = e["duration_rows"]
        offs = (
            e["offset_bin_at_scan_midpoint"] * h["foff"] * 1e6
            + rate * (e["start_row"] + length / 2 - len(a) / 2) * h["tsamp"]
        )
        anchor = fc + offs / 1e6
        target = []
        for sc in scans:
            z, c, head = obs[sc]
            origin = MID + (offs if band == "Pc" else (anchor - c) * 1e6) / (
                head["foff"] * 1e6
            )
            f = forced(
                clean[sc],
                origin,
                rate,
                length,
                head["tsamp"],
                head["foff"] * 1e6,
                True,
                False,
            )
            target.append(f["score"])
        out.append(
            dict(
                band=band,
                window_id=key,
                source_scan=s,
                anchor_mhz=anchor,
                rate_hz_s=rate,
                duration_rows=length,
                source_score=e["score"],
                test_scores=dict(zip(scans, target)),
            )
        )
    return out


def allocations(anchors):
    scores = []
    scans = sorted(anchors[0]["test_scores"])
    for on in combinations(scans, 3):
        off = [x for x in scans if x not in on]
        best = None
        for a in anchors:
            if a["source_scan"] not in on:
                continue
            rec = max(
                (v, s)
                for s, v in a["test_scores"].items()
                if s in on and s != a["source_scan"]
            )
            ref = max((v, s) for s, v in a["test_scores"].items() if s in off)
            statistic = min(a["source_score"], rec[0]) - max(0.0, ref[0])
            if best is None or statistic > best["margin"]:
                best = dict(
                    on_scans=list(on),
                    margin=statistic,
                    window_id=a["window_id"],
                    scan=a["source_scan"],
                    other_on_scan=rec[1],
                    other_on_score=rec[0],
                    strongest_off_scan=ref[1],
                    strongest_off_score=ref[0],
                    anchor_mhz=a["anchor_mhz"],
                    rate_hz_s=a["rate_hz_s"],
                    duration_rows=a["duration_rows"],
                    source_score=a["source_score"],
                )
        scores.append(best)
    actual = next(x for x in scores if x["on_scans"] == scans[::2])
    paired = {tuple(x) for x in product(*zip(scans[::2], scans[1::2]))}
    within = [x for x in scores if tuple(x["on_scans"]) in paired]
    return dict(
        observed=actual,
        rank_of_20=sum(x["margin"] >= actual["margin"] for x in scores),
        rank_of_8_paired=sum(x["margin"] >= actual["margin"] for x in within),
        allocations=scores,
    )


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--root", type=Path, required=True)
    a.add_argument("--wide", type=Path)
    a.add_argument("--events", type=Path, required=True)
    a.add_argument("--output", type=Path, required=True)
    a.add_argument("--anchors", type=Path, required=True)
    a.add_argument("--workers", type=int, default=5)
    o = a.parse_args()
    groups = {}
    for e in csv_events(o.events):
        if e["method"] == "shape":
            groups.setdefault((e["band"], e["window_id"]), []).append(e)
    jobs = [(b, k, events, o.root, o.wide) for (b, k), events in groups.items()]
    bands = {}
    with ProcessPoolExecutor(o.workers) as pool:
        for records in pool.map(task, jobs):
            bands.setdefault(records[0]["band"], []).extend(records)
    write(o.output, {b: allocations(v) for b, v in bands.items()})
    table(
        o.anchors,
        [
            {
                **{k: v for k, v in a.items() if k != "test_scores"},
                **{
                    f"pointing_{i + 1}": v
                    for i, v in enumerate(a["test_scores"].values())
                },
            }
            for group in bands.values()
            for a in group
        ],
    )
