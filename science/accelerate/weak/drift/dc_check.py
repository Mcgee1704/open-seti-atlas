"""Diagnostic decomposition of one near-zero candidate. No search decisions change."""

import csv
import json
import sys
from pathlib import Path

import numpy as np
from reference import UNITS, WINDOW, N, T
from voltage import iq, load


def project(data, bin_index, step):
    n = len(data)
    if n % 64:
        raise ValueError("Unexpected length")
    k = (bin_index + n // 2) % n - n // 2
    mean = data.mean(axis=0).view("c16")
    constant = np.zeros(2, dtype="c16")
    y = np.zeros_like(constant)
    for start in range(0, n, n // 64):
        block = data[start : start + n // 64]
        u = (start + np.arange(len(block), dtype="f8")) / n
        w = np.exp(-1j * np.pi * (2 * k * u + step * (u - 0.5) ** 2))
        constant += mean * w.sum()
        for pol in (0, 1):
            y[pol] += np.sum(w * iq(block, pol))

    def power(z):
        return float((np.abs(z) ** 2).sum() / n)

    return {
        "signed_bin": int(k),
        "voltage_mean_iq": mean.view("f8").tolist(),
        "power": power(y),
        "mean_only": power(constant),
        "residual": power(y - constant),
    }


def run(folder, root):
    with (root / "review/windows.csv").open() as f:
        extra = [
            r
            for r in csv.DictReader(f)
            if r["zero_flag"] == "0" and r["bank_strict"] == "1"
        ]
    if len(extra) != 1:
        raise ValueError("Expected the archived single added priority row")
    r = extra[0]
    j = int(r["window"])
    pos = int(r["bank_bin"])
    rate = float(r["bank_drift_hz_s"])
    step = round(rate * T * T)
    if step not in UNITS or pos // WINDOW != j or min(pos, N - pos) > 8:
        raise ValueError("Expected a candidate within eight bins of DC")
    result = project(load(folder), pos, step)
    with np.load(root / "review/all_windows.npz") as survey:
        scale = float(survey["mean"][j])
    score = result["power"] / scale
    if not np.isclose(score, float(r["bank_score"]), rtol=1e-5):
        raise ValueError("Direct projection disagrees")
    result.update(
        window=j,
        offset_hz=result["signed_bin"] / T,
        drift_hz_s=rate,
        original_score=score,
        residual_with_same_denominator=result["residual"] / scale,
        reduction_db=float(10 * np.log10(result["power"] / result["residual"])),
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
