"""Generate quantized off-grid drift injections and an independent null channel."""

import numpy as np
from reference import GROUPS, WINDOW, N

LEVELS = np.arange(3, 7) / 10000


def design(seed=6102917):
    rng = np.random.default_rng(seed)
    perm = rng.permutation(GROUPS)
    cal = perm[:2048]
    sky = perm[2048:6144]
    target = perm[6144:].reshape(16, 256)
    # Strictly inside the rate grid, between successive even templates.
    units = np.arange(-15, 16, 2) + rng.uniform(-0.9, 0.9, 16)
    frac = rng.uniform(-0.5, 0.5, 16)
    carrier = rng.integers(4, WINDOW // 64 - 3, size=target.shape) * 64
    amp = np.stack([rng.permutation(np.repeat(LEVELS, 64)) for _ in units])
    phase = rng.uniform(0, 2 * np.pi, size=(2, *target.shape))
    return {
        "cal": cal,
        "sky": sky,
        "target": target,
        "units": units,
        "frac": frac,
        "carrier": carrier,
        "amp": amp,
        "phase": phase,
    }


def synthesize(x, plan):
    """Integer carriers spaced by 64 allow an exact periodic inverse transform.
    Add the fractional offset and chirp in the time domain before quantization.
    """
    if x.shape != (N, 4) or x.dtype != np.int8:
        raise ValueError("Invalid archive")
    size = N // 64
    out = np.empty_like(x)
    levels = np.sqrt(
        (x.astype("f4") ** 2).mean(axis=0, dtype=float).reshape(2, 2).sum(axis=1)
    )
    waves = np.zeros((16, 2, size), dtype="c8")
    for g in range(16):
        ix = (plan["target"][g] * WINDOW + plan["carrier"][g]) // 64
        for pol in range(2):
            waves[g, pol, ix] = (
                plan["amp"][g] * levels[pol] * np.exp(1j * plan["phase"][pol, g])
            )
            waves[g, pol] = np.fft.ifft(waves[g, pol], norm="forward")
    clipped = 0
    for start in range(0, N, size):
        u = (np.arange(size, dtype="f8") + start) / N - 0.5
        t2 = u * u
        tones = np.zeros((2, size), dtype="c8")
        for g in range(16):
            phi = np.pi * (plan["units"][g] * t2 + 2 * plan["frac"][g] * u)
            p = np.empty(size, dtype="c8")
            np.cos(phi, out=p.real)
            np.sin(phi, out=p.imag)
            tones += waves[g] * p
        z = np.ascontiguousarray(tones.T).view("f4")
        quantized = np.rint(z + x[start : start + size])
        clipped += np.count_nonzero((quantized < -128) | (quantized > 127))
        out[start : start + size] = np.clip(quantized, -128, 127).astype("i1")
    return out, {"rms": levels.tolist(), "clipped": int(clipped), "components": x.size}


def null(seed=6102918):
    rng = np.random.default_rng(seed)
    x = np.empty((N, 4), dtype=np.int8)
    for i in range(0, N, N // 64):
        group = x[i : i + N // 64]
        group[:] = np.clip(np.rint(rng.normal(0, 32, size=group.shape)), -128, 127)
    return x
