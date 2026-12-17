"""Audit aggregate controls and optional independent replay. No archive access."""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np


def check(ok, name):
    if not ok:
        raise ValueError(f"Check failed for {name}")


def verify(summary, replay=None):
    ref = summary["replication"]
    for name in ("confirm", "new"):
        case = ref[name]
        for horizon in ("prefix", "extended"):
            row = case[horizon]
            for i, size in enumerate((4096, 1024)):
                old, long, union, refit, lost = (
                    row[k][i]
                    for k in ("short", "long", "union", "refit", "lost_if_replaced")
                )
                check(0 <= old <= refit <= union <= size, "preserved localizations")
                check(0 <= lost <= old and long + lost == union, "replacement losses")
        for i, (tag, n) in enumerate((("all", 256), ("weak", 64))):
            counts = np.asarray(summary["paired_union_gains_by_group"][name][tag])
            check(
                counts.shape == (16,) and np.all((counts >= 0) & (counts <= n)),
                "group sizes",
            )
            row = case["prefix"]
            check(counts.sum() == row["union"][i] - row["short"][i], "paired gains")
            ix = np.random.default_rng(17123511).integers(0, 16, (5000, 16))
            ci = np.quantile((counts[ix] / n).mean(axis=1) * 100, [0.025, 0.975])
            print(
                name,
                tag,
                "gain in points",
                round(100 * counts.mean() / n, 3),
                "95% interval",
                ci,
            )
    for old, long, union, lost in (
        ref["observed"],
        ref["confirm"]["noise"],
        ref["new"]["noise"],
        ref["fresh_noise"],
    ):
        check(
            0 <= lost <= old <= union <= 10240 and long + lost == union, "window union"
        )
    runs = summary["timing_33"]
    for t in runs:
        check(
            abs(t["read_s"] + t["compute_s"] + t["write_s"] - t["seconds"]) < 1e-5,
            "timing",
        )
    print(
        "First pass ratio",
        runs[0]["seconds"] / np.median([t["seconds"] for t in runs[1:]]),
    )
    print(
        "Spacing in Hz",
        summary["samples_per_second"] / (np.array(summary["blocks"]) * 524288),
    )
    if replay is not None:
        for key in ref:
            if key == "cuts":
                for a, b in zip(ref[key], replay[key], strict=True):
                    check(np.allclose(a, b, rtol=1e-6, atol=0), "calibration")
            else:
                check(ref[key] == replay[key], key)
        print("All replay counts match.")


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    data = json.loads((here / "measurements.json").read_text())
    for name, expected in data["protocol_sha256"].items():
        plan = here.parents[1] / "accelerate/weak/drift/compact/longer" / name
        check(hashlib.sha256(plan.read_bytes()).hexdigest() == expected, name)
    verify(
        data, json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv) > 1 else None
    )
