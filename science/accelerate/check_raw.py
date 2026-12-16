"""Time local raw-spectrum searches against archived C26 maxima and slice hashes."""

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path
from statistics import median
from time import perf_counter

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "discovery/followups/2026-12-13"))
import matched


def evaluate(records, manifest, cache, library):
    verified = 0
    above = 0
    start = perf_counter()
    for (scan, block), rows in records.items():
        data = np.load(cache / f"{scan}-{block}.npy", mmap_mode="r", allow_pickle=False)
        if data.shape != (32, 49, 1801) or len(rows) != len(data):
            raise ValueError(f"Incomplete block {scan} {block}")
        for raw, row in zip(data, rows, strict=True):
            key = row["window_id"]
            if matched.file_digest(raw) != manifest[scan]["windows"][key]["sha256"]:
                raise ValueError(f"Hash mismatch {scan} {key}")
            fit = matched.detect_shape(raw, float(row["df_hz"]), float(row["dt_s"]), library)
            if any(value != float(row[name]) for name, value in fit.items()):
                raise ValueError(f"Different maximum {scan} {key} {fit}")
            verified += 1
            above += int(fit["score"] > float(row["threshold"]))
    return {"seconds": perf_counter() - start, "spectra": verified, "above": above}


def check_controls(cache, dt, df, libraries):
    """Compare winners on synthetic additions and tied zero-contrast backgrounds."""
    data = np.load(cache / "0050-13.npy", mmap_mode="r", allow_pickle=False)
    lengths = (2, 3, 4, 6, 8, 12, 16)

    def check(raw):
        baseline, optimized = [matched.detect_shape(raw, df, dt, lib) for lib in libraries]
        if optimized != baseline:
            raise ValueError(f"Different control fit {baseline} {optimized}")

    for i, raw in enumerate(data):
        simulated, _ = matched.inject(
            raw, df, dt, 7313 + i, lengths[i % len(lengths)], (2, 4, 8, 16)[i // 8]
        )
        check(simulated)
    check(np.ones_like(data[0]))
    check(np.tile(np.arange(1, 1802, dtype="f4"), (49, 1)))
    return {"injected": len(data), "ties": 2, "exact": True}


def compare(day, block, args, repeats):
    src = args.followups / f"2026-12-{day}"
    cache = args.work / f"search-202612{day}/c26"
    meta = json.loads((src / "samples.json").read_bytes())
    records = {}
    with (src / "events.csv").open(newline="") as fp:
        for row in csv.DictReader(fp):
            if row["window_id"].startswith(f"C26-b{block}-"):
                records.setdefault((row["scan"], block), []).append(row)
    if len(records) != 6 or len({r["window_id"] for v in records.values() for r in v}) != 32:
        raise ValueError("Expected 32 windows and six scans")
    first = next(iter(records.values()))[0]
    matched.kernel(49, float(first["dt_s"]), float(first["df_hz"]))
    libraries = [args.build / "base.so", args.build / "matched.so"]
    results = {lib.stem: [] for lib in libraries}
    for _ in range(repeats):
        for lib in libraries:
            result = evaluate(records, meta, cache, lib)
            results[lib.stem].append(result)
            print(day, block, lib.stem, result, file=sys.stderr, flush=True)
        libraries.reverse()
    times = {key: median(r["seconds"] for r in runs) for key, runs in results.items()}
    controls = {}
    if (day, block) == (16, 13):
        controls = check_controls(
            cache,
            float(first["dt_s"]),
            float(first["df_hz"]),
            [args.build / "base.so", args.build / "matched.so"],
        )
    return {
        "day": day,
        "block": block,
        "runs": results,
        "median_seconds": times,
        "speedup": times["base"] / times["matched"],
        "untimed_controls": controls,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("followups", type=Path)
    parser.add_argument("build", type=Path)
    parser.add_argument("--work", type=Path, default=Path("work"))
    args = parser.parse_args()
    digest = {
        name: hashlib.sha256((args.build / name).read_bytes()).hexdigest()
        for name in ("base.so", "matched.so")
    }
    print(
        json.dumps(
            {
                "libraries": digest,
                "development": compare(15, 12, args, 3),
                "validation": compare(16, 13, args, 1),
            },
            indent=2,
        )
    )
