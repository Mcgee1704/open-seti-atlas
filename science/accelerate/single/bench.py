"""Experimental single-node full search on original decoded power windows."""

import argparse
import csv
import ctypes as ct
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
DAY = PROJECT / "work/public/open-seti-atlas/science/discovery/followups/2026-12-16"
if not DAY.is_dir():
    DAY = PROJECT / "science/discovery/followups/2026-12-16"
CACHE = PROJECT / "work/search-20261216/c26"
sys.path.insert(0, str(HERE.parent))
from raw.worker import FIT, matched, metadata


def pointer(x):
    if not x.flags.c_contiguous:
        raise ValueError("Non-contiguous input")
    return ct.c_void_p(x.ctypes.data)


def setup(library, device, cap, tasks, ranking=0):
    d = ct.CDLL(str(library.resolve()))
    resolution = {(t[2], t[3]) for t in tasks}
    if len(resolution) != 1:
        raise ValueError("Different scan geometry")
    dt, df = resolution.pop()
    rates, phases, starts, weights = matched.kernel(49, dt, df)
    if (
        starts.shape != (162, 49)
        or weights.shape != (162, 49, 15)
        or starts.dtype != np.int32
        or weights.dtype != np.float64
    ):
        raise ValueError("Unsupported template layout")
    source = (HERE / "normalize.cl").read_text() + (HERE / "double_lane.cl").read_text()
    if ranking:
        source += f"\n#define TRACKS {ranking}\n" + (HERE / "rank.cl").read_text()
    if d.setup(device, cap, source.encode(), pointer(starts), pointer(weights)):
        raise ValueError("GPU setup failed")
    return d, rates, phases


def load(cache, task):
    s, b, _, _, _, _keys = task
    arr = np.load(cache / f"{s}-{b}.npy", mmap_mode="r", allow_pickle=False)
    if arr.shape != (32, 49, 1801) or arr.dtype != "<f4" or not arr.flags.c_contiguous:
        raise ValueError("Invalid data")
    return arr


def main(args):
    manifest = json.loads((args.day / "samples.json").read_bytes())
    tasks = metadata(manifest, args.blocks)
    if args.parts < 1 or args.index not in range(args.parts) or args.parts > len(tasks):
        raise ValueError("Invalid shard")
    tasks = tasks[args.index :: args.parts]
    t = time.perf_counter()
    d, rates, phases = setup(args.library, args.device, 32, tasks)
    setup_s = time.perf_counter() - t
    totals = np.zeros(5)
    count = 0
    elapsed = 0
    changed = 0
    maxdiff = 0
    rows = []
    for i, task in enumerate(tasks):
        s, _b, _, _, _, keys = task
        t = time.perf_counter()
        arr = load(args.cache, task)
        sha = b"".join(bytes.fromhex(digest) for _, digest in keys)
        out = np.zeros((32, 5))
        times = np.zeros(5)
        probe = np.empty_like(arr, subok=False) if i < args.audit else None
        rc = d.full(
            32,
            pointer(arr),
            sha,
            pointer(out),
            pointer(times),
            pointer(probe) if probe is not None else None,
        )
        if rc:
            raise ValueError(f"Native search failed: {rc}")
        totals += times
        for (key, _), (score, path, row, col, length) in zip(keys, out, strict=True):
            p = int(path)
            fit = [score, length, row, rates[p], matched.OFFSETS[int(col)] + phases[p]]
            rows.append((s, key, *fit))
        elapsed += time.perf_counter() - t
        if probe is not None:
            for a, x in zip(arr, probe, strict=True):
                z = matched.normalize(a)
                z -= np.median(z, axis=0, keepdims=True)
                changed += int(np.sum(z != x))
                maxdiff = max(maxdiff, float(np.max(np.abs(z - x))))
                count += z.size
    t = time.perf_counter()
    if args.output:
        with args.output.open("x") as fp:
            writer = csv.writer(fp)
            writer.writerow(("scan", "window_id", "sha256", *FIT))
            for scan, key, *fit in rows:
                writer.writerow((scan, key, manifest[scan]["windows"][key]["sha256"], *fit))
    if args.write_blocks:
        if args.parts != 1:
            raise ValueError("Block output requires complete scans")
        args.write_blocks.mkdir()
        for block in args.blocks:
            events = []
            for scan, key, score, length, start, rate, offset in rows:
                if not key.startswith(f"C26-b{block}-"):
                    continue
                m = manifest[scan]
                h = m["header"]
                threshold = 5.359151704977687
                events.append(
                    {
                        "band": "C26",
                        "window_id": key,
                        "scan": scan,
                        "role": "ON" if int(scan) % 2 else "OFF",
                        "calibration": False,
                        "method": "shape",
                        "threshold": threshold,
                        "exceeds": bool(score > threshold),
                        "center_mhz": m["windows"][key]["frequency_mhz"],
                        "dt_s": h["tsamp"],
                        "df_hz": h["foff"] * 1e6,
                        "score": score,
                        "start_row": int(start),
                        "duration_rows": int(length),
                        "rate_hz_s": float(rate),
                        "offset_bin_at_scan_midpoint": float(offset),
                    }
                )
            if len(events) != 192:
                raise ValueError("Incomplete block")
            matched.write(args.write_blocks / f"C26-{block}.json", events)
    written = time.perf_counter() - t
    elapsed += written
    if args.unlabeled:
        if not (args.output or args.write_blocks):
            raise ValueError("Choose an output path")
        expected = None
    else:
        with (args.day / "events.csv").open() as fp:
            expected = {(r["scan"], r["window_id"]): r for r in csv.DictReader(fp)}
    failures = []
    for s, key, *fit in rows:
        if expected is None:
            break
        e = expected[s, key]
        if any(v != float(e[k]) for k, v in zip(FIT, fit, strict=True)):
            failures.append((s, key, fit, [float(e[k]) for k in FIT]))
    report = {
        "blocks": args.blocks,
        "part": args.index,
        "parts": args.parts,
        "spectra": len(rows),
        "setup_s": setup_s,
        "wall_s": elapsed,
        "rate": len(rows) / elapsed,
        "output_s": written,
        "components_s": dict(
            zip(
                [
                    "sha256_and_check",
                    "upload",
                    "gpu_wait_after_hash",
                    "readback",
                    "confirm",
                ],
                totals,
            )
        ),
        "normalization": {"values": count, "changed": changed, "max_abs": maxdiff},
        "disagreements": len(failures) if expected is not None else None,
        "first": failures[:1],
    }
    print(json.dumps(report, indent=2, allow_nan=False))
    if failures or changed:
        raise SystemExit(1)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("library", type=Path)
    p.add_argument("--day", type=Path, default=DAY)
    p.add_argument("--cache", type=Path, default=CACHE)
    p.add_argument("--blocks", nargs="+", type=int, required=True)
    p.add_argument("--device", type=int, default=0)
    p.add_argument("--parts", type=int, default=1)
    p.add_argument("--index", type=int, default=0)
    p.add_argument(
        "--audit", type=int, default=0, help="Compare first K files to CPU normalization"
    )
    p.add_argument("--output", type=Path, help="New per-shard result CSV")
    p.add_argument("--write-blocks", type=Path, help="New directory for survey JSON")
    p.add_argument(
        "--unlabeled", action="store_true", help="No reference CSV comparison for new data"
    )
    args = p.parse_args()
    if len(set(args.blocks)) != len(args.blocks):
        p.error("Duplicate blocks")
    main(args)
