"""Full, independent, double-phase NumPy reference on the archived voltage data."""

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from raw_channel import RATE
from voltage import iq, load

N = 41943040
WINDOW = 4096
GROUPS = N // WINDOW
T = N / RATE
UNITS = np.arange(-16, 17, 2)
ZERO = len(UNITS) // 2


def digest(x):
    return hashlib.sha256(x).hexdigest()


def cpu(raw):
    n = len(raw)
    if raw.shape != (n, 4) or raw.dtype != np.int8:
        raise ValueError("Invalid input")
    out = np.empty((len(UNITS), n), dtype=np.float64)
    t2 = (np.arange(n, dtype=float) / n - 0.5) ** 2
    for i, rate in enumerate(UNITS):
        start = time.perf_counter()
        if rate:
            phi = (-np.pi * float(rate)) * t2
            phasor = np.empty(n, dtype="c8")
            np.cos(phi, out=phasor.real)
            np.sin(phi, out=phasor.imag)
            del phi
        for pol in (0, 1):
            z = iq(raw, pol)
            if rate:
                z *= phasor
            a = np.fft.fft(z)
            del z
            power = np.abs(a) ** 2 / n
            del a
            if pol:
                out[i] += power
            else:
                out[i] = power
            del power
        if rate:
            del phasor
        print(int(rate), round(time.perf_counter() - start, 3), flush=True)
    return out


def summary(y):
    """Keep actual indices of all test crossings, plus per-window peaks."""
    if y.shape != (len(UNITS), N):
        raise ValueError("Wrong bank size")
    store = {}
    power = np.empty((len(UNITS), GROUPS), dtype="f8")
    index = np.empty_like(power, dtype="i4")
    for j, row in enumerate(y):
        if not np.isfinite(row).all() or row.min() < 0:
            raise ValueError("Invalid power")
        x = row.reshape(GROUPS, WINDOW)
        power[j] = x.max(axis=1)
        index[j] = x.argmax(axis=1)
        cut = 10 * row.mean(dtype=float)
        store[f"cut{j}"] = cut
        store[f"above{j}"] = np.flatnonzero(row > cut)
        store[f"peak{j}"] = row.argmax()
    return dict(
        store,
        index=index,
        power=power,
        mean=y[ZERO].reshape(GROUPS, WINDOW).mean(axis=1, dtype=float),
    )


def run(folder, out):
    out.mkdir(exist_ok=False, parents=True)
    started = time.perf_counter()
    x = load(folder)
    read_s = time.perf_counter() - started
    y = cpu(x)
    elapsed = time.perf_counter() - started
    details = summary(y)
    np.savez(out / "reference.npz", **details)
    stats = {
        "seconds": elapsed,
        "load": read_s,
        "raw_hash": digest(x),
        "units": UNITS.tolist(),
        "spacing_hz": 1 / T,
        "drifts_hz_s": (UNITS / T**2).tolist(),
        "bins": int(y.size),
        "crossings": [len(details[f"above{j}"]) for j in range(len(UNITS))],
        "output_sha256": digest(y),
        "script_sha256": digest(Path(__file__).read_bytes()),
    }
    (out / "time.json").write_text(json.dumps(stats, indent=2) + "\n")
    print(json.dumps(stats), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    run(a.folder, a.out)
