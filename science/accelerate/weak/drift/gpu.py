"""Checked OpenCL bank, one transfer of the input, all powers returned."""

import argparse
import ctypes as ct
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from reference import GROUPS, HERE, UNITS, ZERO, N, cpu, digest, summary

sys.path.insert(0, str(HERE.parent))
from fft_bench import compare
from overlap import pipeline
from voltage import load


class GPU:
    def __init__(self, out):
        out.mkdir(exist_ok=True, parents=True)
        so = out / "bank.so"
        subprocess.run(
            [
                "g++",
                "-std=c++17",
                "-O3",
                "-shared",
                "-fPIC",
                "-Wall",
                "-Wextra",
                "-I/opt/cuda/include",
                str(HERE / "bank.cpp"),
                "-lOpenCL",
                "-o",
                str(so),
            ],
            check=True,
        )
        self.lib = ct.CDLL(str(so.resolve()))
        self.source = (
            (HERE.parent / "fft.cl").read_bytes()
            + b"\n"
            + (HERE / "bank.cl").read_bytes()
        )
        self.lib.bank.argtypes = [
            ct.c_int,
            ct.c_char_p,
            np.ctypeslib.ndpointer(np.int8, ndim=2, flags="C_CONTIGUOUS"),
            ct.c_int,
            np.ctypeslib.ndpointer(np.int32, ndim=1, flags="C_CONTIGUOUS"),
            ct.c_int,
            np.ctypeslib.ndpointer(np.float32, ndim=2, flags="C_CONTIGUOUS"),
        ]

    def run(self, x, merge=True, rates=UNITS):
        n = len(x)
        if (
            x.shape != (n, 4)
            or n < 10240
            or n > N
            or n % 5
            or ((n // 5) & (n // 5 - 1))
        ):
            raise ValueError("Invalid input shape")
        if not (1 <= len(rates) <= 257) or not np.array_equal(
            rates, np.asarray(rates, dtype=np.int32)
        ):
            raise ValueError("Invalid drift steps")
        steps = np.ascontiguousarray(rates, dtype=np.int32)
        y = np.empty((len(steps), n), "f4")
        if self.lib.bank(n, self.source, x, len(steps), steps, int(merge), y):
            raise RuntimeError("Transform failed")
        return y


def dev(gpu, folder, out):
    x = load(folder)[: 5 * 2**16]
    a = cpu(x)
    results = {}
    for merge in (False, True):
        b = gpu.run(x, merge)
        checks = [compare(u, v) for u, v in zip(a, b, strict=True)]
        results[str(merge)] = checks
        print(
            merge,
            max(r["rms_relative"] for r in checks),
            sum(r["lost"] + r["extra"] for r in checks),
            flush=True,
        )
    (out / "dev.json").write_text(json.dumps(results, indent=2))
    if not all(r["accepted"] for rows in results.values() for r in rows):
        raise ValueError("Short validation failed")


def check(y, ref, original):
    stat = summary(y)
    zero = compare(np.load(original, mmap_mode="r").astype("f8"), y[ZERO])
    planes = []
    for i, row in enumerate(y):
        cut = ref[f"cut{i}"].item()
        loc = np.flatnonzero(row.astype("f8") > cut)
        expected = ref[f"above{i}"]
        rel = np.linalg.norm(stat["power"][i] - ref["power"][i]) / np.linalg.norm(
            ref["power"][i]
        )
        planes.append(
            {
                "step": int(UNITS[i]),
                "crossings": len(expected),
                "lost": len(np.setdiff1d(expected, loc)),
                "extra": len(np.setdiff1d(loc, expected)),
                "same_peak": bool(stat[f"peak{i}"] == ref[f"peak{i}"]),
                "window_argmax_changes": int(
                    np.count_nonzero(stat["index"][i] != ref["index"][i])
                ),
                "rms_window_maxima": float(rel),
            }
        )
    return {
        "planes": planes,
        "zero": zero,
        "window_peaks": GROUPS * len(planes),
        "accepted": zero["accepted"]
        and all(
            r["same_peak"]
            and r["lost"] == r["extra"] == r["window_argmax_changes"] == 0
            and r["rms_window_maxima"] < 1e-4
            for r in planes
        ),
    }, stat


def trial(gpu, folder, out, refdir, original, merge, one):
    out.mkdir(exist_ok=False)
    t0 = time.perf_counter()
    rates = [0] if one else UNITS
    y = pipeline(folder, lambda x: gpu.run(x, merge, rates))
    duration = time.perf_counter() - t0
    if one:
        verdict = compare(np.load(original, mmap_mode="r").astype("f8"), y[0])
    else:
        with np.load(refdir / "reference.npz") as reference:
            verdict, stat = check(y, reference, original)
        np.savez(out / "summary.npz", **stat)
    meta = {
        "seconds": duration,
        "merge": merge,
        "planes": len(rates),
        "bins": int(y.size),
        "source_sha256": digest(gpu.source),
        "host_sha256": digest((HERE / "bank.cpp").read_bytes()),
        "power_sha256": digest(y),
        "check": verdict,
    }
    (out / "time.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(out, duration, verdict["accepted"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("root", type=Path)
    p.add_argument("mode", choices=("dev", "first", "reverse", "single"))
    opt = p.parse_args()
    w = opt.root
    gpu = GPU(w)
    if opt.mode == "dev":
        dev(gpu, opt.folder, w)
    else:
        if not all(
            r["accepted"]
            for rows in json.loads((w / "dev.json").read_bytes()).values()
            for r in rows
        ):
            raise ValueError("Check development run")
        for i, merge in enumerate(
            (True, False) if opt.mode == "reverse" else (False, True)
        ):
            trial(
                gpu,
                opt.folder,
                w / f"{opt.mode}-{i}",
                w / "cpu-a",
                w.parent / "export/power.npy",
                merge,
                opt.mode == "single",
            )
