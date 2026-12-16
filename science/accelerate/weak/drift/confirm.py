"""Fresh control and off-grid injection check of a stricter supplemental list."""

import argparse
import json
from pathlib import Path

import numpy as np
from detection import best, hits, overlap, threshold
from gpu import GPU
from reference import WINDOW, N, digest, summary
from signals import design, null, synthesize
from voltage import load


def holdout():
    first = design()
    plan = design(6102921)
    plan["target"] = first["sky"].reshape(16, 256)
    plan["cal"] = first["cal"]
    plan["sky"] = first["target"].ravel()
    return plan


def direct_check(x, y, meta, plan):
    """Check time samples by summing 4096 explicit, nonperiodic chirps."""
    sample = np.random.default_rng(6102922).integers(0, N, 64)
    k = plan["target"] * WINDOW + plan["carrier"]
    for i in sample:
        # Keep the integer carrier calculation exact even at large indices.
        u = i / N - 0.5
        turns = (
            (k * i % N) / N
            + plan["frac"][:, None] * u
            + 0.5 * plan["units"][:, None] * u**2
        )
        a = np.sum(
            plan["amp"] * np.exp(1j * (2 * np.pi * turns + plan["phase"])), axis=(1, 2)
        )
        expected = x[i] + (a * np.array(meta["rms"])).view("f8")
        if not np.array_equal(np.clip(np.rint(expected), -128, 127), y[i]):
            raise ValueError(f"Synthesis check at sample {i} failed")
    return len(sample)


def cutoffs(train, cal, cautious):
    cut = threshold(train, cal)
    if cautious:
        cut[1, 0] = np.sort(train[1, cal])[-2]
    return cut


def evaluate(root):
    plan = holdout()
    source = root / "fused"
    case = root / "confirm"

    def read(path):
        with np.load(path) as r:
            return best(r)

    original = read(source / "original.npz")[0]
    null_cal = read(source / "noise.npz")[0]
    noise = read(case / "noise.npz")[0]
    power, center, rate = read(case / "injections.npz")
    targets = plan["target"].ravel()
    df = center[:, targets] - (plan["carrier"] + plan["frac"][:, None]).ravel()
    dr = rate[:, targets] - np.repeat(plan["units"], 256)
    result = {}
    for mode in ("ordinary", "cautious"):
        cut = cutoffs(original, plan["cal"], mode == "cautious")
        simulated = cutoffs(null_cal, plan["cal"], mode == "cautious")
        flag = power[:, targets] > cut
        mid = flag & (np.abs(df) <= 1)
        ends = flag & (np.abs(df) + 0.5 * np.abs(dr) <= 1)
        result[mode] = {
            "sky_cut": cut[:, 0].tolist(),
            "noise_cut": simulated[:, 0].tolist(),
            "original_windows": overlap(original[:, targets] > cut),
            "held_out_noise": overlap(noise > simulated),
            "held_out_noise_sky_cut": overlap(noise > cut),
            "midpoint": hits(mid, plan),
            "both_ends": hits(ends, plan),
        }
    return result


def run(folder, root):
    d = root / "confirm"
    d.mkdir(exist_ok=False)
    plan = holdout()
    gpu = GPU(d)
    x = load(folder)
    y, meta = synthesize(x, plan)
    meta["direct_samples"] = direct_check(x, y, meta, plan)
    for name in ("injections", "noise"):
        if name == "noise":
            y = null(6102920)
        data = {}
        for merge in (True, False):
            a = gpu.run(y, merge)
            data[str(merge)] = digest(a)
            if merge:
                np.savez(d / f"{name}.npz", **summary(a))
            del a
        if data["True"] != data["False"]:
            raise ValueError("Full GPU bank changed")
        meta[name] = {
            "input": digest(y),
            "power": data,
            "summary": digest((d / f"{name}.npz").read_bytes()),
        }
        print(name, meta[name], flush=True)
    (d / "record.json").write_text(json.dumps(meta, indent=2))
    stats = evaluate(root)
    with (d / "results.json").open("x") as f:
        json.dump(stats, f, indent=2, allow_nan=False)
    for mode, r in stats.items():
        print(mode, r["both_ends"]["union"], r["held_out_noise"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("root", type=Path)
    a = p.parse_args()
    run(a.folder, a.root)
