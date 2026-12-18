"""A second integration for *additional* estimates. No access to injection truth."""

import ctypes as ct
import subprocess
from pathlib import Path

import numpy as np
from extension import ensure

PAD = 1024
LIMIT = 160
RADII = (512, 1024)
OFF = np.arange(-3, 4)
STEPS = np.arange(-LIMIT, LIMIT + 1)


def build(tmp):
    lib = tmp / "project.so"
    subprocess.run(
        [
            "g++",
            "-std=c++17",
            "-Wall",
            "-Wextra",
            "-O3",
            "-march=native",
            "-fopenmp-simd",
            "-fPIC",
            "-shared",
            str(Path(__file__).with_name("project.cpp")),
            "-lfftw3f",
            "-o",
            str(lib),
        ],
        check=True,
    )
    fn = ct.CDLL(str(lib.resolve())).project
    arr = np.ctypeslib.ndpointer
    rw = "C_CONTIGUOUS,WRITEABLE"
    fn.argtypes = [
        ct.c_int,
        ct.c_int,
        arr(np.int8, 2, flags="C_CONTIGUOUS"),
        arr(np.complex64, 1, flags=rw),
        arr(np.complex128, 2, shape=(len(STEPS), 2 * PAD + 1), flags="C_CONTIGUOUS"),
        arr(np.int32, 3, flags="C_CONTIGUOUS"),
        arr(np.float64, 1, flags=rw),
        arr(np.float64, 5, flags=rw),
    ]
    fn.restype = ct.c_int
    return fn


def weights():
    t2 = (np.arange(32768) / 32768 - 0.5) ** 2
    ix = -np.arange(-PAD, PAD + 1)
    return np.stack(
        [np.fft.fft(np.exp(-1j * np.pi * r * t2), norm="forward")[ix] for r in STEPS]
    )


def seeds(long, half, bins):
    ensure(
        long.ndim == 2 and long.shape == half.shape and long.shape[0] == 3,
        "Seed geometry",
    )
    _, k, r = np.stack((long, half), axis=2)
    ensure(
        np.isfinite(k).all()
        and np.isfinite(r).all()
        and (k >= 0).all()
        and (2 * k < bins).all()
        and (np.abs(r) <= 40).all()
        and (r == np.rint(r)).all()
        and (k[:, 0] % 1 == 0).all()
        and (k[:, 1] % 1 == 0.5).all(),
        "Bad seed",
    )
    return np.ascontiguousarray(np.stack([2 * k + r, 4 * r], axis=-1), dtype=np.int32)


def project(raw, long, half, fn, h):
    n = len(raw)
    groups = long.shape[-1]
    ensure(
        raw.shape == (n, 4)
        and raw.dtype == np.int8
        and raw.flags.c_contiguous
        and groups > 0
        and n % groups == 0
        and n <= 200000000
        and groups <= 100000,
        "Input geometry",
    )
    bins = n // groups
    anchors = seeds(long, half, bins)
    scores = np.zeros((2, groups, 2, len(OFF), len(OFF)))
    total = np.zeros(groups)
    scratch = np.empty(n + 2 * PAD, "c8")
    ensure(
        fn(n, groups, raw, scratch, h, anchors, total, scores) == 0, "Projection failed"
    )
    del scratch
    ensure(
        np.isfinite(scores).all() and np.isfinite(total).all() and (total > 0).all(),
        "Invalid powers",
    )
    mean = total / (bins * n)
    freq = anchors[:, :, 0, None, None] + OFF
    rate = anchors[:, :, 1, None, None] + OFF[:, None]
    mask = (freq >= 0) & (freq < bins) & (np.abs(rate) <= LIMIT)
    safe = np.clip(rate + LIMIT, 0, 2 * LIMIT)
    out = []
    for rad, plane in zip(RADII, scores, strict=True):
        energy = (np.abs(h[:, PAD - rad : PAD + rad + 1]) ** 2).sum(axis=1)
        plane /= (total / bins)[:, None, None, None] * energy[safe]
        plane[~mask] = -1
        a = plane.reshape(groups, -1)
        row = np.arange(groups)
        which = a.argmax(axis=1)
        s, i, k = np.unravel_index(which, plane.shape[1:])
        power = a[row, which]
        fit = np.stack([power, freq[row, s, 0, k], rate[row, s, i, 0]])
        fit[:, power <= 0] = 0
        out.append(fit)
    summary = {
        "trials_including_repeats": int(mask.sum()),
        "empty": int((~mask.any(axis=(1, 2, 3))).sum()),
    }
    return np.stack(out), mean, summary


def combine(pair):
    ensure(
        pair.ndim == 3 and pair.shape[:2] == (2, 3) and np.isfinite(pair).all(),
        "Bad pair",
    )
    agrees = (pair[0, 1:] == pair[1, 1:]).all(axis=0)
    out = pair.min(axis=0)
    out[:, ~agrees] = 0
    return out, int((~agrees).sum())
