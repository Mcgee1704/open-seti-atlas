"""Reproduce the six-scan reference comparison on a frozen four-strip sample."""

import hashlib
import json
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np
from pairs import (
    DEFAULT_CUT,
    GRID,
    Search,
    load_catalog,
    load_engine,
    prepare,
)
from pairs import FOUR_STRIPS as FOLDERS

CURRENT = "2026-12-16"


def group(rows, cut):
    result = {}
    for p in rows:
        if p["score"] > cut:
            result.setdefault(p["scan"], []).append(p)
    return result


def reference(by_scan, windows, hz, drift):
    """NumPy loop from global_pairs.py with both tolerances exposed."""
    matches = []
    checks = Counter()
    for i, j in combinations(sorted(by_scan), 2):
        a, b = by_scan[i], by_scan[j]
        freq = np.array([p["mhz"] for p in b])
        sec = np.array([p["sec"] for p in b])
        rate = np.array([p["rate"] for p in b])
        new = np.array([p["today"] for p in b])
        for p in a:
            key = "".join(sorted([p["role"], b[0]["role"]]))
            checks[key + "-new"] += int((new | p["today"]).sum())
            checks[key + "-prior"] += int((~(new | p["today"])).sum())
            for mode, shift in [("midpoint", 0), ("linear", p["rate"] * (sec - p["sec"]))]:
                diff = (freq - p["mhz"]) * 1e6 - shift
                for q in np.flatnonzero(
                    (abs(diff) <= hz) & (abs(rate - p["rate"]) <= drift + 1e-7)
                ):
                    other = b[q]
                    matches.append(
                        {
                            "mode": mode,
                            "first": p,
                            "second": other,
                            "delta_hz": float(diff[q]),
                            "across_windows": p["window"] != other["window"],
                            "involves_new": p["today"] or other["today"],
                        }
                    )
    return {
        "windows": windows,
        "threshold_hz": hz,
        "max_rate_difference_hz_s": drift,
        "comparisons_per_mode": dict(checks),
        "matches": matches,
    }


def timed(function, repeat=1):
    start = perf_counter()
    for _ in range(repeat):
        result = function()
    return (perf_counter() - start) / repeat, result


def benchmark(root, library):
    lib = load_engine(library)
    inputs = {
        str(f.relative_to(root)): hashlib.sha256(f.read_bytes()).hexdigest()
        for folder in FOLDERS
        for name in ("samples.json", "events.csv")
        for f in [root / folder / name]
    }
    expected_file = root / CURRENT / "global-pairs.json"
    expected = json.loads(expected_file.read_bytes())
    if hashlib.sha256(expected_file.read_bytes()).hexdigest() != (
        "97042bb68e365f6cb5185c1cd82a0082bcc3dc0e984dc2c4fca1dd03ca798b60"
    ):
        raise ValueError("This benchmark requires the frozen 8,192-window reference")
    # Same validation of the event files on both sides, kept separate from queries.
    load_times = []
    for _ in range(3):
        t, (rows, spacing) = timed(lambda: load_catalog(root, FOLDERS, CURRENT))
        load_times.append(t)
    windows = len(rows) // 6
    groups = group(rows, DEFAULT_CUT)
    index = Search(rows, spacing, lib)
    if index.query() != expected or reference(groups, windows, spacing, 0.1) != expected:
        raise ValueError("Different output at the original settings")

    baseline, fast = [], []
    for _ in range(7):
        a, ref = timed(lambda: reference(groups, windows, spacing, 0.1))
        b, result = timed(index.query, 500)
        if result != ref:
            raise ValueError("Default query mismatch")
        baseline.append(a)
        fast.append(b)
    print("Default speedup", median(baseline) / median(fast), file=sys.stderr, flush=True)

    def batch(use_index, cache=None):
        if use_index:
            index = (
                Search(rows, spacing, lib)
                if cache is None
                else prepare(root, FOLDERS, CURRENT, lib, cache=cache)
            )
            return [index.query(bins, rate) for bins, rate in GRID]
        by_scan = group(rows, DEFAULT_CUT)
        return [reference(by_scan, windows, spacing * bins, rate) for bins, rate in GRID]

    slow_grid, ref_grid = timed(lambda: batch(False))
    fast_grid, result_grid = timed(lambda: batch(True), 9)
    if ref_grid != result_grid:
        raise ValueError("Different matches in sensitivity analysis")
    print("Grid speedup", slow_grid / fast_grid, file=sys.stderr, flush=True)
    with TemporaryDirectory(dir=library.parent) as temp:
        cache = Path(temp)
        cold, cold_result = timed(lambda: batch(True, cache))
        if cold_result != ref_grid:
            raise ValueError("Fresh catalogue mismatch")
        restored = []
        for _ in range(9):
            elapsed, result = timed(lambda: batch(True, cache))
            if result != ref_grid:
                raise ValueError("Restored catalogue mismatch")
            restored.append(elapsed)
    print("Including verified reload", slow_grid / median(restored), file=sys.stderr, flush=True)

    # Rebuild on different windows with a new score cut and both nonstandard tolerances.
    subset = [p for p in rows if p["today"]]
    other = Search(subset, spacing, lib, cut=5.1)
    validation = other.query(1.3, 0.15)
    if validation != reference(group(subset, 5.1), len(subset) // 6, 1.3 * spacing, 0.15):
        raise ValueError("Subset validation mismatch")
    load = median(load_times)
    return {
        "inputs": inputs,
        "rows": len(rows),
        "crossings": len(index.rows),
        "windows": windows,
        "comparisons_per_mode": sum(expected["comparisons_per_mode"].values()),
        "matches": len(expected["matches"]),
        "exact_reference": True,
        "parsing_s": load_times,
        "default": {
            "numpy_s": baseline,
            "native_s": fast,
            "queries_per_native_sample": 500,
            "speedup": median(baseline) / median(fast),
        },
        "grid": {
            "queries": len(result_grid),
            "numpy_s": slow_grid,
            "native_s": fast_grid,
            "speedup": slow_grid / fast_grid,
            "native_repeats": 9,
            "speedup_with_shared_load": (slow_grid + load) / (fast_grid + load),
            "cold_build_and_query_s": cold,
            "reload_and_query_s": restored,
            "speedup_vs_loaded_reference_with_reload": slow_grid / median(restored),
            "counts": [len(r["matches"]) for r in result_grid],
        },
        "validation": {
            "rows": len(subset),
            "cut": 5.1,
            "bins": 1.3,
            "drift": 0.15,
            "matches": len(validation["matches"]),
            "exact": True,
        },
    }


if __name__ == "__main__":
    print(json.dumps(benchmark(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
