"""Preserve original positions and add drift candidates as separate records."""

import argparse
import csv
import json
import time
from pathlib import Path

import numpy as np
from confirm import cutoffs
from detection import best, overlap
from gpu import GPU, check
from overlap import pipeline
from reference import GROUPS, UNITS, WINDOW, ZERO, N, T, digest
from signals import design


def audit_set(data, reference):
    for j in range(len(UNITS)):
        if not np.array_equal(data[f"above{j}"], reference[f"above{j}"]):
            raise ValueError(f"Different threshold membership in plane {j}")


def products(data):
    score, offset, drift = best(data)
    plan = design()
    normal = cutoffs(score, plan["cal"], False)
    strict = cutoffs(score, plan["cal"], True)
    flags = score > normal
    high = score > strict
    if np.any(high & ~flags) or not np.array_equal(high[0], flags[0]):
        raise ValueError("Invalid supplemental threshold")
    return score, offset, drift, flags, high


def write_windows(path, data):
    score, offset, drift, flags, high = products(data)
    with path.open("x", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "window",
                "zero_bin",
                "zero_score",
                "zero_flag",
                "bank_bin",
                "bank_drift_hz_s",
                "bank_score",
                "bank_flag",
                "bank_strict",
                "union",
                "priority_union",
            ]
        )
        for j in range(GROUPS):
            writer.writerow(
                [
                    j,
                    j * WINDOW + offset[0, j],
                    score[0, j],
                    int(flags[0, j]),
                    j * WINDOW + offset[1, j],
                    drift[1, j] / T**2,
                    score[1, j],
                    int(flags[1, j]),
                    int(high[1, j]),
                    int(flags[:, j].any()),
                    int(high[:, j].any()),
                ]
            )
    return {"all": overlap(flags), "priority": overlap(high)}


def write_events(path, data):
    n = 0
    with path.open("x", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["drift_step", "baseband_drift_hz_s", "bin", "signed_baseband_hz"]
        )
        for j in [ZERO, *[i for i in range(len(UNITS)) if i != ZERO]]:
            for pos in data[f"above{j}"]:
                signed = int(pos) if pos < N // 2 else int(pos) - N
                writer.writerow([UNITS[j], UNITS[j] / T**2, pos, signed / T])
                n += 1
    return n


def export(folder, root, out):
    out.mkdir(exist_ok=False)
    gpu = GPU(out)
    start = time.perf_counter()
    y = pipeline(folder, lambda x: gpu.run(x, merge=True))
    seconds = time.perf_counter() - start
    original = root.parent / "export/power.npy"
    cpu = root / "cpu-a/reference.npz"
    with np.load(cpu) as ref:
        verdict, stat = check(y, ref, original)
        if not verdict["accepted"] or not np.array_equal(
            y[ZERO], np.load(original, mmap_mode="r")
        ):
            raise ValueError("CPU or original power verification failed")
        audit_set(stat, ref)
        # Compare actual decisions as well as indices for the independent CPU path.
        for u, v in zip(products(stat)[1:], products(ref)[1:], strict=True):
            if not np.array_equal(u, v):
                raise ValueError("Review differs from CPU")
    reviewed = write_windows(out / "windows.csv", stat)
    events = write_events(out / "crossings.csv", stat)
    np.savez(out / "all_windows.npz", **stat)
    info = {
        "windows": GROUPS,
        "crossings": events,
        "original_crossings": len(stat[f"above{ZERO}"]),
        "check": verdict,
        "reviewed": reviewed,
        "input_to_ram": seconds,
        "through_checks_and_csv": time.perf_counter() - start,
        "sha256": {
            file: digest((out / file).read_bytes())
            for file in ("windows.csv", "crossings.csv", "all_windows.npz")
        },
    }
    with (out / "complete.json").open("x") as f:
        json.dump(info, f, indent=2, allow_nan=False)
    print(json.dumps({k: v for k, v in info.items() if k not in ("check", "sha256")}))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("folder", "root", "out"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    export(a.folder, a.root, a.out)
