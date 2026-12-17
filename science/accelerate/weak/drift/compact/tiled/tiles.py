"""Checked tiled FFT candidate for the original 80-block geometry."""

import ctypes as ct
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from engine import CAP, PEAK, Compact, arr, make_summary, summarize
from overlap import pipeline
from reference import GROUPS, WINDOW, ZERO, N

ODD = np.arange(-15, 16, 2)


class Tiled:
    def __init__(self, tmp):
        self.base = Compact(tmp)
        so = tmp / "tile.so"
        subprocess.run(
            [
                "g++",
                "-std=c++17",
                "-fPIC",
                "-shared",
                "-Wall",
                "-Wextra",
                "-O3",
                "-I/opt/cuda/include",
                str(HERE / "tile.cpp"),
                "-lOpenCL",
                "-o",
                str(so),
            ],
            check=True,
        )
        self.lib = ct.CDLL(str(so.resolve()))
        self.source = self.base.source + b"\n" + (HERE / "tile.cl").read_bytes()
        self.lib.tiled.argtypes = [
            ct.c_char_p,
            arr(np.int8, 2),
            ct.c_int,
            ct.c_int,
            arr(PEAK, 2),
            arr(np.int32, 2),
            arr(np.float64, 1),
            arr(np.float32, 1),
            ct.POINTER(ct.c_uint64),
            ct.c_void_p,
        ]

    def compute(self, raw, mode, expand=False, cap=CAP):
        if raw.shape != (N, 4) or raw.dtype != np.int8 or not raw.flags.c_contiguous:
            raise ValueError("Expected one contiguous dual-polarization channel")
        if mode not in range(8) or cap not in range(1, CAP + 1):
            raise ValueError("Invalid kernel or capacity")
        zero = np.empty(N, "f4")
        peaks = np.empty((17, GROUPS), PEAK)
        ids = np.empty((17, cap + 2), "i4")
        cuts = np.empty(17, "f8")
        size = ct.c_uint64()
        odd = np.empty((16, GROUPS), PEAK) if expand else None
        start = time.perf_counter()
        rc = self.lib.tiled(
            self.source,
            raw,
            mode,
            cap,
            peaks,
            ids,
            cuts,
            zero,
            ct.byref(size),
            odd.ctypes.data if expand else None,
        )
        info = {"mode": mode, "transfer": size.value, "fallback": None}
        if rc in (2, 3):
            info["fallback"] = "capacity" if rc == 2 else "rounding"
            y = self.base.full.run(raw)
            info["transfer"] += y.nbytes
            zero = y[ZERO].copy()
            data = summarize(y)
            del y
            if expand:
                y = self.base.full.run(raw, merge=False, rates=ODD).reshape(
                    16, GROUPS, WINDOW
                )
                info["transfer"] += y.nbytes
                odd["peak"] = y.max(axis=2)
                odd["at"] = y.argmax(axis=2)
                odd["total"] = y.sum(axis=2, dtype=float)
        elif rc:
            raise RuntimeError(f"OpenCL failed ({rc})")
        else:
            data = make_summary(peaks, ids, cuts, zero)
        if expand and not (
            np.isfinite(odd["total"]).all()
            and np.isfinite(odd["peak"]).all()
            and (odd["peak"] >= 0).all()
            and (odd["at"] >= 0).all()
            and (odd["at"] < WINDOW).all()
        ):
            raise ValueError("Invalid extra plane")
        info["device_and_summary_s"] = time.perf_counter() - start
        return zero, data, info, odd

    def run(self, folder, variant):
        return pipeline(folder, lambda x: self.compute(x, variant)[:3])
