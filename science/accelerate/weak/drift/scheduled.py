"""Time a fresh GPU session prepared concurrently with the local input read."""

import argparse
import ctypes as ct
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from reference import HERE, UNITS, N, digest

sys.path.insert(0, str(HERE.parent))
from fft_bench import accelerated, compare, compile_lib, host
from overlap import pipeline
from voltage import load


class Scheduled:
    def __init__(self, out):
        so = out / "scheduled.so"
        subprocess.run(
            [
                "g++",
                "-O3",
                "-shared",
                "-fPIC",
                "-Wall",
                "-Wextra",
                "-std=c++17",
                "-I/opt/cuda/include",
                str(HERE / "scheduled.cpp"),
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
        self.lib.prepare_session.restype = ct.c_void_p
        self.lib.prepare_session.argtypes = [ct.c_char_p]
        self.lib.close_session.argtypes = [ct.c_void_p]
        self.lib.close_session.restype = None
        self.lib.process.argtypes = [
            ct.c_void_p,
            np.ctypeslib.ndpointer(np.int8, shape=(N, 4), flags="C_CONTIGUOUS"),
            ct.c_int,
            np.ctypeslib.ndpointer(np.int32, ndim=1, flags="C_CONTIGUOUS"),
            np.ctypeslib.ndpointer(np.float32, ndim=2, flags="C_CONTIGUOUS"),
        ]

    def run(self, folder, bank=False):
        steps = np.array(UNITS if bank else [0], dtype=np.int32)
        with ThreadPoolExecutor(1) as pool:
            job = pool.submit(self.lib.prepare_session, self.source)

            def process(x):
                handle = job.result()
                if not handle:
                    raise RuntimeError("OpenCL preparation failed")
                y = np.empty((len(steps), N), "f4")
                if self.lib.process(handle, x, len(steps), steps, y):
                    raise RuntimeError("Transform failed")
                return y

            try:
                return pipeline(folder, process)
            finally:
                self.lib.close_session(job.result())


def measure(folder, root):
    out = root / "timing"
    out.mkdir(exist_ok=False)
    orig = compile_lib(out)
    g = Scheduled(out)
    old = root.parent / "export"
    expected = json.loads((old / "spectrum.json").read_bytes())["power_sha256"]
    y0 = np.load(old / "power.npy", mmap_mode="r")
    if digest(y0) != expected:
        raise ValueError("Saved spectrum changed")
    methods = {
        "cpu": lambda: host(load(folder)),
        "original": lambda: pipeline(folder, lambda x: accelerated(x, orig)),
        "scheduled": lambda: g.run(folder)[0],
    }
    order = [
        "cpu",
        "original",
        "scheduled",
        "scheduled",
        "original",
        "original",
        "scheduled",
        "cpu",
    ]
    with (out / "ledger.jsonl").open("x") as log:
        for method in order:
            t = time.perf_counter()
            y = methods[method]()
            row = {"method": method, "seconds": time.perf_counter() - t}
            if method == "cpu":
                row["check"] = compare(y, y0)
                row["accepted"] = row["check"]["accepted"]
            else:
                row["power_sha256"] = digest(y)
                row["accepted"] = row["power_sha256"] == expected
            log.write(json.dumps(row) + "\n")
            log.flush()
            print(row, flush=True)
            if not row["accepted"]:
                raise ValueError("Output changed")
            del y
        t = time.perf_counter()
        y = g.run(folder, bank=True)
        row = {
            "method": "scheduled_bank",
            "seconds": time.perf_counter() - t,
            "power_sha256": digest(y),
        }
        prior = json.loads((root / "first-1/time.json").read_bytes())
        row["accepted"] = (
            prior["check"]["accepted"] and row["power_sha256"] == prior["power_sha256"]
        )
        log.write(json.dumps(row) + "\n")
        print(row)
        if not row["accepted"]:
            raise ValueError("Drift bank changed")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("root", type=Path)
    opt = p.parse_args()
    measure(opt.folder, opt.root)
