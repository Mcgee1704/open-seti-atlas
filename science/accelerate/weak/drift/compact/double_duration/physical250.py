"""Independent double-precision checks on samples, with no chirp approximation."""

import json
import sys
import time
from pathlib import Path

import numpy as np
from coherent250 import combine
from extension import RATE, WIDTH, digest, ensure, read
from load_tail import observation
from paired250 import threshold


def direct(raw, k, r):
    n = len(raw)
    total = np.zeros(2, dtype=np.complex128)
    for start in range(0, n, 2**18):
        x = raw[start : start + 2**18].astype(float).view(np.complex128)
        i = start + np.arange(len(x), dtype=np.int64)
        cycles = (k * i % n) / n + 0.5 * r * (i / n - 0.5) ** 2
        total += np.exp(-2j * np.pi * cycles) @ x
    return float((np.abs(total) ** 2).sum() / n)


def spot(raw, pair, mean):
    fit, _ = combine(pair)
    scores, k, steps = fit
    near = np.argsort(np.abs(scores - threshold()))
    chosen = np.unique(
        [0, len(scores) - 1, scores.argmax(), abs(steps).argmax(), *near[:3]]
    )
    chosen = chosen[scores[chosen] > 0]
    ensure(len(chosen) >= 3, "Insufficient checks")
    disagreements = 0
    errors = []
    for j in chosen:
        exact = direct(raw, int(j * 2 * WIDTH + k[j]), int(steps[j])) / mean[j]
        disagreements += int((scores[j] > threshold()) != (exact > threshold()))
        errors.append(abs(scores[j] - exact))
    return {
        "checked": len(errors),
        "max_score_difference": float(max(errors)),
        "threshold_disagreements": disagreements,
    }


def two_tones(raw, offset=0.0):
    # Work in complex baseband mixed down by exactly sample_rate / 8.
    # This unitary operation allows accurate phase evaluation at large n.
    n = len(raw) // 2
    ensure(n % 8 == 0 and len(raw) == 2 * n, "Tone geometry")
    rms2 = 0.0
    block = 2**17
    for start in range(0, n, block):
        part = raw[start : min(start + block, n), :2].astype(float)
        rms2 += (part**2).sum()
    amplitude = 0.01 * np.sqrt(rms2 / n)
    mixer = np.exp(-2j * np.pi * np.arange(8) / 8)
    phases = np.array([1.0, 1j, -1.0, -1j])
    rows = []
    for scale in [1, 2]:
        length = scale * n
        # The same two physical frequencies on both prefixes.
        # Include two outside bins on each side so we can require local peaks.
        bins = np.arange(-2, scale + 3)
        dot = np.zeros((len(bins), len(phases)), dtype=np.complex128)
        for start in range(0, length, block):
            x = (
                raw[start : min(start + block, length), :2]
                .astype(float)
                .view(np.complex128)
                .ravel()
            )
            x.reshape(-1, 8)[:] *= mixer
            i = start + np.arange(len(x))
            step = np.exp(2j * np.pi * i / length)
            low = (
                amplitude * np.exp(2j * np.pi * offset * i / n) if offset else amplitude
            )
            test = (x + low)[:, None] + (low * step**scale)[:, None] * phases
            # Integer exponent evaluation using the exact test interval.
            basis = np.empty((len(bins), len(x)), dtype=np.complex128)
            basis[0] = step * step
            for z in range(1, len(bins)):
                basis[z] = basis[z - 1] * step.conjugate()
            dot += basis @ test
        power = np.abs(dot) ** 2 / length
        for phase, v in enumerate(power.T):
            peaks = np.flatnonzero((v[1:-1] > v[:-2]) & (v[1:-1] > v[2:])) + 1
            near_low = [k for k in peaks if abs(bins[k] - scale * offset) <= 0.5]
            near_high = [k for k in peaks if abs(bins[k] - scale * (1 + offset)) <= 0.5]
            depth = None
            if len(near_low) == 1 and len(near_high) == 1:
                a, b = near_low[0], near_high[0]
                if b - a > 1:
                    depth = float(10 * np.log10(min(v[a], v[b]) / min(v[a + 1 : b])))
            rows.append(
                {
                    "blocks": 125 * scale,
                    "phase_degrees": phase * 90,
                    "depth_db": depth,
                    "resolved": depth is not None and depth >= 6.0,
                }
            )
    return {"separation_hz": RATE / n, "offset_in_old_bins": offset, "trials": rows}


def main(first, more, sky):
    raw = observation(first, more, sky / "voltage")
    ensure(digest(raw) == read(sky / "fits" / "data.json")["input"], "Raw mismatch")
    meta = read(sky / "fits" / "data.json")
    with np.load(sky / "fits" / "data.npz", allow_pickle=False) as archive:
        pair, mean = archive["pair"], archive["mean"]
    ensure(
        digest(pair) == meta["pair"] and digest(mean) == meta["mean"],
        "Changed estimates",
    )
    result = {}
    for key, fn in (
        ("on_grid", lambda: two_tones(raw)),
        ("spot", lambda: spot(raw, pair, mean)),
        ("off_grid", lambda: two_tones(raw, 0.25)),
    ):
        start = time.perf_counter()
        result[key] = fn()
        print(key, round(time.perf_counter() - start, 2), result[key], flush=True)
        with (sky / (key + ".json")).open("x") as out:
            json.dump(result[key], out, allow_nan=False, indent=2)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
