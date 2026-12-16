"""Measure compulsory CPU checks on warm memory and quantify duplicate input."""

import argparse
import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from batch import checked_tasks
from single.bench import load


def audit(manifest, cache):
    tasks = checked_tasks(manifest)
    hashes = [h for task in tasks for _, h in task[-1]]
    sample = [t for t in tasks if 48 <= t[1] <= 51]
    if len(sample) != 24:
        raise ValueError("Expected 24 files")
    # Keep immutable copies resident. Exclude file I/O and decoding from the timer.
    arrays = [(load(cache, t).tobytes(), t[-1]) for t in sample]
    size = 49 * 1801 * 4

    def verify(pair):
        data, entries = pair
        view = memoryview(data)
        for i, (_, expected) in enumerate(entries):
            if hashlib.sha256(view[i * size : (i + 1) * size]).hexdigest() != expected:
                raise ValueError("Hash mismatch")

    samples = []
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(verify, arrays))
        for _ in range(7):
            t = time.perf_counter()
            list(pool.map(verify, arrays))
            samples.append(time.perf_counter() - t)
    for task in tasks:
        cube = load(cache, task)
        if not np.array_equal(cube[:-1, :, 1024:], cube[1:, :, :777]):
            raise ValueError("Adjacent windows disagree")
    print(
        json.dumps(
            {
                "manifest_windows": len(hashes),
                "distinct_sha256": len(set(hashes)),
                "timed_windows": len(sample) * 32,
                "hash_only_s": samples,
                "bytes_full_batch": len(sample) * 32 * size,
                "bytes_shared_batch": len(sample) * (31 * 1024 + 1801) * 49 * 4,
                "adjacent_pairs_verified": 31 * len(tasks),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("cache", type=Path)
    args = p.parse_args()
    audit(json.loads(args.manifest.read_bytes()), args.cache)
