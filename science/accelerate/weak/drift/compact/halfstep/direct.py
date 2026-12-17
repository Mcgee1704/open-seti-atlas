"""Full shifted reference on held-out narrow-band channels with no approximation."""

import json
import sys
import time
from pathlib import Path

import numpy as np
from blind import COUNT, FULL, PREFIX, inputs, observe
from neighbours import RADII, STEPS, build, compute, require, winner
from scoring import cutoff


def reference(raw, count):
    n = len(raw)
    iq = raw.astype(float).view(np.complex128)
    t2 = (np.arange(n, dtype=float) / n - 0.5) ** 2
    j = np.arange(count)
    at = np.empty((81, count), dtype=np.int32)
    peaks = np.empty_like(at, dtype=float)
    half = np.zeros((*at.shape, 2), dtype=float)
    for i, r in enumerate(STEPS):
        # Even bins are the unchanged grid, odd bins are exactly halfway.
        y = np.fft.fft(iq * np.exp(-1j * np.pi * r * t2)[:, None], n=2 * n, axis=0)
        power = ((np.abs(y) ** 2).sum(axis=1) / n).reshape(count, -1)
        native = power[:, ::2]
        if r == 0:
            mean = native.mean(axis=1)
        local = native.argmax(axis=1)
        at[i] = local
        peaks[i] = native[j, local]
        half[i, :, 1] = power[j, 2 * local + 1]
        ok = local > 0
        half[i, ok, 0] = power[j[ok], 2 * local[ok] - 1]
    pick = np.stack([np.full(count, 40), peaks.argmax(axis=0)])
    fit = np.stack([peaks[pick, j] / mean, at[pick, j], STEPS[pick]])
    return fit, half / mean[None, :, None], at, mean


def errors(a, b):
    return {
        "rms": float(np.sqrt(np.mean((a - b) ** 2))),
        "max": float(abs(a - b).max()),
        "threshold_disagreements": int(((a > cutoff()) != (b > cutoff())).sum()),
    }


def run(out):
    out.mkdir(exist_ok=False)
    native = build(out)
    for seed in range(17125300, 17125308):
        raw, signal, _ = inputs(seed)
        for tag, x in [("neg", raw), ("pos", signal)]:
            short = observe(x, PREFIX, 16)
            start = time.perf_counter()
            long, exact, at, mean = reference(x, COUNT)
            full_s = time.perf_counter() - start
            ref = winner(exact, at)
            approx, timing = compute(x, at, FULL // COUNT, mean, native)
            info = {
                "seconds_direct": full_s,
                "seconds_extra": timing["total_s"],
                "positions": int(2 * at.size - (at == 0).sum()),
            }
            data = {"short": short, "long": long, "exact": ref}
            for r in RADII:
                fits = winner(approx[r], at)
                data["r" + str(r)] = fits
                info[str(r)] = errors(approx[r], exact)
                info[str(r)]["fit_changes"] = int(
                    ((ref[1:] != fits[1:]).any(axis=0)).sum()
                )
                require(info[str(r)]["rms"] < 0.015, "Check the Fourier coefficients")
            name = str(seed) + "-" + tag
            np.savez(out / (name + ".npz"), **data)
            (out / (name + ".json")).write_text(
                json.dumps(info, indent=2, allow_nan=False)
            )
            print(name, info, flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
