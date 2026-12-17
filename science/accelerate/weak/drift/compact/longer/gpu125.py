"""Full, unpadded OpenCL rechannelization with local FFT tiles or basic stages."""

import ctypes as ct
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from engine import PEAK, arr
from extension import BINS, GROUPS, HERE, RATES, WIDTH, ensure


def source():
    weak = HERE.parents[2]
    fft = (weak / "fft.cl").read_text()
    old = "int k=i&(p-1);"
    ensure(fft.count(old) == 1, "Review stage indexing")
    # Later radices have p divisible by 5. A bit mask is invalid there.
    fft = fft.replace(old, "int k=i%p;")
    reduce = (HERE.parent / "reduce.cl").read_text()
    ensure(reduce.count("4096") == 3 and WIDTH == 6400, "Check reduction geometry")
    return "\n".join(
        [
            fft,
            (weak / "drift/bank.cl").read_text(),
            reduce.replace("4096", "6400"),
            (HERE.parent / "tiled/tile.cl").read_text(),
        ]
    ).encode()


class GPU125:
    def __init__(self, tmp):
        lib = Path(tmp) / "longbank.so"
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
                str(HERE / "bank125.cpp"),
                "-lOpenCL",
                "-o",
                str(lib),
            ],
            check=True,
        )
        self.lib = ct.CDLL(str(lib.resolve()))
        self.source = source()
        self.lib.observe125.argtypes = [
            ct.c_char_p,
            arr(np.int8, 2),
            ct.c_int,
            arr(np.int32, 1),
            ct.c_int,
            arr(PEAK, 2),
            ct.c_void_p,
        ]

    def run(self, raw, rates=RATES, tiled=True, full=False):
        ensure(
            raw.dtype == np.int8 and raw.shape == (BINS, 4) and raw.flags.c_contiguous,
            "Invalid input",
        )
        steps = np.ascontiguousarray(rates, dtype=np.int32)
        ensure(
            steps.ndim == 1
            and 1 <= len(steps) <= 81
            and np.array_equal(steps, rates)
            and np.all(abs(steps.astype(float)) <= 40),
            "Invalid grid",
        )
        ensure(not full or len(steps) == 1, "Select one plane for full output")
        peaks = np.empty((len(steps), GROUPS), PEAK)
        plane = np.empty(BINS, "f4") if full else None
        rc = self.lib.observe125(
            self.source,
            raw,
            len(steps),
            steps,
            int(tiled),
            peaks,
            plane.ctypes.data if full else None,
        )
        ensure(not rc, "GPU error")
        ensure(
            np.isfinite(peaks["total"]).all()
            and (peaks["total"] > 0).all()
            and np.isfinite(peaks["peak"]).all()
            and (peaks["peak"] >= 0).all()
            and (peaks["at"] >= 0).all()
            and (peaks["at"] < WIDTH).all(),
            "Bad result",
        )
        if full:
            y = plane.reshape(GROUPS, WIDTH)
            ensure(
                np.array_equal(y.max(axis=1), peaks["peak"][0])
                and np.array_equal(y.argmax(axis=1), peaks["at"][0])
                and np.allclose(
                    y.sum(axis=1, dtype=float), peaks["total"][0], rtol=1e-12, atol=0
                ),
                "Full transfer differs",
            )
            return peaks, plane
        return peaks
