"""Checked end-to-end search. Keep the uncorrected plane and both original lists."""

import argparse
import json
import time
from pathlib import Path

import numpy as np
from engine import Compact, verify
from reference import UNITS, WINDOW, ZERO, N, digest
from review import products, write_events, write_windows


def load_json(path):
    return json.loads(path.read_bytes())


def validate(zero, stat, root):
    previous = root.parent / "export"
    baseline = load_json(previous / "spectrum.json")
    if zero.shape != (N,) or digest(zero) != baseline["power_sha256"]:
        raise ValueError("Uncorrected FFT changed")
    with np.load(root / "cpu-a/reference.npz") as cpu:
        verify(stat, cpu, exact_peaks=False)
        for actual, ref in zip(products(stat)[1:], products(cpu)[1:], strict=True):
            if not np.array_equal(actual, ref):
                raise ValueError("Different CPU decision or location")
    with np.load(root / "review/all_windows.npz") as gpu:
        verify(stat, gpu)
    # This array is the fresh zero plane returned by the device.
    if not np.array_equal(zero, np.load(previous / "power.npy", mmap_mode="r")):
        raise ValueError("Different archived zero spectrum")


def run(engine, folder, root, dest, variant):
    dest.mkdir(exist_ok=False)
    t0 = time.perf_counter()
    zero, stat, info = engine.run(folder, variant)
    t1 = time.perf_counter()
    validate(zero, stat, root)
    t2 = time.perf_counter()
    reviewed = write_windows(dest / "windows.csv", stat)
    events = write_events(dest / "crossings.csv", stat)
    np.savez(dest / "all_windows.npz", **stat)
    t3 = time.perf_counter()
    old = load_json(root / "review/complete.json")
    hashes = {name: digest((dest / name).read_bytes()) for name in old["sha256"]}
    for name in ("windows.csv", "crossings.csv"):
        if hashes[name] != old["sha256"][name]:
            raise ValueError(f"{name} changed")
    if reviewed != old["reviewed"] or events != old["crossings"]:
        raise ValueError("Different totals")
    info.update(
        input_to_summary=t1 - t0,
        validation=t2 - t1,
        write=t3 - t2,
        through_checks_and_csv=t3 - t0,
        windows=N // WINDOW,
        crossings=events,
        original_crossings=len(stat[f"above{ZERO}"]),
        rates=len(UNITS),
        sha256=hashes,
        reviewed=reviewed,
    )
    with (dest / "complete.json").open("x") as f:
        json.dump(info, f, indent=2, allow_nan=False)
    return info


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("folder", "root", "dest"):
        p.add_argument(name, type=Path)
    p.add_argument("--variant", type=int, choices=[0, 1], required=True)
    opt = p.parse_args()
    # Build outside the result directory, which must be new.
    opt.dest.parent.mkdir(exist_ok=True, parents=True)
    e = Compact(opt.dest.parent)
    print(json.dumps(run(e, opt.folder, opt.root, opt.dest, opt.variant)))
