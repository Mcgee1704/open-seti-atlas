"""Finite-integration spectral matched filter, calibrated on off-target windows."""

import argparse
import ctypes
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import hashlib
from pathlib import Path
import numpy as np
from search import (
    HERE,
    OLD,
    RATES,
    OFFSETS,
    MID,
    read,
    write,
    file_digest,
    normalize,
    inject,
    match,
)


@lru_cache(maxsize=8)
def kernel(n, dt, df):
    rates = np.repeat(RATES, 2)
    phase = np.tile([0.0, 0.5], len(RATES))
    centers = (rates[:, None] * (np.arange(n) - (n - 1) / 2) * dt / df) + phase[:, None]
    rounded = np.rint(centers).astype("i4")
    radius = 7
    starts = np.ascontiguousarray(MID + OFFSETS[0] + rounded - radius, dtype="i4")
    delta = np.arange(-radius, radius + 1) - (centers - rounded)[:, :, None]
    subs = (np.arange(9) + 0.5) / 9 - 0.5
    w = np.mean(
        np.sinc(delta[:, :, :, None] - (rates * dt / df)[:, None, None, None] * subs)
        ** 2,
        axis=-1,
    )
    w /= np.linalg.norm(w, axis=-1, keepdims=True)
    return rates, phase, starts, np.ascontiguousarray(w)


@lru_cache(maxsize=1)
def routine(library):
    f = ctypes.CDLL(str(library.resolve())).strongest_matched
    p = np.ctypeslib.ndpointer
    f.argtypes = [
        p(np.float32, flags="C_CONTIGUOUS"),
        ctypes.c_int,
        ctypes.c_int,
        p(np.int32, flags="C_CONTIGUOUS"),
        p(np.float64, flags="C_CONTIGUOUS"),
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        p(np.float64, flags="C_CONTIGUOUS"),
    ]
    f.restype = ctypes.c_int
    return f


def detect_shape(power, df, dt, library):
    z = normalize(power)
    z -= np.median(z, axis=0, keepdims=True)
    rates, phases, starts, weights = kernel(len(z), dt, df)
    out = np.zeros(5)
    err = routine(library)(
        np.ascontiguousarray(z),
        *z.shape,
        starts,
        weights,
        len(rates),
        weights.shape[-1],
        len(OFFSETS),
        out,
    )
    if err:
        raise ValueError(f"Native search failed: {err}")
    score, path, start, col, length = out
    path = int(path)
    return dict(
        score=score,
        start_row=int(start),
        duration_rows=int(length),
        rate_hz_s=float(rates[path]),
        offset_bin_at_scan_midpoint=float(OFFSETS[int(col)] + phases[path]),
    )


def run(task):
    key, band, cache, out, library = task
    man = read(
        HERE / ("samples.json" if band == "C" else f"samples-{band.lower()}.json")
    )
    scans = sorted(man)
    b, c = map(int, key.replace(band + "-b", "").split("-f"))
    head = man[scans[0]]["header"]
    dt = head["tsamp"]
    df = head["foff"] * 1e6
    result = dict(window_id=key, pointings={}, injections=[])
    for sc in scans:
        z = np.load(cache / f"{sc}-{b}.npy", allow_pickle=False, mmap_mode="r")[
            c // 4096 - 1
        ]
        if file_digest(z) != man[sc]["windows"][key]["sha256"]:
            raise ValueError((sc, key))
        result["pointings"][sc] = detect_shape(z, df, dt, library)
    for length in (2, 4, 8, 16):
        seed = int.from_bytes(
            hashlib.sha256(f"20261213:{key}:{length}".encode()).digest()[:8], "big"
        )
        for amp in (2, 4, 8):
            arr, truth = inject(z, df, dt, seed, length, amp)
            fit = detect_shape(arr, df, dt, library)
            fit.update(match(fit, truth, len(arr), dt, df))
            result["injections"].append(dict(seed=seed, truth=truth, fit=fit))
    write(out / (key + ".json"), result)
    return key


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("band", choices=["C", "X", "Ci", "Xi"])
    a.add_argument("--cache", type=Path, required=True)
    a.add_argument("--work", type=Path, required=True)
    a.add_argument("--library", type=Path, required=True)
    a.add_argument("--workers", type=int, default=2)
    opt = a.parse_args()
    man = read(
        HERE
        / ("samples.json" if opt.band == "C" else f"samples-{opt.band.lower()}.json")
    )
    keys = sorted(next(iter(man.values()))["windows"])
    opt.work.mkdir(exist_ok=True, parents=True)
    with ProcessPoolExecutor(opt.workers) as pool:
        for key in pool.map(
            run, [(k, opt.band, opt.cache, opt.work, opt.library) for k in keys]
        ):
            print(key, flush=True)
