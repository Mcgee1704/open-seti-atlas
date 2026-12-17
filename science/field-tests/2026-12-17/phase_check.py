"""Reproduce the two-line resolution test from local channel extracts. No network."""

import argparse
import hashlib
from pathlib import Path

import numpy as np

BLOCK = 524288
RATE = 2929687.5
SAMPLES = 125 * BLOCK
PREFIX = 80 * BLOCK
CENTER = 137338 * SAMPLES // (2**20)
EXPECTED = "2bed30ce0829c5515d05fe72db675061d55ce1d28bbec1a33429952eca516961"


def channel(first, extra):
    x = np.empty((SAMPLES, 4), dtype=np.int8)
    for i, block in enumerate(x.reshape(125, BLOCK, 4), start=1):
        p = (first if i <= 80 else extra) / f"ch0-{i:03}.dat"
        if p.stat().st_size != 7168 + 4 * BLOCK:
            raise ValueError(f"Unexpected length for block {i}")
        block[:] = np.fromfile(p, dtype=np.int8, offset=7168).reshape(-1, 4)
    if hashlib.sha256(x).hexdigest() != EXPECTED:
        raise ValueError("Channel does not match the test observation")
    return x


def inject(x, quarter_turns):
    y = np.empty_like(x)
    for start in range(0, SAMPLES, BLOCK):
        end = start + BLOCK
        t = np.arange(start, end, dtype=np.int64)
        tones = sum(
            np.exp(
                2j * np.pi * (((CENTER + k) * t) % SAMPLES) / SAMPLES
                + (0j if k < 0 else 0.5j * np.pi * quarter_turns)
            )
            for k in (-1, 1)
        )
        z = x[start:end].astype(np.float64).view(np.complex128)
        z += tones[:, None]
        y[start:end] = np.clip(np.rint(z.view(np.float64)), -128, 127)
    return y


def measure(x):
    center = CENTER * len(x) // SAMPLES
    power = np.zeros(37)
    for j in (0, 2):
        iq = x[:, j : j + 2].astype(np.float64, order="C").view(np.complex128)
        spectrum = np.fft.fft(iq.ravel())
        power += np.abs(spectrum[center - 18 : center + 19]) ** 2 / len(x)
        del iq, spectrum
    valley = 10 * np.log10(min(power[17], power[19]) / power[18])
    peaks = sorted(np.argsort(power)[-2:])
    return float(valley), bool(peaks == [17, 19] and valley >= 6)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path, help="directory with extracts 1 through 80")
    parser.add_argument(
        "extension", type=Path, help="directory with extracts 81 through 125"
    )
    args = parser.parse_args()
    x = channel(args.first, args.extension)
    print("Line spacing in Hz", 2 * RATE / SAMPLES)
    print("Quarter turns | short dB | long dB | short pass | long pass")
    for step in range(4):
        y = inject(x, step)
        a, pa = measure(y[:PREFIX])
        b, pb = measure(y)
        print(f"{step} | {a:.4f} | {b:.4f} | {pa} | {pb}", flush=True)


if __name__ == "__main__":
    main()
