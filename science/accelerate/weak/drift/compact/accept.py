"""Reproduce the two existing campaigns and compare an independent synthetic channel."""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from confirm import direct_check, evaluate, holdout
from detection import analyze, best, hits, overlap
from engine import Compact, verify
from reference import UNITS, ZERO, digest, summary
from search import load_json
from signals import design, null, synthesize
from voltage import load


def synthetic_result(root, out):
    plan = design(6102924)
    indices = plan["target"].ravel()
    with np.load(out / "fresh/noise.npz") as ref:
        noise = best(ref)[0]
    with np.load(out / "fresh/injections.npz") as ref:
        scores, center, rate = best(ref)
    df = center[:, indices] - (plan["carrier"] + plan["frac"][:, None]).ravel()
    dr = rate[:, indices] - np.repeat(plan["units"], 256)
    result = {}
    for mode, c in load_json(root / "confirm/results.json").items():
        cut = np.array(c["sky_cut"])[:, None]
        flag = scores[:, indices] > cut
        correct = flag & (np.abs(df) + 0.5 * np.abs(dr) <= 1)
        result[mode] = {
            "cut": cut[:, 0].tolist(),
            "noise": overlap(noise > cut),
            "both_ends": hits(correct, plan),
        }
    return result


def run(folder, root, experiment):
    selected = load_json(experiment / "selection.json")["selected"]
    out = experiment / "acceptance"
    out.mkdir(exist_ok=False)
    e = Compact(out)
    raw = load(folder)
    results = {}
    for group, plan, seed in [
        ("fused", design(), 6102918),
        ("confirm", holdout(), 6102920),
        ("fresh", design(6102924), 6102923),
    ]:
        d = out / group
        d.mkdir()
        noise = null(seed)
        if group == "fused":
            # Use the actual, newly reduced sky results for both calibrations.
            with np.load(experiment / "pair-1/all_windows.npz") as sky:
                np.savez(d / "original.npz", **sky)
        for key in ["noise", "injections"]:
            label = group + "/" + key
            if key == "noise":
                x = noise
            else:
                x, stats = synthesize(noise if group == "fresh" else raw, plan)
                if group == "fresh":
                    direct_check(noise, x, stats, plan)
            h = digest(x)
            if (
                group == "fused"
                and h != load_json(root / "injections.json")[key]["inputs"]
            ):
                raise ValueError(f"{label} changed")
            if (
                group == "confirm"
                and h != load_json(root / "confirm/record.json")[key]["input"]
            ):
                raise ValueError(f"{label} changed")
            x.flags.writeable = False
            zero, data, info = e.compute(x, selected)
            if group == "fresh":
                y = e.full.run(x)
                truth = summary(y)
                if not np.array_equal(y[ZERO], zero):
                    raise ValueError("Uncorrected plane differs")
                np.savez(d / f"full-{key}.npz", **truth)
                info["zero_sha256"] = digest(zero)
                del y
                verify(data, truth)
            else:
                with np.load(root / group / f"{key}.npz") as truth:
                    verify(data, truth)
            path = d / (key + ".npz")
            np.savez(path, **data)
            info.update(
                input=h,
                archive=digest(path.read_bytes()),
                crossings=sum(len(data[f"above{j}"]) for j in range(len(UNITS))),
                matched_maxima=data["index"].size,
            )
            results[label] = info
            print(label, info["crossings"], info["fallback"], flush=True)
            with (out / "progress.jsonl").open("a") as log:
                log.write(json.dumps({label: info}) + "\n")
        del noise, x, zero
    if analyze(out / "fused", out / "detection.json") != load_json(
        root / "detection.json"
    ):
        raise ValueError("Pilot scoring changed")
    if evaluate(out) != load_json(root / "confirm/results.json"):
        raise ValueError("Confirmation scoring changed")
    report = {
        "selection": selected,
        "checks": results,
        "independent": synthetic_result(root, out),
    }
    with (out / "complete.json").open("x") as f:
        json.dump(report, f, indent=2, allow_nan=False)
    print("Pass", flush=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
