"""Audit the fixed geometry, signal controls, tie order, and fail-closed hash check."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from bench import CACHE, DAY, FIT, load, matched, metadata, pointer, setup


def check(library, baseline):
    tasks = metadata(json.loads((DAY / "samples.json").read_bytes()), [32])
    task = tasks[0]
    _, _, dt, df, _, _ = task
    d, rates, phases = setup(library, 0, 32, tasks)
    raw = load(CACHE, task)
    x = np.array(
        [
            matched.inject(
                z, df, dt, 7313 + i, (2, 3, 4, 6, 8, 12, 16)[i % 7], (2, 4, 8, 16)[i // 8]
            )[0]
            for i, z in enumerate(raw)
        ],
        dtype="f4",
    )

    def score(data):
        sha = b"".join(hashlib.sha256(z).digest() for z in data)
        out = np.zeros((32, 5))
        times = np.zeros(5)
        norm = np.empty_like(data)

        def run(digest):
            return d.full(32, pointer(data), digest, pointer(out), pointer(times), pointer(norm))

        if run(bytes([sha[0] ^ 1]) + sha[1:]) != 2:
            raise ValueError("Digest mismatch went unnoticed")
        if run(sha):
            raise ValueError("Search failed")
        for a, z, (score, path, row, col, length) in zip(data, norm, out, strict=True):
            expected = matched.normalize(a)
            expected -= np.median(expected, axis=0, keepdims=True)
            np.testing.assert_array_equal(expected, z)
            fit = [
                score,
                length,
                row,
                rates[int(path)],
                matched.OFFSETS[int(col)] + phases[int(path)],
            ]
            ref = matched.detect_shape(a, df, dt, baseline)
            if any(ref[k] != v for k, v in zip(FIT, fit, strict=True)):
                raise ValueError("Different control fit")

    score(x)
    tied = raw.copy()
    tied[0] = 1
    tied[1] = np.arange(1, 1802, dtype="f4")
    score(tied)
    print(
        json.dumps(
            {
                "injections": 32,
                "ties": 2,
                "unmodified": 30,
                "rejected_invalid_digests": 2,
                "exact": True,
            }
        )
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("library", type=Path)
    p.add_argument("baseline", type=Path)
    args = p.parse_args()
    check(args.library, args.baseline)
