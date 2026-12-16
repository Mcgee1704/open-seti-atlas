"""Resident drift reduction with a checked replay on overflow or numerical ambiguity."""

import ctypes as ct
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from gpu import GPU
from overlap import pipeline
from reference import UNITS, WINDOW, ZERO, N, summary

PEAK = np.dtype([("total", "f8"), ("peak", "f4"), ("at", "i4")], align=True)
CAP = 8192


def make_summary(peaks, indices, cuts, zero):
    if not np.isfinite(zero).all() or zero.min() < 0:
        raise ValueError("Invalid uncorrected plane")
    power = peaks["peak"].astype(float)
    index = peaks["at"].copy()
    if not np.isfinite(power).all() or index.min() < 0 or index.max() >= WINDOW:
        raise ValueError("Invalid reduction")
    means = zero.reshape(-1, WINDOW).mean(axis=1, dtype=float)
    stat = {"power": power, "index": index, "mean": means}
    for j in range(len(UNITS)):
        loc = indices[j]
        count = int(loc[0])
        if not (0 <= count <= len(loc) - 2) or loc[1]:
            raise ValueError("Unresolved threshold or overflow")
        keys = np.sort(loc[2 : 2 + count].astype("i8"))
        if len(keys) and (
            keys[0] < 0 or keys[-1] >= len(zero) or np.any(np.diff(keys) <= 0)
        ):
            raise ValueError("Invalid crossing list")
        if not np.array_equal(
            np.unique(keys // WINDOW), np.flatnonzero(power[j] > cuts[j])
        ):
            raise ValueError("Incomplete crossing list")
        k = int(power[j].argmax())
        stat[f"above{j}"] = keys
        stat[f"peak{j}"] = k * WINDOW + int(index[j, k])
        stat[f"cut{j}"] = cuts[j]
    return stat


def arr(dtype, ndim):
    return np.ctypeslib.ndpointer(dtype, ndim=ndim, flags="C_CONTIGUOUS")


class Compact:
    def __init__(self, out):
        self.full = GPU(out)
        so = out / "reduce.so"
        subprocess.run(
            [
                "g++",
                "-O3",
                "-shared",
                "-fPIC",
                "-std=c++17",
                "-Wall",
                "-Wextra",
                "-I/opt/cuda/include",
                str(HERE / "reduce.cpp"),
                "-lOpenCL",
                "-o",
                str(so),
            ],
            check=True,
        )
        self.lib = ct.CDLL(str(so.resolve()))
        self.source = self.full.source + b"\n" + (HERE / "reduce.cl").read_bytes()
        self.lib.scan.argtypes = [
            ct.c_char_p,
            ct.c_int,
            arr(np.int8, 2),
            ct.c_int,
            ct.c_int,
            arr(PEAK, 2),
            arr(np.int32, 2),
            arr(np.float64, 1),
            arr(np.float32, 1),
            ct.POINTER(ct.c_uint64),
        ]
        self.lib.test_plane.argtypes = [
            ct.c_char_p,
            ct.c_int,
            arr(np.float32, 1),
            ct.c_int,
            arr(PEAK, 1),
            arr(np.int32, 1),
        ]

    def probe(self, values, cap):
        n = len(values)
        peaks = np.empty(n // WINDOW, dtype=PEAK)
        ids = np.zeros(cap + 2, dtype="i4")
        code = self.lib.test_plane(self.source, n, values, cap, peaks, ids)
        return code, peaks, ids

    def compute(self, x, variant, capacity=CAP):
        n = len(x)
        if x.shape != (n, 4) or not (
            40960 <= n <= N
            and n % WINDOW == 0
            and n % 5 == 0
            and not (n // 5 & (n // 5 - 1))
        ):
            raise ValueError("Invalid voltage shape")
        if variant not in (0, 1, 2) or not 1 <= capacity <= CAP:
            raise ValueError("Unexpected configuration")
        z = np.empty(n, dtype="f4")
        peaks = np.empty((len(UNITS), n // WINDOW), dtype=PEAK)
        ids = np.empty((len(UNITS), capacity + 2), dtype="i4")
        cuts = np.empty(len(UNITS), dtype="f8")
        size = ct.c_uint64()
        t = time.perf_counter()
        code = self.lib.scan(
            self.source, n, x, variant, capacity, peaks, ids, cuts, z, ct.byref(size)
        )
        info = {
            "mode": variant,
            "transfer": size.value,
            "fallback": None,
            "device_s": time.perf_counter() - t,
        }
        if code in (2, 3):
            info["fallback"] = "capacity" if code == 2 else "rounding"
            y = self.full.run(x)
            info["transfer"] += y.nbytes
            return y[ZERO].copy(), summarize(y), info
        if code:
            raise ValueError(f"OpenCL failure or invalid powers ({code})")
        return z, make_summary(peaks, ids, cuts, z), info

    def run(self, folder, variant):
        return pipeline(folder, lambda x: self.compute(x, variant))


def summarize(y):
    """Call the original summary for full data. Development segments have fewer windows."""
    if y.shape == (len(UNITS), N):
        return summary(y)
    if y.ndim != 2 or len(y) != len(UNITS) or not np.isfinite(y).all():
        raise ValueError("Bad planes")
    x = y.reshape(len(UNITS), -1, WINDOW)
    out = {
        "power": x.max(axis=2).astype(float),
        "index": x.argmax(axis=2).astype("i4"),
        "mean": x[ZERO].mean(axis=1, dtype=float),
    }
    for j, row in enumerate(y):
        cut = 10 * row.mean(dtype=float)
        out[f"peak{j}"] = row.argmax()
        out[f"above{j}"] = np.flatnonzero(row > cut)
        out[f"cut{j}"] = cut
    return out


def verify(data, truth, exact_peaks=True):
    for j in range(len(UNITS)):
        for key in ("above", "peak"):
            k = f"{key}{j}"
            if not np.array_equal(data[k], truth[k]):
                raise ValueError(f"{k} differs")
        k = f"cut{j}"
        if exact_peaks and not np.isclose(data[k], truth[k], rtol=2e-11, atol=0):
            raise ValueError(f"{k} differs")
    for key in ("index", "power", "mean") if exact_peaks else ("index",):
        if not np.array_equal(data[key], truth[key]):
            raise ValueError(
                f"Changed {key} ({np.count_nonzero(data[key] != truth[key])})"
            )
