"""Compare the two seeds against every unshifted rate in fresh simulated bands."""

import json
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
from blind import COUNT, FULL, PREFIX
from coherent250 import build, combine, project, weights
from extension import RATIO, ensure, read
from paired250 import DURATION, threshold
from scoring import cutoff, match, selected

SEEDS = range(18120400, 18120408)
HORIZONS = {"prefix": 1.0, "extended": RATIO, "full": DURATION}
METHODS = ("short", "previous", "projected", "exhaustive", "combined")


def simulate(seed):
    rng = np.random.default_rng(seed)
    n = 2 * FULL
    x = np.clip(np.rint(rng.normal(0, 32, (n, 4))), -128, 127).astype(np.int8)
    target = rng.permutation(COUNT).reshape(16, -1)
    frac = rng.uniform(-0.5, 0.5, 16)
    rates = np.arange(-15, 16, 2) + rng.uniform(-0.9, 0.9, 16)
    amp = np.full(target.shape, 0.0003)
    carr = rng.integers(8, 121, size=target.shape) * 32
    phase = rng.uniform(0, 2 * np.pi, (16, target.shape[1], 2))
    t = np.arange(n, dtype=np.int64)
    u = t / PREFIX - 0.5
    add = np.zeros((n, 2), dtype=np.complex128)
    rms = np.sqrt(
        (x[:PREFIX].astype(float) ** 2).mean(axis=0).reshape(2, 2).sum(axis=1)
    )
    for j in range(len(rates)):
        for k in range(target.shape[1]):
            base = target[j, k] * (PREFIX // COUNT) + carr[j, k]
            cycles = (base * t % PREFIX) / PREFIX + frac[j] * u + 0.5 * rates[j] * u * u
            add += np.exp(2j * np.pi * cycles[:, None] + 1j * phase[j, k]) * amp[j, k]
    y = np.clip(np.rint(x + (add * rms * np.sqrt(160)).view(float)), -128, 127).astype(
        np.int8
    )
    return (
        x,
        y,
        {"target": target, "frac": frac, "units": rates, "amp": amp, "carrier": carr},
    )


def grid(x, n, limit, half=False):
    # Independent unpadded double-precision transforms. A phase ramp shifts
    # only the second grid. Its normalization uses the original native mean.
    iq = x[:n].astype(float).view(np.complex128).T.copy()
    t = np.arange(n) / n - 0.5
    unit = np.exp(-1j * np.pi * t * t)
    times = np.exp(1j * np.pi * limit * t * t)
    step = np.exp(-1j * np.pi * t) if half else None
    cols = np.arange(COUNT)
    store = np.empty((1 + int(half), 2 * limit + 1, 2, COUNT))
    for i in range(-limit, limit + 1):
        for j in range(len(store)):
            z = np.fft.fft(iq * (times * step if j else times))
            p = (np.abs(z) ** 2).sum(axis=0).reshape(COUNT, -1) / n
            if i == 0 and j == 0:
                mean = p.mean(axis=1)
            k = p.argmax(axis=1)
            store[j, i + limit] = p[cols, k], k + 0.5 * j
        times *= unit
    ensure(np.isfinite(store).all() and (mean > 0).all(), "Invalid grid")

    def winner(j, rows):
        power, k = store[j, rows, :, cols].T
        return np.stack((power / mean, k, rows - limit))

    best = store[0, :, 0].argmax(axis=0)
    if limit == 16:
        coarse = 2 * store[0, ::2, 0].argmax(axis=0)
        prefer = np.where(
            store[0, coarse, 0, cols] == store[0, best, 0, cols], coarse, best
        )
        return np.stack(
            [winner(0, pick) for pick in (np.full(COUNT, 16), coarse, prefer)], axis=1
        )
    if half:
        return winner(0, best), winner(1, store[1, :, 0].argmax(axis=0))
    return winner(0, best), mean


def count(x, plan, cuts, fn, h):
    short = grid(x, PREFIX, 16)
    native, shift = grid(x, FULL, 40, True)
    start = time.perf_counter()
    pair, mu, stats = project(x, native, shift, fn, h)
    local, disagreements = combine(pair)
    tic = time.perf_counter()
    full, exact_mu = grid(x, 2 * FULL, 160)
    elapsed = time.perf_counter() - tic
    ensure(np.allclose(mu, exact_mu, rtol=2e-6), "FFT scaling")
    first = selected(short, cuts)
    old = first | (native[0] > cutoff()) | (shift[0] > cutoff())
    a = local[0] > threshold()
    b = full[0] > threshold()
    masks = (first, old, old | a, old | b, old | a | b)
    different = (local[1:] != full[1:]).any(axis=0)
    out = dict(
        projection_s=tic - start,
        full_grid_s=elapsed,
        disagreements=disagreements,
        full_only=int((b & ~a).sum()),
        projected_only=int((a & ~b).sum()),
        both=int((a & b).sum()),
        different_winner=int((a & b & different).sum()),
        **stats,
    )
    out["flags"] = {k: int(v.sum()) for k, v in zip(METHODS, masks, strict=True)}
    targets = plan["target"].ravel()
    for label, end in HORIZONS.items():

        def accepted(v, cut, length, end=end):
            q = np.where(first, 0.0, cut)
            z = v.copy()
            z[0, z[0] <= q] = 0
            return match(z[:, None], np.array([0.0]), plan, length, end)

        prefix = match(short, cuts, plan, 1.0, end)
        prev = (
            prefix
            | accepted(native, cutoff(), RATIO)
            | accepted(shift, cutoff(), RATIO)
        )
        projected = prev | accepted(local, threshold(), DURATION)
        exhaustive = prev | accepted(full, threshold(), DURATION)
        hits = (prefix, prev, projected, exhaustive, projected | exhaustive)
        ensure(
            all((v <= m[targets]).all() for v, m in zip(hits, masks, strict=True)),
            "Unflagged localization",
        )
        out[label] = {k: int(v.sum()) for k, v in zip(METHODS, hits, strict=True)}
        out[label]["missed_by_projection"] = int((exhaustive & ~projected).sum())
        out[label]["unique_to_projection"] = int((projected & ~exhaustive).sum())
    return out


def summarize(rows):
    ensure([r["seed"] for r in rows] == list(SEEDS), "Wrong trials")
    indices = np.random.default_rng(18120409).integers(0, len(rows), (5000, len(rows)))
    summary = {}
    for tag in ["control", "injected"]:
        part = {}
        for metric in ["flags", *HORIZONS]:
            part[metric] = {
                key: sum(r[tag][metric][key] for r in rows)
                for key in rows[0][tag][metric]
            }
        for k in [
            "full_only",
            "projected_only",
            "both",
            "different_winner",
            "disagreements",
            "empty",
        ]:
            part[k] = sum(r[tag][k] for r in rows)
        for k in ["projection_s", "full_grid_s"]:
            part[k + "_median"] = float(np.median([r[tag][k] for r in rows]))
        summary[tag] = part
    for term in HORIZONS:
        part = summary["injected"][term]
        for k in ("projected", "exhaustive", "combined"):
            gain = np.array(
                [r["injected"][term][k] - r["injected"][term]["previous"] for r in rows]
            )
            part[k + "_gain_pp_95"] = np.quantile(
                gain[indices].mean(axis=1) * 100 / COUNT, [0.025, 0.975]
            ).tolist()
    return {"bands": rows, "summary": summary}


def run(field, out):
    cuts = np.array(read(field / "measurements.json")["replication"]["cuts"][0])
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        fn = build(Path(tmp))
        h = weights()
        rows = []
        for seed in SEEDS:
            dest = out / (str(seed) + ".json")
            if not dest.exists():
                x, y, plan = simulate(seed)
                row = {"seed": seed}
                for key, raw in [("control", x), ("injected", y)]:
                    row[key] = count(raw, plan, cuts, fn, h)
                    print(
                        seed,
                        key,
                        row[key]["prefix"],
                        row[key]["full_grid_s"],
                        flush=True,
                    )
                with dest.open("x") as f:
                    json.dump(row, f, indent=2, allow_nan=False)
            rows.append(read(dest))
    with (out / "complete.json").open("x") as f:
        json.dump(summarize(rows), f, indent=2, allow_nan=False)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
