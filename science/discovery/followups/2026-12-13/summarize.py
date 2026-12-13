"""Aggregate paired recovery and held-out control counts at predeclared thresholds."""

import argparse
from collections import defaultdict
import csv
import math
from pathlib import Path
import numpy as np
from search import read, write


def interval(k, n):
    if not n:
        return None
    z = 1.959964
    prop = k / n
    den = 1 + z * z / n
    center = (prop + z * z / (2 * n)) / den
    half = z * math.sqrt(prop * (1 - prop) / n + z * z / (4 * n * n)) / den
    return [max(0.0, center - half), min(1.0, center + half)]


def count(flags):
    k = sum(flags)
    n = len(flags)
    return dict(count=k, total=n, fraction=k / n, wilson95_descriptive=interval(k, n))


def calibrate(rows, method, cal):
    vals = sorted(r["pointings"][cal][method]["score"] for r in rows)
    return vals[math.ceil(0.95 * len(vals)) - 1]


def merge(work, shape):
    groups = defaultdict(list)
    for file in sorted(work.glob("*.json")):
        r = read(file)
        if shape and (shape / file.name).exists():
            s = read(shape / file.name)
            for tag, fit in s["pointings"].items():
                r["pointings"][tag]["shape"] = fit
            if len(s["injections"]) != len(r["injections"]):
                raise ValueError(r["window_id"])
            for row, other in zip(r["injections"], s["injections"]):
                if row["truth"] != other["truth"]:
                    raise ValueError(r["window_id"])
                row["fits"]["shape"] = other["fit"]
        groups[r["band"]].append(r)
    return groups


def summarize(groups):
    output = {}
    events = []
    trial_rows = []
    for band, rows in groups.items():
        scans = sorted(rows[0]["pointings"])
        methods = list(rows[0]["pointings"][scans[0]])
        if len(scans) != 6:
            raise ValueError("Incomplete cadence")
        stat = {}
        bench = {}
        for m in methods:
            th = calibrate(rows, m, scans[1])
            classes = {
                "calibration": [scans[1]],
                "unseen_OFF": scans[3::2],
                "ON": scans[::2],
            }
            stat[m] = dict(threshold=th)
            for role, subset in classes.items():
                stat[m][role] = count(
                    [r["pointings"][s][m]["score"] > th for r in rows for s in subset]
                )
            for r in rows:
                for s in scans:
                    fit = r["pointings"][s][m]
                    ns = int(s)
                    evt = dict(
                        band=band,
                        window_id=r["window_id"],
                        scan=s,
                        role="ON" if ns % 2 else "OFF",
                        calibration=s == scans[1],
                        method=m,
                        threshold=th,
                        exceeds=fit["score"] > th,
                        center_mhz=r["center_mhz"],
                        dt_s=r["dt_s"],
                        df_hz=r["df_hz"],
                        **fit,
                    )
                    events.append(evt)
        for r in rows:
            for inj in r["injections"]:
                tr = inj["truth"]
                entries = {}
                for m, fit in inj["fits"].items():
                    entries[m] = bool(
                        fit["localizes"] and fit["score"] > stat[m]["threshold"]
                    )
                    trial_rows.append(
                        dict(
                            band=band,
                            window_id=r["window_id"],
                            method=m,
                            seed=inj["seed"],
                            injected_duration=tr["duration_rows"],
                            injected_amplitude=tr["amplitude"],
                            injected_start=tr["start_row"],
                            injected_offset=tr["offset_bin_at_scan_midpoint"],
                            injected_rate=tr["rate_hz_s"],
                            recovered=entries[m],
                            **fit,
                        )
                    )
                cohort = f"{tr['duration_rows']}rows_amp{tr['amplitude']}"
                bench.setdefault(cohort, []).append(entries)
        summary = {}
        for cohort, pairs in bench.items():
            summary[cohort] = {
                m: dict(
                    **count([x[m] for x in pairs]),
                    only_method=sum(x[m] and not x["baseline"] for x in pairs),
                    only_baseline=sum(x["baseline"] and not x[m] for x in pairs),
                )
                for m in methods
            }
        output[band] = dict(
            windows=len(rows), scans=scans, detectors=stat, injections=summary
        )
    for src, dst in [("Ci", "Xi"), ("C", "X")]:
        if src in output and dst in output:
            test = groups[dst]
            scans = output[dst]["scans"][3::2]
            output[dst]["threshold_transfer_from_" + src] = {
                m: count(
                    [
                        r["pointings"][s][m]["score"] > v["threshold"]
                        for r in test
                        for s in scans
                    ]
                )
                for m, v in output[src]["detectors"].items()
            }
    return output, events, trial_rows


def table(dest, rows):
    with dest.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--work", type=Path, required=True)
    a.add_argument("--shapes", type=Path)
    a.add_argument("--output", type=Path, required=True)
    opt = a.parse_args()
    groups = merge(opt.work, opt.shapes)
    summary, events, trials = summarize(groups)
    opt.output.mkdir(exist_ok=True, parents=True)
    write(opt.output / "summary.json", summary)
    table(opt.output / "events.csv", events)
    if trials:
        table(opt.output / "injections.csv", trials)
