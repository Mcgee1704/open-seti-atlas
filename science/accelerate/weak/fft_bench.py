"""Full, unpadded voltage transforms on the same interleaved int8 input."""

import argparse
import ctypes as ct
import json
import subprocess
import time
from pathlib import Path

import numpy as np
from voltage import CENTER, iq, load

HERE = Path(__file__).resolve().parent


def host(x):
    power = np.zeros(len(x), "f8")
    for pol in (0, 1):
        a = np.fft.fft(iq(x, pol))
        power += (np.abs(a) ** 2) / len(x)
        del a
    return power


def compile_lib(out):
    so = out / "fft.so"
    subprocess.run(
        [
            "g++",
            "-O3",
            "-std=c++17",
            "-fPIC",
            "-shared",
            "-Wall",
            "-Wextra",
            "-I/opt/cuda/include",
            str(HERE / "fft.cpp"),
            "-lOpenCL",
            "-o",
            str(so),
        ],
        check=True,
    )
    lib = ct.CDLL(str(so.resolve()))
    lib.transform.argtypes = [
        ct.c_int,
        ct.c_char_p,
        np.ctypeslib.ndpointer(np.int8, ndim=2, flags="C_CONTIGUOUS"),
        np.ctypeslib.ndpointer(np.float32, ndim=1, flags="C_CONTIGUOUS"),
    ]
    return lib


def accelerated(x, lib):
    if x.shape != (len(x), 4):
        raise ValueError("Invalid IQ samples")
    y = np.empty(len(x), "f4")
    if lib.transform(len(x), (HERE / "fft.cl").read_bytes(), x, y):
        raise RuntimeError("Transform failed")
    return y


def compare(a, b):
    if a.shape != b.shape or not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError("Incomplete output")
    limit = 10 * a.mean()
    above = a > limit
    found = b.astype("f8") > limit
    rms = float(np.linalg.norm(a - b) / np.linalg.norm(a))
    return {
        "rms_relative": rms,
        "maximum_absolute": float(np.max(abs(a - b))),
        "cut": float(limit),
        "crossings": int(above.sum()),
        "lost": int((above & ~found).sum()),
        "extra": int((found & ~above).sum()),
        "same_peak": bool(a.argmax() == b.argmax()),
        "accepted": bool(
            rms < 1e-4 and a.argmax() == b.argmax() and np.array_equal(above, found)
        ),
    }


def inject_i8(x):
    # Quantize the separate two-line regression test to the device input representation.
    n = len(x)
    out = x.copy()
    for i in range(0, n, 2**20):
        rows = out[i : i + 2**20]
        t = np.arange(i, i + len(rows)) / n
        z = sum(np.exp(2j * np.pi * (CENTER * 40 + k) * t) for k in (-5, 5))
        y = rows.astype("f4").view("c8")
        y += z[:, None] * 1.0
        rows[:] = np.clip(np.rint(y.view("f4")), -128, 127).astype("i1")
    return out


def main(folder, out):
    out.mkdir(exist_ok=True, parents=True)
    lib = compile_lib(out)
    x = load(folder)
    dev = x[: 5 * 2**18]
    checked = compare(host(dev), accelerated(dev, lib))
    print("short check", checked, flush=True)
    if not checked["accepted"]:
        raise ValueError("Short check failed")
    del dev, x
    report = {"short_check": checked, "trials": []}
    for order in (("cpu", "gpu"), ("gpu", "cpu")):
        stats = {"order": order}
        result = {}
        for name in order:
            t = time.perf_counter()
            x = load(folder)
            mid = time.perf_counter()
            result[name] = host(x) if name == "cpu" else accelerated(x, lib)
            end = time.perf_counter()
            stats[name] = {
                "verify_and_load": mid - t,
                "transform": end - mid,
                "total": end - t,
            }
            del x
        stats["check"] = compare(result["cpu"], result["gpu"])
        stats["speedup"] = stats["cpu"]["total"] / stats["gpu"]["total"]
        report["trials"].append(stats)
        print(stats, flush=True)
        del result
    y = inject_i8(load(folder))
    a = host(y)
    b = accelerated(y, lib)
    report["injected"] = compare(a, b)
    c = 40 * CENTER
    for name, p in (("cpu", a), ("gpu", b)):
        report["injected"][name + "_offsets"] = sorted(
            (np.argsort(p[c - 19 : c + 20])[-2:] - 19).tolist()
        )
    print(report["injected"], flush=True)
    (out / "compare.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("out", type=Path)
    opt = p.parse_args()
    main(opt.folder, opt.out)
