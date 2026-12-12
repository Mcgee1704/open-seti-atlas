"""Blind recovery of simulated lines injected into measured fine-resolution power."""

import numpy as np
from lines import FAST_RATES, normalize, search

AMPLITUDES = (0.5, 1.0, 2.0, 4.0, 8.0)


def inject(
    power, seconds, df, dt, rate, offset, amplitude, all_scans=False, curvature=0.0
):
    output = power.astype(np.float64, copy=True)
    for scan in range(6) if all_scans else (0, 2, 4):
        for t, sec in enumerate(seconds[scan]):
            row = output[scan, t]
            noise = 1.4826 * np.median(np.abs(row - np.median(row)))
            center = (
                power.shape[-1] // 2
                + offset
                + (rate * sec + 0.5 * curvature * sec**2) / df
            )
            radius = (
                6
                if abs(rate) <= 0.5
                else 6 + int(np.ceil(abs(rate) * dt / abs(df) / 2))
            )
            bins = np.arange(
                int(np.floor(center)) - radius, int(np.ceil(center)) + radius + 1
            )
            # Integrate the idealized sinc-squared response over one time bin.
            sub = (np.arange(5) + 0.5) / 5 - 0.5
            distances = bins[:, None] - (
                center
                + (
                    (rate + curvature * sec) * dt * sub
                    + 0.5 * curvature * (dt * sub) ** 2
                )
                / df
            )
            kernel = (np.sinc(distances) ** 2).mean(axis=1)
            row[bins] += amplitude * noise * kernel / kernel.sum()
    return output


def recovered(result, rate, offset, seconds, df):
    best = result["best_template"]
    error = best["offset_bin"] - offset + (best["rate_hz_s"] - rate) * seconds / df
    return bool(result["passing_templates"] and np.max(np.abs(error)) <= 2)


def challenge(power, seconds, df, dt, channel):
    rng = np.random.default_rng(20261212 + channel)
    offset = int(rng.integers(-360, 361)) + 0.23
    rate = float(rng.choice([-1, 1]) * rng.uniform(0.08, 0.45))
    results = []
    for injected_rate in (0.0, rate):
        for amp in AMPLITUDES:
            z = normalize(inject(power, seconds, df, dt, injected_rate, offset, amp))
            broad, _ = search(z, seconds, df)
            fixed, _ = search(z, seconds, df, rates=[0.0])
            results.append(
                dict(
                    rate_hz_s=injected_rate,
                    offset_bin=offset,
                    amplitude=amp,
                    drift_recovered=recovered(
                        broad, injected_rate, offset, seconds, df
                    ),
                    fixed_recovered=recovered(
                        fixed, injected_rate, offset, seconds, df
                    ),
                )
            )
    rfi = normalize(inject(power, seconds, df, dt, rate, offset, 8.0, all_scans=True))
    broad, _ = search(rfi, seconds, df)
    return dict(
        trials=results,
        all_pointings_recovered=recovered(broad, rate, offset, seconds, df),
    )


def fast_challenge(power, seconds, df, dt, channel):
    rng = np.random.default_rng(20261213 + channel)
    offset = float(rng.integers(-300, 301)) + 0.31
    rate = float(rng.choice([-1, 1]) * rng.uniform(1.0, 3.8))
    rows = []
    for amplitude in (4.0, 12.0):
        z = normalize(inject(power, seconds, df, dt, rate, offset, amplitude))
        result, _ = search(z, seconds, df, FAST_RATES, integration_s=dt)
        single, _ = search(z, seconds, df, FAST_RATES)
        rows.append(
            dict(
                amplitude=amplitude,
                rate_hz_s=rate,
                offset_bin=offset,
                width_adapted=recovered(result, rate, offset, seconds, df),
                single_bin=recovered(single, rate, offset, seconds, df),
            )
        )
    return rows
