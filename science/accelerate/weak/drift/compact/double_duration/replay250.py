"""Regenerate the two longer banks from three verified public input folders."""

import sys
import tempfile
import time
from pathlib import Path

import numpy as np
from coherent250 import build, combine, project, weights
from dense_half import Shifted, best_half
from disputes import resolve
from extension import BINS, WIDTH, ensure, inject, noise, read
from grouped250 import paired
from load_tail import observation
from paired250 import compare, verify_previous
from physical250 import spot, two_tones
from replicate import GPU125, Tiled, design, holdout, tracks


class Previous:
    def __init__(self, tmp):
        self.engine = GPU125(tmp)

    def run(self, raw):
        self.last = self.engine.run(raw)
        return self.last


def evaluate(first, more, tail, field, report, tmp):
    data = observation(first, more, tail)
    old = read(field / "halfstep/complete.json")
    expected = read(report / "counts.json")["cases"]
    cuts = np.array(read(field / "measurements.json")["replication"]["cuts"][0])
    short = Tiled(tmp)
    previous = Previous(tmp)
    folder = tmp / "second"
    folder.mkdir()
    second = Shifted(folder)
    fn = build(tmp)
    h = weights()

    def trial(key, raw, plan=None):
        prefix = raw[:BINS]
        first_fit, prior = tracks(prefix, short, previous)
        shifted = best_half(second.run(prefix), previous.last["total"][40] / WIDTH)
        start = time.perf_counter()
        pair, mu, _ = project(raw, prior[:, 1], shifted, fn, h)
        extra, different = combine(pair)
        dt = time.perf_counter() - start
        result = compare(first_fit, prior, shifted, extra, cuts, plan)
        before = expected[key]
        if key != "third":
            verify_previous(key, result, old)
        ensure(
            result == {k: v for k, v in before.items() if k != "stats"},
            "Changed counts: " + key,
        )
        if key.endswith("-pos"):
            grouped = paired(first_fit, prior, shifted, extra, cuts, plan, result)
            ensure(grouped == read(report / "groups250.json")[key], "Group counts")
            print("Disputed estimates", resolve(raw, pair, mu))
        if key == "data":
            print("Direct measurement checks", spot(raw, pair, mu))
            for offset in (0.0, 0.25):
                print("Tone pair", two_tones(raw, offset))
        print(key, dt, different, flush=True)

    trial("data", data)
    for name, plan, seed in [
        ("confirm", holdout(), 6102920),
        ("new", design(17123331), 17123332),
    ]:
        rng = noise(seed, 2 * BINS)
        trial(name + "-neg", rng, plan)
        trial(name + "-pos", inject(data if name == "confirm" else rng, plan), plan)
    trial("third", noise(17123901, 2 * BINS))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        evaluate(*map(Path, sys.argv[1:]), Path(work))
