"""Exact finite sinusoid responses over measured noise, using two fixed grids."""

import json
import sys
from pathlib import Path

import numpy as np
from extension import BINS, ensure, read
from load_tail import observation


def response(delta, n):
    # Geometric series in cycles over this interval, divided by n.
    return (
        np.exp(1j * np.pi * (1 - 1 / n) * delta) * np.sinc(delta) / np.sinc(delta / n)
    )


def background(raw, scale):
    n = len(raw) // 2 * scale
    block = 2**17
    mixer = np.exp(-2j * np.pi * np.arange(8) / 8)
    bins = np.arange(-4, 10) / 2
    z = np.zeros(len(bins), dtype=np.complex128)
    for start in range(0, n, block):
        part = (
            raw[start : min(start + block, n), :2]
            .astype(float)
            .view(np.complex128)
            .ravel()
        )
        part.reshape(-1, 8)[:] *= mixer
        step = np.exp(-1j * np.pi * (start + np.arange(len(part))) / n)
        # Accumulate raw Fourier coefficients directly at each half step.
        term = part * step.conj() ** 4
        for k in range(len(bins)):
            z[k] += term.sum()
            term *= step
    return bins, z / n


def valley(bins, v, start, end):
    peaks = np.flatnonzero((v[1:-1] > v[:-2]) & (v[1:-1] > v[2:])) + 1
    a = [k for k in peaks if abs(bins[k] - start) <= 0.5]
    b = [k for k in peaks if abs(bins[k] - end) <= 0.5]
    if len(a) == 1 and len(b) == 1 and b[0] - a[0] > 1:
        return float(10 * np.log10(min(v[a[0]], v[b[0]]) / min(v[a[0] + 1 : b[0]])))
    return None


def sweep(raw, checks):
    n = len(raw) // 2
    rms2 = sum(
        (raw[i : min(n, i + 2**17), :2].astype(float) ** 2).sum()
        for i in range(0, n, 2**17)
    )
    amp = 0.01 * np.sqrt(rms2 / n)
    out = {}
    verified = 0
    for scale in [1, 2]:
        bins, measured = background(raw, scale)
        rows = []
        for i in range(32):
            start = scale * i / 64
            end = start + scale
            values = np.zeros(3, dtype=int)
            for phase in range(16):
                tone = response(start - bins, n * scale) + np.exp(
                    2j * np.pi * phase / 16
                ) * response(end - bins, n * scale)
                power = np.abs(measured + amp * tone) ** 2
                depths = [valley(bins[k::2], power[k::2], start, end) for k in [0, 1]]
                valid = [v is not None and v >= 6 for v in depths]
                values += [*valid, any(valid)]
                if i in (0, 16) and phase % 4 == 0:
                    old = checks[i // 16]["trials"][(scale - 1) * 4 + phase // 4]
                    ensure(old["resolved"] == valid[0], "Earlier tone decision changed")
                    if old["depth_db"] is not None:
                        ensure(
                            depths[0] is not None
                            and abs(depths[0] - old["depth_db"]) < 1e-6,
                            "Valley mismatch",
                        )
                    verified += 1
            rows.append(values.tolist())
        out[str(125 * scale)] = {
            "offsets": rows,
            "sums": np.sum(rows, axis=0).tolist(),
            "minimum": np.min(rows, axis=0).tolist(),
        }
    return {
        "checks": verified,
        "columns": ["native", "shifted", "either"],
        "cases_per_duration": 512,
        "results": out,
    }


if __name__ == "__main__":
    first, more, tail, report, out = map(Path, sys.argv[1:])
    x = observation(first, more, tail)
    ensure(len(x) == 2 * BINS, "Duration")
    result = sweep(
        x, [read(report / name) for name in ["on_grid.json", "off_grid.json"]]
    )
    with out.open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
    print(result["checks"], [v["sums"] for v in result["results"].values()])
