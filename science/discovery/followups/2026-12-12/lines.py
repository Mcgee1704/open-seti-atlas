"""Blind search for a constant topocentric drift across six GBT pointings."""

import hashlib

import numpy as np

RATES = np.arange(-200, 201) / 400.0  # Hz/s
OFFSETS = np.arange(-512, 512)
WIDTH = 1801
MID = WIDTH // 2


def robust_scale(values, axis):
    center = np.median(values, axis=axis, keepdims=True)
    mad = np.median(np.abs(values - center), axis=axis, keepdims=True)
    return (values - center) / np.maximum(1.4826 * mad, 1e-6)


def normalize(power):
    if not np.isfinite(power).all() or np.any(power <= 0):
        raise ValueError("Non-positive or non-finite spectrum in search window")
    return np.clip(robust_scale(np.log(power.astype(np.float64)), -1), -12, 12).astype(
        "f4"
    )


def template_scores(z, offsets):
    # Include one extra trial frequency at either edge for the OFF veto.
    nscan, ntime, _ = z.shape
    integrated = np.zeros((nscan, len(OFFSETS) + 2), dtype=np.float64)
    left = z.shape[-1] // 2 + OFFSETS[0] - 1
    for s in range(nscan):
        for row, shift in zip(z[s], offsets[s]):
            start = left + shift
            integrated[s] += row[start : start + integrated.shape[1]]
    return robust_scale(integrated / ntime, -1)


def triage(scores, reversed_roles):
    targets, refs = (
        (scores[1::2], scores[::2]) if reversed_roles else (scores[::2], scores[1::2])
    )
    weakest_target = targets[:, 1:-1].min(axis=0)
    off = refs.max(axis=0)
    reference_peak = np.maximum.reduce([off[:-2], off[1:-1], off[2:]])
    margin = weakest_target - np.maximum(0, reference_peak)
    passes = (weakest_target >= 6) & (reference_peak <= 3)
    return margin, passes, reference_peak


def spectral_average(cube, width):
    if width == 1:
        return cube
    halo = width // 2
    padded = np.pad(cube, ((0, 0), (0, 0), (halo, halo)), mode="edge")
    sums = np.cumsum(padded, axis=-1, dtype=np.float64)
    sums = np.pad(sums, ((0, 0), (0, 0), (1, 0)))
    return ((sums[:, :, width:] - sums[:, :, :-width]) / width).astype("f4")


def search(
    z,
    seconds,
    hz_per_bin,
    rates=RATES,
    integration_s=None,
    curvature=0.0,
    frequency_bias_hz=0.0,
):
    best = [None, None]
    counts = [0, 0]
    averaged = {1: z}
    bend = 0.5 * curvature * seconds**2 + frequency_bias_hz
    for rate in rates:
        shift = np.rint((rate * seconds + bend) / hz_per_bin).astype(int)
        width = 1
        if integration_s is not None:
            smear = abs(rate * integration_s / hz_per_bin)
            width = 2 * int(np.floor((smear + 1) / 2)) + 1
        if width not in averaged:
            averaged[width] = spectral_average(z, width)
        scores = template_scores(averaged[width], shift)
        for reverse in (False, True):
            margin, passes, ref_peak = triage(scores, reverse)
            counts[reverse] += int(np.sum(passes))
            idx = (
                int(np.argmax(np.where(passes, margin, -np.inf)))
                if np.any(passes)
                else int(np.argmax(margin))
            )
            key = (bool(passes[idx]), float(margin[idx]))
            if best[reverse] is None or key > best[reverse][0]:
                best[reverse] = (
                    key,
                    dict(
                        rate_hz_s=float(rate),
                        offset_bin=int(OFFSETS[idx]),
                        scan_scores=scores[:, idx + 1].tolist(),
                        max_reference_with_neighbors=float(ref_peak[idx]),
                        margin=float(margin[idx]),
                    ),
                )
    return [
        dict(passing_templates=count, best_template=b[1])
        for count, b in zip(counts, best)
    ]


FAST_RATES = np.r_[np.arange(-1600, -200), np.arange(201, 1601)] / 400.0


def fast_search(power, seconds, hz_per_bin, integration_s):
    forward, reverse = search(
        normalize(power), seconds, hz_per_bin, FAST_RATES, integration_s
    )
    return dict(target=forward, swapped=reverse)


def analyze(power, seconds, hz_per_bin):
    z = normalize(power)
    forward, reverse = search(z, seconds, hz_per_bin)
    fixed, fixed_swapped = search(z, seconds, hz_per_bin, rates=[0.0])
    return dict(
        target=forward, swapped=reverse, fixed_target=fixed, fixed_swapped=fixed_swapped
    )


def file_digest(power):
    return hashlib.sha256(
        np.ascontiguousarray(power, dtype="<f4").tobytes()
    ).hexdigest()
