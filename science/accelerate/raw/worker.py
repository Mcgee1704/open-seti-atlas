"""One fixed-grid blc26 worker. Partition independent (scan, block) files."""

import argparse
import csv
import hashlib
import json
import math
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "discovery/followups/2026-12-13"))
import matched

SCANS = [f"{i:04d}" for i in range(45, 51)]
LENGTHS = (2, 3, 4, 6, 8, 12, 16)
FIT = ("score", "duration_rows", "start_row", "rate_hz_s", "offset_bin_at_scan_midpoint")
RATES = frozenset(matched.RATES)


def valid_digest(value):
    return (
        isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)
    )


def metadata(manifest, blocks, windows_per_task=32):
    if set(manifest) != set(SCANS):
        raise ValueError("Six blc26 scans required")
    tasks = []
    for b in blocks:
        previous = None
        for s in SCANS:
            m = manifest[s]
            prefix = f"C26-b{b}-f"
            keys = sorted(
                (k for k in m["windows"] if k.startswith(prefix)),
                key=lambda k: int(k[len(prefix) :]),
            )
            if (
                len(keys) != 32
                or (previous is not None and keys != previous)
                or any(not valid_digest(m["windows"][key]["sha256"]) for key in keys)
            ):
                raise ValueError(f"Incomplete or inconsistent block {b}")
            previous = keys
            h = m["header"]
            for first in range(0, 32, windows_per_task):
                group = keys[first : first + windows_per_task]
                tasks.append(
                    (
                        s,
                        b,
                        h["tsamp"],
                        h["foff"] * 1e6,
                        first,
                        [(k, m["windows"][k]["sha256"]) for k in group],
                    )
                )
    return tasks


def scan(task, cache, library):
    s, b, dt, df, first, keys = task
    arr = np.load(cache / f"{s}-{b}.npy", mmap_mode="r", allow_pickle=False)
    if arr.shape != (32, 49, 1801) or arr.dtype != np.dtype("<f4"):
        raise ValueError("Wrong block geometry")
    output = []
    for data, (key, checksum) in zip(arr[first : first + len(keys)], keys, strict=True):
        if matched.file_digest(data) != checksum:
            raise ValueError(f"Hash mismatch for {s} {key}")
        fit = matched.detect_shape(data, df, dt, library) if library else {}
        output.append({"scan": s, "window_id": key, "sha256": checksum, **fit})
    return output


def verify(records, tasks, expected):
    remaining = {(s, key): digest for s, b, dt, df, first, keys in tasks for key, digest in keys}
    for r in records:
        k = r["scan"], r["window_id"]
        if k not in remaining or remaining.pop(k) != r["sha256"]:
            raise ValueError(f"Unexpected, duplicate or wrong hash {k}")
        if (
            set(r) != {"scan", "window_id", "sha256", *FIT}
            or any(
                type(r[field]) not in (int, float, np.float64) or not math.isfinite(r[field])
                for field in FIT
            )
            or type(r["duration_rows"]) is not int
            or type(r["start_row"]) is not int
            or r["duration_rows"] not in LENGTHS
            or not 0 <= r["start_row"] <= 49 - r["duration_rows"]
            or r["rate_hz_s"] not in RATES
            or not -512 <= r["offset_bin_at_scan_midpoint"] < 512
            or (2 * r["offset_bin_at_scan_midpoint"]) % 1
        ):
            raise ValueError(f"Invalid fit {k}")
        if expected is not None:
            e = expected[k]
            for field in FIT:
                if r[field] != float(e[field]):
                    raise ValueError(f"Different {field} at {k}: {r[field]} vs {e[field]}")
    if remaining:
        raise ValueError(f"Missing {len(remaining)} spectra")


def run(args):
    raw = args.manifest.read_bytes()
    all_tasks = metadata(json.loads(raw), args.blocks, args.windows_per_task)
    if not 0 <= args.shard < args.parts <= len(all_tasks) or args.threads < 1:
        raise ValueError("Invalid partition")
    tasks = all_tasks[args.shard :: args.parts]
    config = {
        "manifest_sha256": hashlib.sha256(raw).hexdigest(),
        "blocks": args.blocks,
        "parts": args.parts,
        "windows_per_task": args.windows_per_task,
    }
    expected = None
    if args.expected:
        with args.expected.open(newline="") as fp:
            expected = {(r["scan"], r["window_id"]): r for r in csv.DictReader(fp)}
    if args.merge:
        rows = []
        engine = None
        if len(args.merge) != args.parts:
            raise ValueError("Missing shards")
        for i, path in enumerate(args.merge):
            record = json.loads(path.read_bytes())
            if engine is None:
                engine = record["library_sha256"]
            if (
                record["config"] != config
                or record["shard"] != i
                or not valid_digest(engine)
                or engine != record["library_sha256"]
                or record["spectra"] != len(record["rows"])
            ):
                raise ValueError("Wrong input, shard, or digest-only run")
            verify(record["rows"], all_tasks[i :: args.parts], expected)
            rows.extend(record["rows"])
        verify(rows, all_tasks, expected)
        return {
            "config": config,
            "library_sha256": engine,
            "rows": rows,
            "merged": len(rows),
            "checked": bool(expected),
        }
    _, _, dt, df, _, _ = tasks[0]
    t = time.perf_counter()
    if args.library:
        matched.kernel(49, dt, df)
        matched.routine(args.library)
        if args.warm:
            matched.detect_shape(
                np.random.default_rng(42).lognormal(size=(49, 1801)).astype("f4"),
                df,
                dt,
                args.library,
            )
    elif not args.hash_only:
        raise ValueError("Specify a worker or --hash-only")
    setup = time.perf_counter() - t

    def job(task):
        return scan(task, args.cache, args.library)

    start = time.perf_counter()
    with ThreadPoolExecutor(args.threads) as pool:
        rows = [r for group in pool.map(job, tasks) for r in group]
    if args.library:
        verify(rows, tasks, expected)
    elapsed = time.perf_counter() - start
    return {
        "config": config,
        "shard": args.shard,
        "threads": args.threads,
        "library_sha256": hashlib.sha256(args.library.read_bytes()).hexdigest()
        if args.library
        else None,
        "setup_s": setup,
        "wall_s": elapsed,
        "spectra": len(rows),
        "spectra_per_second": len(rows) / elapsed,
        "checked": bool(expected and args.library),
        "rows": rows,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("cache", type=Path)
    p.add_argument("--blocks", type=int, nargs="+", required=True)
    p.add_argument("--threads", type=int, default=4)
    p.add_argument("--expected", type=Path)
    p.add_argument("--parts", type=int, default=1)
    p.add_argument("--windows-per-task", type=int, choices=[1, 2, 4, 8, 16, 32], default=32)
    p.add_argument("--shard", type=int, default=0)
    p.add_argument("--warm", action="store_true")
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--merge", type=Path, nargs="+")
    group.add_argument("--library", type=Path)
    group.add_argument("--hash-only", action="store_true")
    args = p.parse_args()
    if len(set(args.blocks)) != len(args.blocks):
        p.error("Duplicate blocks")
    print(json.dumps(run(args), allow_nan=False))
