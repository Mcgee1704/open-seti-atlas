"""Enumerate selected complete width/window banks again on the CPU."""

import argparse
import json
from pathlib import Path

import numpy as np
from bank import COL, WIDTHS, N, grid, normalize, stride, trace
from model import survey
from run import tasks, verified_strip


def check(manifest, cache, folder):
    meta = json.loads(manifest.read_bytes())
    original = next(survey(meta, folder, [13]))[-1][0]
    task = next(tasks(meta, [13]))[0]
    prefix = normalize(verified_strip(cache, task))
    banks = grid("dense")
    count = 0
    errors = []
    for w, window in [(1, 16), (24, 0), (96, 31), (128, 16), (437, 0)]:
        i = WIDTHS.index(w)
        shifts = banks[i][2]
        step = stride(w)
        n = 1024 // step
        best = np.full(4, -np.inf)
        for start in range(0, n * len(shifts), 2048):
            k = np.arange(start, min(start + 2048, n * len(shifts)))
            idx = (
                COL
                + 1024 * window
                + step // 2
                - w // 2
                + k[:, None] % n * step
                + shifts[k // n]
            )
            ok = (idx.min(axis=1) >= 0) & (idx.max(axis=1) + w <= N)
            idx = idx[ok]
            if not len(idx):
                continue
            count += len(idx)
            y = prefix[np.arange(49), idx + w] - prefix[np.arange(49), idx]
            val = trace(np.broadcast_to(y[:, None, :], (len(y), 4, 49)))[0]
            val[k[ok] >= n, 0] = -np.inf
            best = np.maximum(best, val.max(axis=0) / np.sqrt(w))
        saved = original[window, i, :, 0]
        np.testing.assert_allclose(best, saved, rtol=3e-5, atol=2e-4)
        errors.extend(abs(best - saved).tolist())
    print(
        json.dumps(
            {
                "scan": "0045",
                "block": 13,
                "tracks": count,
                "maxima": len(errors),
                "max_abs_error": max(errors),
            }
        )
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("manifest", "cache", "folder"):
        p.add_argument(name, type=Path)
    opt = p.parse_args()
    check(opt.manifest, opt.cache, opt.folder)
