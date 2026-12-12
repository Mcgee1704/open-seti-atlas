"""Reproduce the original patch geometry and test grid/DC dependence."""

import hashlib
import json
from pathlib import Path
import numpy as np
from atlas import neural, pipeline

SHIFTS = (0, 8, 16, 24)


def load_model(path, register):
    model = json.loads(Path(path).read_text())
    encoded = json.dumps(
        model, sort_keys=True, allow_nan=False, separators=(",", ":")
    ).encode()
    if hashlib.sha256(encoded).hexdigest() != register["detector"]:
        raise ValueError(
            "Different model digest. Regenerate with OPENBLAS_NUM_THREADS=1."
        )
    return model


def limits(channel, shift):
    lo = ((channel - 4 - shift) // 32) * 32 + shift
    hi = ((channel + 4 - shift) // 32 + 1) * 32 + shift
    if shift == 0:
        unit = channel // 2048 * 2048
        lo, hi = max(lo, unit), min(hi, unit + 2048)
    return lo, hi


def patch_scores(power, origin, channel, model):
    patches = []
    for shift in SHIFTS:
        lo, hi = limits(channel, shift)
        if lo < origin or hi > origin + power.shape[1]:
            raise ValueError("Incomplete normalization context")
        _, relative = pipeline.normalize(power[:, lo - origin : hi - origin])
        patches.append(neural.patches(relative)[channel - lo])
    patches = np.stack(patches)
    original = neural.score(patches, model)
    dc = channel // 1024 * 1024 + 512
    if abs(dc - channel) > 4:
        return original, original
    masked = patches.copy()
    masked[:, :, 4 + dc - channel] = 0
    return original, neural.score(masked, model)


def local_bounds(ch):
    return min(limits(ch, s)[0] for s in SHIFTS), max(limits(ch, s)[1] for s in SHIFTS)


def ranks(data, origin, channel, model):
    original, masked = patch_scores(data, origin, channel, model)
    return {"native": float(original[0]), "median_masked": float(np.median(masked))}


def injected(power, offset, channel, amplitude):
    n = len(power)
    rng = np.random.default_rng(20261212 + channel)
    center = (
        offset
        + rng.uniform(-0.45, 0.45)
        + rng.uniform(-2.5, 2.5) * np.linspace(-0.5, 0.5, n)
    )
    start = int(rng.integers(0, n // 4))
    end = int(rng.integers(3 * n // 4, n + 1))
    baseline = np.median(power, axis=1)
    output = power.astype(np.float64, copy=True)
    for t in range(start, end):
        bins = np.arange(int(np.floor(center[t])) - 4, int(np.ceil(center[t])) + 5)
        bins = bins[(bins >= 0) & (bins < power.shape[1])]
        kernel = np.sinc(bins - center[t]) ** 2
        output[t, bins] += amplitude * baseline[t] * kernel / kernel.sum()
    return output
