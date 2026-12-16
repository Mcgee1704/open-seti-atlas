"""Exploratory load test including all below-cut maxima, without a detection claim."""

import json
import sys
from pathlib import Path
from statistics import median

from check_pairs import CURRENT, FOLDERS, group, reference, timed
from pairs import Search, load_catalog, load_engine


def all_peaks(root, library):
    lib = load_engine(library)
    read_s, (rows, spacing) = timed(lambda: load_catalog(root, FOLDERS, CURRENT))
    if len(rows) != 49152 or min(r["score"] for r in rows) <= 0:
        raise ValueError("Expected 49,152 positive peak scores")
    slow_prep, groups = timed(lambda: group(rows, 0))
    fast_prep, search = timed(lambda: Search(rows, spacing, lib, cut=0))
    base, optimized = [], []
    for _ in range(3):
        slow, ref = timed(lambda: reference(groups, len(rows) // 6, spacing, 0.1))
        fast, result = timed(search.query, 30)
        if ref != result:
            raise ValueError("Full catalogue mismatch")
        base.append(slow)
        optimized.append(fast)
    return {
        "rows": len(rows),
        "read_s": read_s,
        "windows": len(rows) // 6,
        "cut": 0,
        "numpy_preparation_s": slow_prep,
        "index_preparation_s": fast_prep,
        "comparisons_per_mode": sum(ref["comparisons_per_mode"].values()),
        "matches": len(result["matches"]),
        "exact": True,
        "baseline_seconds": base,
        "optimized_seconds": optimized,
        "repeats_per_optimized_sample": 30,
        "prepared_speedup": median(base) / median(optimized),
        "speedup_with_index_build": (slow_prep + median(base)) / (fast_prep + median(optimized)),
    }


if __name__ == "__main__":
    print(json.dumps(all_peaks(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
