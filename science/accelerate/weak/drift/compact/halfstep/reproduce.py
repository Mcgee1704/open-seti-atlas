"""Reproduce the two half-bin searches using only the two verified input folders."""

import sys
import tempfile
from pathlib import Path

import numpy as np
from dense_half import Shifted, best_half
from extension import WIDTH, read
from neighbours import RADII, build, combine, compute, require, winner
from replicate import GPU125, Tiled, design, holdout, inject, load, noise, tracks
from score_half import flags, results
from scoring import cutoff


class CaptureBank:
    def __init__(self, engine):
        self.engine = engine

    def run(self, x):
        self.last = self.engine.run(x)
        return self.last


def full_replay(field, first, more, tmp):
    cuts = np.array(read(field / "measurements.json")["replication"]["cuts"][0])
    obs = load(first, more)
    short = Tiled(tmp)
    long = CaptureBank(GPU125(tmp))
    # Separate build path prevents overwriting the loaded long-grid library.
    shifted = tmp / "shifted"
    shifted.mkdir()
    second = Shifted(shifted)
    native = build(tmp)
    studies = [
        read(field / "halfstep" / name) for name in ("selected.json", "complete.json")
    ]

    def evaluate(x, check=False):
        previous = tracks(x, short, long)
        mean = long.last["total"][40] / WIDTH
        at = long.last["at"]
        approximate, _ = compute(x, at, WIDTH, mean, native)
        fits = combine(*(winner(approximate[r], at) for r in RADII))
        extended = second.run(x)
        if check:
            require(
                np.array_equal(extended, second.run(x, tiled=False)),
                "Plain FFT mismatch",
            )
        return [(*previous, half, cuts) for half in [fits, best_half(extended, mean)]]

    for data, ref in zip(evaluate(obs, True), studies, strict=True):
        require(flags(*data) == ref["observed"], "Changed observation")
    for key, plan, seed in [
        ("confirm", holdout(), 6102920),
        ("new", design(17123331), 17123332),
    ]:
        rng = noise(seed)
        neg = evaluate(rng)
        pos = evaluate(inject(obs if key == "confirm" else rng, plan))
        for sample, null, ref in zip(pos, neg, studies, strict=True):
            actual = results(*sample, plan, True)
            require(actual == ref[key]["trial"], "Changed recovery")
            require(flags(*null) == ref[key]["noise"], "Changed noise counts")
            controls = results(*null, plan, False)
            require(
                {k: v["prefix"]["all"] for k, v in controls.items()}
                == ref[key]["null_matches"],
                "Changed chance matches",
            )
        print(key, "matches", flush=True)
    for data, ref in zip(evaluate(noise(17123901)), studies, strict=True):
        require(
            flags(*data)["previous"] == ref["third"]["earlier_count"],
            "Third noise count",
        )
        require(
            int((data[2][0] > cutoff()).sum()) == ref["third"]["strict_half_crossings"],
            "Third shifted count",
        )
    print("Both half-bin checks passed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        full_replay(*map(Path, sys.argv[1:]), Path(work))
