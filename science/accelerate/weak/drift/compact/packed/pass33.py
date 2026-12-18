"""Bound the working set by processing one CPU drift plane at a time."""

import csv
import ctypes as ct
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
from cold_io import cold, validate_io
from columns import export
from input_order import checked
from reference import GROUPS, UNITS, WINDOW, N, digest
from tiles import ODD


def require(ok, why):
    if not ok:
        raise ValueError(why)


def compile_cpu(tmp):
    lib = tmp / "stream_cpu.so"
    subprocess.run(
        [
            "g++",
            "-std=c++17",
            "-Wall",
            "-Wextra",
            "-O3",
            "-march=native",
            "-fPIC",
            "-shared",
            str(Path(__file__).with_name("stream_cpu.cpp")),
            "-lfftw3f",
            "-o",
            str(lib),
        ],
        check=True,
    )
    fn = ct.CDLL(str(lib.resolve())).plane
    arr = np.ctypeslib.ndpointer
    rw = "C_CONTIGUOUS,WRITEABLE"
    fn.argtypes = [
        ct.c_int,
        ct.c_int,
        arr(np.int8, 2, flags="C_CONTIGUOUS"),
        arr(np.complex64, 1, flags=rw),
        arr(np.float64, 1, flags=rw),
    ]
    fn.restype = ct.c_int
    return fn


def compute(fn, raw, rate, buf, out):
    n = len(raw)
    require(
        raw.shape == (n, 4)
        and buf.shape == out.shape == (n,)
        and n <= 100000000
        and -16 <= rate <= 16,
        "Input shape",
    )
    require(
        fn(n, int(rate), raw, buf, out) == 0
        and np.isfinite(out).all()
        and (out >= 0).all(),
        "FFT failed",
    )


def small(fn):
    rng = np.random.default_rng(181217)
    n = 4096 * 5
    raw = rng.integers(-128, 128, (n, 4), dtype=np.int8)
    iq = raw.astype(float).view(np.complex128)
    buf = np.empty(n, "c8")
    out = np.empty(n, float)
    worst = 0.0
    for rate in range(-16, 17):
        compute(fn, raw, rate, buf, out)
        phi = np.exp(-1j * np.pi * rate * (np.arange(n) / n - 0.5) ** 2)
        ref = (np.abs(np.fft.fft(iq * phi[:, None], axis=0)) ** 2).sum(axis=1) / n
        err = float(np.max(abs(ref - out)) / np.max(ref))
        require(
            err < 2e-6 and np.array_equal(ref > 10 * ref.mean(), out > 10 * out.mean()),
            "Power mismatch",
        )
        worst = max(worst, err)
    return worst


def process(fn, folder, dest):
    start = time.perf_counter()
    x, sha = checked(folder, "extent")
    loaded = time.perf_counter()
    buf = np.empty(N, "c8")
    out = np.empty(N, dtype=float)
    data = {
        "power": np.empty((len(UNITS), GROUPS)),
        "index": np.empty((len(UNITS), GROUPS), "i4"),
    }
    odd = {
        "peak": np.empty((len(ODD), GROUPS)),
        "at": np.empty((len(ODD), GROUPS), "i4"),
    }
    for extra, rates in enumerate([UNITS, ODD]):
        for i, rate in enumerate(rates):
            compute(fn, x, rate, buf, out)
            v = out.reshape(GROUPS, WINDOW)
            if extra:
                odd["peak"][i] = v.max(axis=1)
                odd["at"][i] = v.argmax(axis=1)
            else:
                data["index"][i] = v.argmax(axis=1)
                data["power"][i] = v.max(axis=1)
                cut = 10 * out.mean()
                data[f"cut{i}"] = cut
                data[f"above{i}"] = np.flatnonzero(out > cut)
                data[f"peak{i}"] = out.argmax()
                if rate == 0:
                    zero = out.copy()
                    data["mean"] = v.mean(axis=1)
            print(int(rate), round(time.perf_counter() - start, 3), flush=True)
    done = time.perf_counter()
    _, events, count = export(dest, data, odd)
    stop = time.perf_counter()
    return {
        "input": sha,
        "events": events,
        "flags": count,
        "read_s": loaded - start,
        "compute_s": done - loaded,
        "write_s": stop - done,
        "seconds": stop - start,
    }, zero


def columns(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def audit(dest, ref):
    exact = True
    report = {}
    with (
        np.load(dest / "maxima.npz", allow_pickle=False) as a,
        np.load(ref / "maxima.npz", allow_pickle=False) as b,
    ):
        for i in range(len(UNITS)):
            for name in ["above", "peak"]:
                same = np.array_equal(a[name + str(i)], b[name + str(i)])
                exact &= same
        report["crossing_indices_and_global_peaks_equal"] = exact
        for key in ["index", "locations"]:
            report[key + "_changed"] = int((a[key] != b[key]).sum())
        for key in ["power", "extra", "mean"]:
            report[key + "_max_relative_error"] = float(
                np.max(np.abs(a[key] - b[key]) / np.maximum(1e-20, b[key]))
            )
    require((dest / "crossings.csv").is_file(), "Missing event file")
    report["identical_crossings"] = (dest / "crossings.csv").read_bytes() == (
        ref / "crossings.csv"
    ).read_bytes()
    for path in ["ledger.csv", "windows.csv"]:
        a, b = columns(dest / path), columns(ref / path)
        require(len(a) == len(b) == GROUPS, "Missing windows")
        report[path] = {
            key: sum(u[key] != v[key] for u, v in zip(a, b, strict=True))
            for key in a[0]
            if key not in {"zero_score", "bank_score", "score_33"}
        }
        if path == "ledger.csv":
            report["priorities"] = sum(int(row["original_priority"]) for row in a)
            report["lost"] = sum(
                int(row["combined"]) and not int(cur["combined"])
                for cur, row in zip(a, b, strict=True)
            )
            report["changed_flagged_bins"] = sum(
                int(row["combined"]) and row["bin_33"] != cur["bin_33"]
                for cur, row in zip(a, b, strict=True)
            )
    return report


def run(folder, ref, dest):
    dest.mkdir(exist_ok=False)
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        fn = compile_cpu(Path(tmp))
        err = small(fn)
        io, (record, zero) = cold(folder, lambda: process(fn, folder, dest))
    validate_io(io)
    record["io"] = io
    record["zero"] = digest(zero)
    record["small_max_error_over_peak"] = err
    record["audit"] = audit(dest, ref)
    with (dest / "checked.json").open("x") as out:
        json.dump(record, out, indent=2, allow_nan=False)
    print(record)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
