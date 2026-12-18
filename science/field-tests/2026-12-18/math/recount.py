"""Recount groups from saved peak tables. This step requires local trial products."""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np


def read(path):
    return json.loads(path.read_bytes())


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def injection(name):
    """Regenerate the grid labels, independent of the scoring implementation."""
    rng = np.random.default_rng(6102921 if name == "confirm" else 17123331)
    target = rng.permutation(10240)[6144:]
    if name == "confirm":
        target = np.random.default_rng(6102917).permutation(10240)[2048:6144]
    target = target.reshape(16, 256)
    slope = np.arange(-15, 16, 2) + rng.uniform(-0.9, 0.9, 16)
    frac = rng.uniform(-0.5, 0.5, 16)
    carrier = rng.integers(4, 61, (16, 256)) * 64
    weak = np.stack([rng.permutation(np.repeat(np.arange(4), 64)) == 0 for _ in slope])
    check(np.all(weak.sum(axis=1) == 64), "Unequal group sizes")
    return target, slope[:, None], carrier + frac[:, None], weak


def groups(name, short, native, shifted, cuts, threshold):
    """Accept an entire track only when the same estimate fits both endpoints."""
    ids, slope, frequency, weak = injection(name)
    flags = short[0] > np.asarray(cuts)[:, None]
    first = flags.any(axis=0)
    result = {}
    for horizon, end in [("prefix", 1.0), ("extended", 125 / 80)]:

        def fits(v, ratio, end=end):
            for t in (0.0, end):
                predicted = v[1, ids] / ratio + v[2, ids] * (t - ratio / 2) / ratio**2
                actual = frequency + (t - 0.5) * slope
                yield np.abs(predicted - actual) <= 1 / end

        def match(v, eligible, ratio):
            start_hit, end_hit = fits(v, ratio)
            return eligible[ids] & start_hit & end_hit

        previous = np.zeros_like(weak)
        for i in range(3):
            previous |= match(short[:, i], flags[i], 1.0)
        rows = {}
        for label, estimate in [
            ("short", None),
            ("native", native),
            ("shifted", shifted),
        ]:
            if estimate is not None:
                eligible = (estimate[0] > threshold) | (first & (estimate[0] > 0))
                previous |= match(estimate, eligible, 125 / 80)
            rows[label] = {
                "all": previous.sum(axis=1).tolist(),
                "weak": (previous & weak).sum(axis=1).tolist(),
            }
        result[horizon] = rows
    return result


def recount(old, archive, bank, dense):
    results = {}
    cuts = read(old / "measurements.json")["replication"]["cuts"][0]
    threshold = read(old / "controls/full.json")["cutoff"]
    meta = read(bank / "complete.json")
    check(meta["steps"] == list(range(-40, 41)), "Rate grid")
    pins = {
        "confirm": "e32d828e4f66f18eaa703bb93c43fa8d481e4c2641f6cc4208bf1ecac6c49002",
        "new": "2bd96473a2ba6d6e4d557587b128bcc8a35267878fef8d1aa2b4d65fdf60333b",
    }
    for name in ("confirm", "new"):
        key = name + "-pos"
        path = archive / (name + ".npz")
        check(
            hashlib.sha256(path.read_bytes()).hexdigest() == pins[name], "Short table"
        )
        with np.load(path, allow_pickle=False) as data:
            short = data["positive"]
        path = bank / (key + ".npy")
        check(
            hashlib.sha256(path.read_bytes()).hexdigest() == meta[key]["artifact"],
            "Native table",
        )
        v = np.load(path, allow_pickle=False)
        best = v["peak"].argmax(axis=0)
        peak = v[best, np.arange(len(best))]
        native = np.array(
            [peak["peak"] / (v["total"][40] / 6400), peak["at"], best - 40]
        )
        shifted = np.load(dense / (key + ".npy"), allow_pickle=False)
        check(
            hashlib.sha256(shifted).hexdigest()
            == read(dense / (key + ".json"))["fits"],
            "Shifted table",
        )
        check(
            short.shape == (3, 3, 10240)
            and native.shape == shifted.shape == (3, 10240),
            "Fit geometry",
        )
        check(
            all(np.isfinite(v).all() for v in (short, native, shifted)), "Nonfinite fit"
        )
        results[name] = groups(name, short, native, shifted, cuts, threshold)
    return results


if __name__ == "__main__":
    print(json.dumps(recount(*map(Path, sys.argv[1:])), indent=2))
