"""Fresh CPU-only noise and paired probes with reduced bandwidth at the same duration."""

import json
import sys
from pathlib import Path

import numpy as np
from extension import BINS, RATIO, WIDTH, N, ensure, read
from scoring import METHODS, flags, trial

COUNT = 64
PREFIX = N // 160
FULL = BINS // 160


def observe(raw, n, limit):
    z = raw[:n].astype(np.float32).view(np.complex64)
    t2 = (np.arange(n, dtype=float) / n - 0.5) ** 2
    shape = (COUNT, n // COUNT)
    peaks = []
    loc = []
    rates = np.arange(-limit, limit + 1)
    for step in rates:
        phasor = np.exp(-1j * np.pi * step * t2).astype(np.complex64)
        waves = np.fft.fft(z * phasor[:, None], axis=0)
        power = (np.abs(waves) ** 2).sum(axis=1).reshape(shape)
        if step == 0:
            mean = power.mean(axis=1, dtype=float)
        peaks.append(power.max(axis=1))
        loc.append(power.argmax(axis=1))
    peaks, loc = np.array(peaks), np.array(loc)
    best = peaks.argmax(axis=0)
    rows = [np.full(COUNT, limit)]
    if limit == 16:
        coarse = 2 * peaks[::2].argmax(axis=0)
        rows.append(coarse)
        best = np.where(
            peaks[coarse, np.arange(COUNT)] == peaks[best, np.arange(COUNT)],
            coarse,
            best,
        )
    rows = np.stack([*rows, best])
    return np.stack(
        [peaks[rows, np.arange(COUNT)] / mean, loc[rows, np.arange(COUNT)], rates[rows]]
    )


def inputs(seed):
    rng = np.random.default_rng(seed)
    raw = np.clip(np.rint(rng.normal(0, 32, (FULL, 4))), -128, 127).astype(np.int8)
    target = rng.permutation(COUNT).reshape(16, -1)
    frac = rng.uniform(-0.5, 0.5, 16)
    rates = np.arange(-15, 16, 2) + rng.uniform(-0.9, 0.9, 16)
    amp = np.stack([rng.permutation(np.arange(3, 7) / 1e4) for _ in rates])
    carr = rng.integers(8, 121, size=target.shape) * 32
    phase = rng.uniform(0, 2 * np.pi, (16, target.shape[1], 2))
    t = np.arange(FULL, dtype=np.int64)
    u = t / PREFIX - 0.5
    add = np.zeros((FULL, 2), dtype=np.complex128)
    rms = np.sqrt(
        (raw[:PREFIX].astype(float) ** 2).mean(axis=0).reshape(2, 2).sum(axis=1)
    )
    for j in range(len(rates)):
        for k in range(target.shape[1]):
            base = target[j, k] * (PREFIX // COUNT) + carr[j, k]
            cycles = (base * t % PREFIX) / PREFIX + frac[j] * u + 0.5 * rates[j] * u * u
            add += np.exp(2j * np.pi * cycles[:, None] + 1j * phase[j, k]) * amp[j, k]
    y = np.clip(
        np.rint(raw + (add * rms * np.sqrt(160)).view(float)), -128, 127
    ).astype(np.int8)
    return (
        raw,
        y,
        {"target": target, "frac": frac, "units": rates, "amp": amp, "carrier": carr},
    )


def main(source, out):
    ensure(FULL == WIDTH * COUNT and FULL / PREFIX == RATIO, "Lengths changed")
    a, b = map(np.asarray, read(source)["replication"]["cuts"])
    results = []
    for seed in range(17124300, 17124308):
        x, y, plan = inputs(seed)
        neg = observe(x, PREFIX, 16), observe(x, FULL, 40)
        pos = observe(y, PREFIX, 16), observe(y, FULL, 40)
        result = trial(*pos, a, b, plan, interval=False)
        null = trial(*neg, a, b, plan, interval=False)
        result["null_matches"] = {tag: null["prefix"][tag]["all"] for tag in METHODS}
        result["noise"] = flags(*neg, a, b)
        result["seed"] = seed
        print(
            seed,
            result["noise"],
            [result["prefix"][tag]["all"] for tag in METHODS],
            flush=True,
        )
        results.append(result)
    with out.open("x") as f:
        json.dump(results, f, indent=2, allow_nan=False)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
