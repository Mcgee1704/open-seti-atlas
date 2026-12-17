"""Recompute the paired experiment with no private control files or learned weights."""

import json
import sys
import tempfile
from pathlib import Path

import numpy as np
from extension import (
    HERE,
    RATE,
    WIDTH,
    N,
    T,
    ensure,
    inject,
    load,
    noise,
)
from gpu125 import GPU125

sys.path.insert(0, str(HERE.parent / "tiled"))
from confirm import holdout
from detection import best
from signals import design
from tiles import ODD, Tiled

SHORT = N / RATE


def tracks(x, short, long):
    zero, base, info, odd = short.compute(x[:N], 3, expand=True)
    del zero
    a = np.stack(best(base))
    j = np.arange(len(base["mean"]))
    k = odd["peak"].argmax(axis=0)
    top = odd[k, j]
    candidates = np.stack([top["peak"] / base["mean"], top["at"], ODD[k]])
    winner = np.where(candidates[0] > a[0, 1], candidates, a[:, 1])
    earlier = np.concatenate((a, winner[:, None]), axis=1)
    bank = long.run(x)
    indices = np.stack([np.full(len(j), 40), bank["peak"].argmax(axis=0)])
    selected = bank[indices, j]
    later = np.stack(
        [selected["peak"] / (bank["total"][40] / WIDTH), selected["at"], indices - 40]
    )
    ensure(np.isfinite(earlier).all() and np.isfinite(later).all(), "Non-finite score")
    if info["fallback"]:
        print("Short bank replayed", info["fallback"], file=sys.stderr)
    return earlier, later


def flags(data, cuts):
    left, right = [
        (v[0] > limit).any(axis=0) for v, limit in zip(data, cuts, strict=True)
    ]
    return [int(x.sum()) for x in (left, right, left | right, left & ~right)]


def localize(fit, cut, duration, plan, end):
    w = plan["target"]
    ref_mid = (plan["carrier"] + plan["frac"][:, None]) / SHORT
    ref_slope = plan["units"][:, None] / SHORT**2
    keep = (fit[0] > cut)[:, w]
    for second in (0.0, end):
        predicted = (
            fit[1][:, w] / duration
            + fit[2][:, w] * (second - duration / 2) / duration**2
        )
        expected = ref_mid + ref_slope * (second - SHORT / 2)
        keep &= np.abs(predicted - expected) <= 1 / end
    return keep.any(axis=0)


def study(first, extra, tmp):
    obs = load(first, extra)
    a = Tiled(tmp)
    b = GPU125(tmp)
    ref = tracks(obs, a, b)
    cal = design()["cal"]
    cut = [np.sort(v[0][:, cal], axis=1)[:, [-21]] for v in ref]
    pilot = tracks(noise(6102918), a, b)
    count = flags(pilot, cut)[0]
    scale = np.sort((pilot[1][0] / cut[1]).max(axis=0))[-1 - count]
    cut[1] *= scale
    ensure(flags(pilot, cut)[1] == count, "Tied pilot cutoff")
    result = {
        "pilot_count": count,
        "cuts": [v.ravel().tolist() for v in cut],
        "observed": flags(ref, cut),
    }
    for name, p, seed in [
        ("confirm", holdout(), 6102920),
        ("new", design(17123331), 17123332),
    ]:
        control = noise(seed)
        stats = {"noise": flags(tracks(control, a, b), cut)}
        pos = tracks(inject(obs if name == "confirm" else control, p), a, b)
        weak = p["amp"] == 0.0003
        first_flag = (pos[0][0] > cut[0]).any(axis=0)[p["target"]]
        for label, end in (("prefix", SHORT), ("extended", T)):
            old = localize(pos[0], cut[0], SHORT, p, end)
            extended = localize(pos[1], cut[1], T, p, end)
            stats[label] = {
                tag: [int(mask.sum()), int(mask[weak].sum())]
                for tag, mask in [
                    ("short", old),
                    ("long", extended),
                    ("union", old | extended),
                    ("refit", old | (first_flag & extended)),
                    ("lost_if_replaced", old & ~extended),
                ]
            }
        result[name] = stats
    result["fresh_noise"] = flags(tracks(noise(17123901), a, b), cut)
    return result


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        print(
            json.dumps(
                study(Path(sys.argv[1]), Path(sys.argv[2]), Path(folder)),
                indent=2,
                allow_nan=False,
            )
        )
