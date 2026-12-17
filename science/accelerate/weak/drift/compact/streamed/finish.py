"""Experimental FFT closure with unchanged export and replay semantics."""

import ctypes as ct
import subprocess
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from engine import arr
from reference import N
from tiles import Tiled

HERE = Path(__file__).resolve().parent


class Finish(Tiled):
    def __init__(self, tmp):
        super().__init__(tmp)
        so = tmp / "final.so"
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
                str(HERE / "finish.cpp"),
                "-lOpenCL",
                "-o",
                str(so),
            ],
            check=True,
        )
        self.native = ct.CDLL(str(so.resolve()))
        self.native.integrated.argtypes = self.lib.tiled.argtypes
        self.native.planes.argtypes = [
            ct.c_char_p,
            arr(np.int8, 2),
            ct.c_int,
            arr(np.int32, 1),
            ct.c_int,
            arr(np.float32, 2),
        ]
        self.reference = SimpleNamespace(
            lib=self.lib, source=self.source, base=self.base
        )
        self.lib = SimpleNamespace(tiled=self.native.integrated)
        self.source += b"\n" + (HERE / "tail.cl").read_bytes()

    def baseline(self, raw, expand=True):
        return Tiled.compute(self.reference, raw, 3, expand)

    def planes(self, raw, mode, steps):
        if raw.shape != (N, 4) or raw.dtype != np.int8 or not raw.flags.c_contiguous:
            raise ValueError("Invalid input shape")
        rates = np.ascontiguousarray(steps, dtype=np.int32)
        if (
            rates.ndim != 1
            or not 1 <= len(rates) <= 33
            or not np.array_equal(steps, rates)
        ):
            raise ValueError("Invalid rates")
        if mode not in range(8):
            raise ValueError("Invalid mode")
        out = np.empty((len(rates), N), np.float32)
        if self.native.planes(self.source, raw, mode, rates, len(rates), out):
            raise RuntimeError("Could not read the full powers")
        return out
