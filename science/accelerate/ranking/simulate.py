"""Inject finite-duration drift tracks into verified, temporary blc26 windows."""

import argparse
import hashlib
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from batch import checked_tasks, gpu_file, input_check, matched, runtime
from single.bench import load

SEED = 61027045
LENGTHS = (2, 3, 4, 6, 8, 12, 16)
LEVELS = (2, 4, 6, 10)


def plan():
    rng = np.random.default_rng(SEED)
    for block in range(13, 64):
        for j, amp in enumerate(rng.permutation(np.repeat(LEVELS, 8))):
            length = int(rng.choice(LENGTHS))
            yield {
                "block": block,
                "window": j,
                "amplitude": int(amp),
                "length": length,
                "rate": int(rng.integers(-20, 21)) / 20,
                "offset": float(rng.uniform(-160, 160)),
                "start": [int(v) for v in rng.integers(0, 50 - length, size=6)],
                "references": sorted(
                    int(v)
                    for v in rng.choice([1, 3, 5], size=int(rng.integers(1, 4)), replace=False)
                ),
            }


def inject(power, case, scan, mid_time, dt, df):
    a = case["start"][scan]
    idx = np.arange(a, a + case["length"])
    rows = power[idx].astype(np.float64)
    dispersion = 1.4826 * np.median(np.abs(rows - np.median(rows, axis=1, keepdims=True)), axis=1)
    sub = (np.arange(9) + 0.5) / 9 - 0.5
    center = 900 + case["offset"] + case["rate"] * (mid_time + (idx - 24) * dt) / df
    columns = np.floor(center[:, None]).astype(int) + np.arange(-9, 11)
    if columns.min() < 0 or columns.max() >= 1801:
        raise ValueError("Injection outside observed data")
    delta = columns[:, :, None] - center[:, None, None] - case["rate"] * sub * dt / df
    profile = np.mean(np.sinc(delta) ** 2, axis=2)
    profile /= profile.sum(axis=1, keepdims=True)
    loc = (idx[:, None], columns)
    power[loc] = (
        power[loc].astype(float) + case["amplitude"] * dispersion[:, None] * profile
    ).astype("f4")


def simulate(args):
    started = time.perf_counter()
    meta = json.loads((args.day / "samples.json").read_bytes())
    tasks = checked_tasks(meta)
    if [t[1] for t in tasks[::6]] != list(range(13, 64)):
        raise ValueError("Expected blocks 13 through 63")
    starts = np.array([meta[s]["header"]["tstart"] for s in sorted(meta)])
    shifts = (starts - (starts[0] + starts[-1]) / 2) * 86400
    cases = list(plan())
    allfits = {}
    checks = 0
    with ThreadPoolExecutor(4) as pool:
        for i, task in enumerate(tasks):
            s, b, dt, df, _, keys = task
            x = load(args.cache, task).copy()
            for j, (key, h) in enumerate(keys):
                input_check(x[j], h)
                case = cases[(b - 13) * 32 + j]
                if case["block"] != b or case["window"] != j:
                    raise ValueError("Mismatch in injection order")
                case["id"] = key
                inject(x[j], case, i % 6, shifts[i % 6], dt, df)
            if args.gpu:
                hashes = b"".join(hashlib.sha256(z).digest() for z in x)
                fits = gpu_file(runtime(args.gpu, dt, df), x, hashes, pool)
                j = (i + b) % 32
                if fits[j] != matched.detect_shape(x[j], df, dt, args.reference):
                    raise ValueError(f"GPU comparison failed for {s}, block {b}")
                checks += 1
            else:
                futures = [pool.submit(matched.detect_shape, z, df, dt, args.reference) for z in x]
                fits = [f.result() for f in futures]
            for (key, _), fit in zip(keys, fits, strict=True):
                allfits.setdefault(key, []).append(fit)
            if i % 60 == 59:
                print(b, len(allfits), round(time.perf_counter() - started, 3), flush=True)
    if len(allfits) != 1632 or any(len(v) != 6 for v in allfits.values()):
        raise ValueError("Missing data")
    report = {
        "elapsed_s": time.perf_counter() - started,
        "seed": SEED,
        "injected_spectra": sum(map(len, allfits.values())),
        "gpu": bool(args.gpu),
        "reference_checks": checks,
        "time_offsets_s": shifts.tolist(),
        "samples_sha256": hashlib.sha256((args.day / "samples.json").read_bytes()).hexdigest(),
        "events_sha256": hashlib.sha256((args.day / "events.csv").read_bytes()).hexdigest(),
    }
    args.output.mkdir()
    for name, obj in [("fits", allfits), ("truth", cases), ("simulation", report)]:
        (args.output / f"{name}.json").write_text(json.dumps(obj, allow_nan=False) + "\n")
    print(json.dumps(report))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("day", type=Path)
    p.add_argument("cache", type=Path)
    p.add_argument("reference", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--gpu", type=Path, help="Optional single-node batch library")
    simulate(p.parse_args())
