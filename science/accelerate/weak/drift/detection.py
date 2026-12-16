"""Score frozen control, original and injected outputs without changing thresholds."""

import json
from pathlib import Path

import numpy as np
from reference import GROUPS, UNITS, ZERO
from signals import LEVELS, design


def best(result):
    powers = result["power"]
    if (
        powers.shape != (len(UNITS), GROUPS)
        or not np.isfinite(powers).all()
        or not (result["mean"] > 0).all()
    ):
        raise ValueError("Invalid input summaries")
    r = np.stack([np.full(GROUPS, ZERO), powers.argmax(axis=0)])
    j = np.arange(GROUPS)
    return powers[r, j] / result["mean"], result["index"][r, j], UNITS[r]


def threshold(score, cal):
    return np.sort(score[:, cal], axis=1)[:, -21, None]


def overlap(flags):
    orig, bank = flags
    return {
        "zero": int(orig.sum()),
        "bank": int(bank.sum()),
        "both": int((orig & bank).sum()),
        "only_zero": int((orig & ~bank).sum()),
        "only_bank": int((bank & ~orig).sum()),
        "union": int((orig | bank).sum()),
    }


def controls(scores, plan):
    cut = threshold(scores, plan["cal"])
    flags = scores > cut
    return {
        "cut": cut[:, 0].tolist(),
        "calibration": overlap(flags[:, plan["cal"]]),
        "held_out": overlap(flags[:, plan["sky"]]),
        "original_target_positions": overlap(flags[:, plan["target"].ravel()]),
    }


def hits(flags, plan):
    rate = flags.mean(axis=1)
    delta = flags[1].astype(float) - flags[0]
    groups = delta.reshape(16, -1).mean(axis=1)
    idx = np.random.default_rng(6102919).integers(0, 16, (5000, 16))
    levels = [overlap(flags[:, plan["amp"].ravel() == a]) for a in LEVELS]
    return dict(
        **overlap(flags),
        fractions=rate.tolist(),
        per_level=levels,
        bank_minus_zero=float(delta.mean()),
        interval=np.quantile(groups[idx].mean(axis=1), [0.025, 0.975]).tolist(),
    )


def analyze(folder, out):
    plan = design()
    target = plan["target"].ravel()
    original, synthetic, noise = [
        best(np.load(folder / f"{key}.npz"))
        for key in ["original", "injections", "noise"]
    ]
    sky = controls(original[0], plan)
    false = controls(noise[0], plan)
    cut = threshold(original[0], plan["cal"])
    flag = (synthetic[0] > cut)[:, target]
    center = synthetic[1][:, target]
    rate = synthetic[2][:, target]
    df = center - (plan["carrier"] + plan["frac"][:, None]).ravel()
    drift = rate - np.repeat(plan["units"], 256)
    mid = flag & (abs(df) <= 1)
    ends = flag & (abs(df) + 0.5 * abs(drift) <= 1)
    report = {
        "levels": LEVELS.tolist(),
        "sky": sky,
        "noise": false,
        "positive_groups": len(target),
        "raw_crossings": overlap(flag),
        "midpoint": hits(mid, plan),
        "both_ends": hits(ends, plan),
        "units": plan["units"].tolist(),
        "offset": plan["frac"].tolist(),
    }
    with out.open("x") as f:
        json.dump(report, f, indent=2, allow_nan=False)
    return report


def compare_results(a, b):
    for key in ("original", "injections", "noise"):
        left = np.load(a / f"{key}.npz")
        right = np.load(b / f"{key}.npz")
        if not (
            np.array_equal(left["index"], right["index"])
            and np.array_equal(left["power"], right["power"])
            and np.array_equal(left["mean"], right["mean"])
        ):
            raise ValueError(f"{key} summary changed")
        for j in range(len(UNITS)):
            if not np.array_equal(left[f"above{j}"], right[f"above{j}"]):
                raise ValueError(f"{key} crossing change for {j}")


if __name__ == "__main__":
    import sys

    root = Path(sys.argv[1])
    compare_results(root / "plain", root / "fused")
    report = analyze(root / "fused", root / "detection.json")
    print(json.dumps(report))
