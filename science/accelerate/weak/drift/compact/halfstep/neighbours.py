"""Evaluate two half-bin offsets per rate maximum, preserving the original bank."""

import ctypes as ct
import subprocess
import time
from pathlib import Path

import numpy as np

STEPS = np.arange(-40, 41)
RADII = (128, 512)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def build(folder):
    library = folder / "neighbours.so"
    subprocess.run(
        [
            "g++",
            "-std=c++17",
            "-O3",
            "-march=native",
            "-Wall",
            "-Wextra",
            "-fopenmp-simd",
            "-fPIC",
            "-shared",
            str(Path(__file__).with_name("kernel.cpp")),
            "-o",
            str(library),
        ],
        check=True,
    )
    native = ct.CDLL(str(library.resolve())).accumulate
    arr = np.ctypeslib.ndpointer
    native.argtypes = [
        arr(np.complex64, 1, flags="C_CONTIGUOUS"),
        ct.c_int,
        ct.c_int,
        ct.c_int,
        arr(np.complex128, 2, flags="C_CONTIGUOUS"),
        ct.c_int,
        arr(np.int32, 2, flags="C_CONTIGUOUS"),
        ct.c_int,
        arr(np.float64, 3, flags="C_CONTIGUOUS,WRITEABLE"),
    ]
    native.restype = ct.c_int
    return native


def coefficients(radius):
    # For bin k use sum_m X(k+m) * FFT(chirp)(-m).
    t2 = (np.arange(32768, dtype=float) / 32768 - 0.5) ** 2
    offsets = -np.arange(-radius, radius + 1)
    w = np.stack(
        [
            np.fft.fft(np.exp(-1j * np.pi * r * t2), norm="forward")[offsets]
            for r in STEPS
        ]
    )
    return np.ascontiguousarray(w / np.linalg.norm(w, axis=1)[:, None])


def half_fft(raw, pol):
    n = len(raw)
    x = np.empty(n, "c8")
    for start in range(0, n, 2**19):
        block = (
            raw[start : start + 2**19, 2 * pol : 2 * pol + 2]
            .astype("f4")
            .view("c8")
            .ravel()
        )
        phase = np.arange(start, start + len(block), dtype=float) * (-np.pi / n)
        x[start : start + len(block)] = block * np.exp(1j * phase)
    return np.fft.fft(x).astype("c8", copy=False)


def compute(raw, at, width, mean, native):
    n = len(raw)
    require(
        width > 0 and n % width == 0 and raw.shape == (n, 4) and raw.dtype == np.int8,
        "IQ channel",
    )
    groups = n // width
    require(
        at.shape == (len(STEPS), groups)
        and np.issubdtype(at.dtype, np.integer)
        and np.min(at) >= 0
        and np.max(at) < width,
        "Peak offsets",
    )
    require(
        mean.shape == (groups,) and np.all(np.isfinite(mean)) and np.min(mean) > 0,
        "Local means",
    )
    at = np.ascontiguousarray(at, dtype=np.int32)
    timing = {}
    start = time.perf_counter()
    kernels = {r: coefficients(r) for r in RADII}
    outputs = {r: np.zeros((*at.shape, 2), dtype=float) for r in RADII}
    timing["prepare_s"] = time.perf_counter() - start
    for pol in range(2):
        t = time.perf_counter()
        spectrum = half_fft(raw, pol)
        timing[f"fft_{pol}_s"] = time.perf_counter() - t
        for r in RADII:
            t = time.perf_counter()
            guarded = np.pad(spectrum, r, mode="wrap")
            require(
                native(
                    guarded, n, width, groups, kernels[r], r, at, len(STEPS), outputs[r]
                )
                == 0,
                "Convolution",
            )
            del guarded
            timing[f"r{r}_{pol}_s"] = time.perf_counter() - t
        del spectrum
    for v in outputs.values():
        v /= mean[None, :, None]
        require(np.isfinite(v).all() and (v >= 0).all(), "Invalid score")
    timing["total_s"] = time.perf_counter() - start
    return outputs, timing


def winner(scores, at):
    require(scores.shape == (*at.shape, 2) and len(at) == 81, "Score geometry")
    g = np.arange(at.shape[1])
    i, side = np.divmod(scores.transpose(1, 0, 2).reshape(len(g), -1).argmax(axis=1), 2)
    return np.stack((scores[i, g, side], at[i, g] + side - 0.5, STEPS[i]))


def combine(low, high):
    result = high.copy()
    agree = (low[1:] == high[1:]).all(axis=0)
    result[0] = np.where(agree, np.minimum(low[0], high[0]), 0.0)
    return result
