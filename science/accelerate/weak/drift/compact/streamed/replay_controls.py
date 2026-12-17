"""Recompute the aggregate follow-up with the original published cuts."""

import json
import sys
import tempfile
from pathlib import Path

import numpy as np
from extension import ensure, read
from replicate import GPU125, Tiled, design, holdout, inject, load, noise, tracks
from scoring import ALPHA, METHODS, TESTS, bound, cutoff, flags, trial


def compare(source, sky, simulate, positive, third_counts):
    a, b = map(np.asarray, source["replication"]["cuts"])
    result = {
        "alpha": ALPHA,
        "tests": TESTS,
        "cutoff": cutoff(),
        "bound": bound(cutoff()),
        "observed": flags(*sky, a, b),
    }
    for key, plan, seed in [
        ("confirm", holdout(), 6102920),
        ("new", design(17123331), 17123332),
    ]:
        neg = simulate(seed)
        stats = trial(*positive(key, plan), a, b, plan)
        stats["noise"] = flags(*neg, a, b)
        null = trial(*neg, a, b, plan, interval=False)
        stats["null_matches"] = {m: null["prefix"][m]["all"] for m in METHODS}
        result[key] = stats
    result["third_noise"] = third_counts
    return result


def recheck(source, first, more, tmp):
    obs = load(first, more)
    short, long = Tiled(tmp), GPU125(tmp)

    def scan(x):
        return tracks(x, short, long)

    def positive(name, plan):
        return scan(inject(obs if name == "confirm" else noise(17123332), plan))

    a, b = map(np.asarray, source["replication"]["cuts"])
    third = flags(*scan(noise(17123901)), a, b)
    return compare(source, scan(obs), lambda seed: scan(noise(seed)), positive, third)


if __name__ == "__main__":
    study, first, more = map(Path, sys.argv[1:])
    with tempfile.TemporaryDirectory() as tmp:
        result = recheck(read(study / "measurements.json"), first, more, Path(tmp))
        print(json.dumps(result, indent=2, allow_nan=False))
        ensure(result == read(study / "controls/full.json"), "Full-rate replay differs")
