"""Generate reproducible four-family injections on temporary copies."""

import argparse
import json
import math
import time
from pathlib import Path

import numpy as np
from bank import DF, DT, N, Plan, normalize
from run import digest, tasks, verified_strip, version, write_json

TRAIN = (13, 14, 15, 16, 17, 18)
VALID = (19, 20)
TEST = (47, 48, 49, 50)
BLOCKS = TRAIN + VALID + TEST
RATES = (
    (0, 1, 12),
    (-1, -12, 40),
    (2, 25, -40),
    (-2, -25, 50),
    (0.3, -4, -50),
    (-0.3, 4, 0),
    (0.25, -10, 45),
    (-0.25, 10, -45),
    (0, 0.5, -0.5),
    (2, -2, 7),
    (-7, 22, -22),
    (35, -50, 50),
)
SEED = 61027049


def plan():
    rng = np.random.default_rng(SEED)
    for block, rates in zip(BLOCKS, RATES, strict=True):
        for pair, rate in enumerate(rates):
            combos = [(f, a) for f in range(4) for a in (5, 12)] * 3
            rng.shuffle(combos)
            for win, (family, amp) in enumerate(combos, 4):
                if family == 0:
                    t, d = 24, 1
                elif family == 1:
                    t, d = int(rng.integers(6, 43)), int(rng.integers(1, 3))
                elif family == 2:
                    d = int(rng.integers(2, 17))
                    t = int(rng.integers(0, 49 - 2 * d))
                else:
                    d = int(rng.integers(2, 13))
                    t = int(rng.integers(0, d))
                yield {
                    "block": block,
                    "pair": pair,
                    "window": win,
                    "family": family,
                    "level": amp,
                    "row": t,
                    "scale": d,
                    "rate": rate,
                    "offset": float(rng.uniform(-130, 130)),
                }


def active(case):
    t, d = case["row"], case["scale"]
    f = case["family"]
    if f == 0:
        return np.array([t])
    if f == 1:
        return np.arange(t - 2 * d, t + 2 * d + 1)
    if f == 2:
        return np.array([t, t + d, t + 2 * d])
    return np.arange(t, 49, d)


def inject(strip, cases):
    x = strip.astype(float)
    dispersion = 1.4826 * np.median(
        np.abs(x - np.median(x, axis=1, keepdims=True)), axis=1
    )
    if not np.all(dispersion > 0):
        raise ValueError("Invalid dispersion")
    for c in cases:
        rows = active(c)
        speed = c["rate"] * DT / DF
        center = 900 + c["window"] * 1024 + c["offset"] + speed * (rows - 24)
        span = math.ceil(abs(speed) / 2) + 10
        columns = np.floor(center[:, None]).astype(int) + np.arange(-span, span + 1)
        if columns.min() < 0 or columns.max() >= N:
            raise ValueError("Truncated injection")
        sub = (np.arange(257) + 0.5) / 257 - 0.5
        kernel = np.mean(
            np.sinc(columns[:, :, None] - center[:, None, None] - sub * speed) ** 2,
            axis=2,
        )
        if c["family"] == 1:
            kernel *= np.exp(-0.5 * ((rows - c["row"]) / c["scale"]) ** 2)[:, None]
        kernel /= np.linalg.norm(kernel)
        x[rows[:, None], columns] += c["level"] * dispersion[rows, None] * kernel
    return x.astype("f4")


def simulate(args):
    started = time.perf_counter()
    meta = json.loads(args.manifest.read_bytes())
    rows = list(plan())
    out = args.output
    out.mkdir(parents=True, exist_ok=False)
    engine = Plan("dense")
    engine.open(out)
    for group in tasks(meta, BLOCKS):
        b = group[0][1]
        fits = []
        for i, task in enumerate(group):
            cases = [c for c in rows if c["block"] == b and c["pair"] == i // 2]
            if len(cases) != 24:
                raise ValueError("Wrong injection count")
            x = verified_strip(args.cache, task)
            fits.append(engine.search(normalize(inject(x, cases))))
        np.save(out / f"block-{b}.npy", np.stack(fits), allow_pickle=False)
        print(b, round(time.perf_counter() - started, 2), flush=True)
    write_json(out / "cases.json", rows)
    write_json(
        out / "simulation.json",
        {
            "manifest": digest(args.manifest),
            "engine": version(),
            "files": {f.name: digest(f) for f in sorted(out.glob("block-*.npy"))},
            "cases": digest(out / "cases.json"),
            "seconds": time.perf_counter() - started,
        },
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("manifest", "cache", "output"):
        p.add_argument(name, type=Path)
    simulate(p.parse_args())
