"""Exhaust the integer weight grid. Freeze a model before scoring the test split."""

import argparse
import hashlib
import itertools
import json
import time
from pathlib import Path

import numpy as np
from rank import FEATURES, OFF, ON, features, geometry, read_events


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_inputs(args):
    record = json.loads((args.simulation / "simulation.json").read_bytes())
    for name in ["samples", "events"]:
        file = args.day / (name + (".json" if name == "samples" else ".csv"))
        if sha(file) != record[name + "_sha256"]:
            raise ValueError(f"Changed {name}")
    observed = read_events(args.day / "events.csv")
    injected = json.loads((args.simulation / "fits.json").read_bytes())
    truth = json.loads((args.simulation / "truth.json").read_bytes())
    geom = geometry(json.loads((args.day / "samples.json").read_bytes()), observed)
    if (
        len(truth) != 1632
        or set(injected) != set(observed)
        or len(observed) != len(truth)
        or {r["id"] for r in truth} != set(observed)
    ):
        raise ValueError("Coverage error")
    return observed, injected, truth, geom


def dataset(inputs, start, stop):
    observed, injected, truth, geom = inputs
    examples = []
    for case in truth:
        if not start <= case["block"] < stop:
            continue
        key = case["id"]
        a = observed[key]
        b = injected[key]
        if len(b) != 6 or not key.startswith(f"C26-b{case['block']}-"):
            raise ValueError("Wrong case")
        on = [b[i] if i in ON else a[i] for i in range(6)]
        shared = [b[i] if i in case["references"] else on[i] for i in range(6)]
        row = []
        for group in [on, shared, a]:
            hi = max(group[i]["score"] for i in ON)
            lo = max(group[i]["score"] for i in OFF)
            row.append([*features(group, *geom), hi - lo, hi])
        examples.append(row)
    x = np.array(examples)
    if x.shape != ((stop - start) * 32, 3, 10) or not np.isfinite(x).all():
        raise ValueError("Wrong feature table")
    return x[:, :, :8].astype("i4"), x[:, :, 8], x[:, :, 9]


def budget(scores):
    """Select exactly a third in expectation, splitting ties without label-order bias."""
    n = len(scores)
    limit = np.partition(scores.ravel(), -n)[-n]
    top = scores > limit
    tied = scores == limit
    return top.astype(float) + tied * ((n - int(top.sum())) / int(tied.sum()))


def comparisons(x):
    delta = np.vstack(
        [x[:, 0] - np.roll(x[:, case], shift, axis=0) for shift in (0, -1) for case in (1, 2)]
    )
    return np.ascontiguousarray(delta.T, dtype="f4")


def exhaust(x):
    # All products and sums are small integers, exactly representable in float32.
    delta = comparisons(x)
    w = np.array(list(itertools.product(range(-2, 3), repeat=8)), dtype="i1")
    w = w[np.any(w, axis=1)]
    points = np.empty(len(w), dtype="i4")
    for start in range(0, len(w), 1024):
        y = w[start : start + 1024].astype("f4") @ delta
        points[start : start + len(y)] = np.count_nonzero(y > 0, axis=1) + np.count_nonzero(
            y >= 0, axis=1
        )
    order = np.lexsort((np.arange(len(w)), np.abs(w).sum(axis=1), -points))
    if len(w) != 390624:
        raise ValueError("Incomplete enumeration")
    return w, points, order


def save(path, obj):
    with path.open("x") as out:
        json.dump(obj, out, indent=2, allow_nan=False)
        out.write("\n")


def fit(args):
    t = time.perf_counter()
    inputs = read_inputs(args)
    train = dataset(inputs, 13, 39)[0]
    val = dataset(inputs, 39, 47)[0]
    begin = time.perf_counter()
    weights, points, order = exhaust(train)
    enumeration = time.perf_counter() - begin
    shortlist = order[:64]
    credit = np.array([budget(val @ weights[i])[:, 0].mean() for i in shortlist])
    index = shortlist[int(np.argmax(credit))]
    model = {
        "version": 1,
        "features": FEATURES,
        "weights": weights[index].tolist(),
        "task": "Prioritize six-scan groups. Keep every window.",
        "training_blocks": [13, 38],
        "selection_blocks": [39, 46],
        "injected_fits_sha256": sha(args.simulation / "fits.json"),
        "truth_sha256": sha(args.simulation / "truth.json"),
    }
    save(args.model, model)
    summary = {
        "training_groups": len(train),
        "selection_groups": len(val),
        "vectors": len(weights),
        "pair_comparisons_per_vector": 4 * len(train),
        "shortlist": len(shortlist),
        "training_credit": int(points[index]) / (8 * len(train)),
        "validation_recall": float(credit.max()),
        "enumeration_s": enumeration,
        "fit_total_s": time.perf_counter() - t,
        "model_sha256": sha(args.model),
    }
    save(args.report, summary)
    print(json.dumps(summary))


def describe(scores):
    selected = budget(scores)
    paired = scores[:, 0] - scores[:, 1]
    return {
        "target_only_recall": float(selected[:, 0].mean()),
        "selected_by_case": selected.sum(axis=0).tolist(),
        "paired_credit": float(np.mean((paired > 0) + 0.5 * (paired == 0))),
        "ties_with_shared": int(np.sum(paired == 0)),
    }


def evaluate(args):
    t = time.perf_counter()
    model = json.loads(args.model.read_bytes())
    if model["truth_sha256"] != sha(args.simulation / "truth.json") or model[
        "injected_fits_sha256"
    ] != sha(args.simulation / "fits.json"):
        raise ValueError("Different simulation")
    inputs = read_inputs(args)
    x, diff, high = dataset(inputs, 47, 64)
    score = x @ np.array(model["weights"])
    methods = {"model": score, "on_minus_off": diff, "on_only": high}
    strata = np.array([r["amplitude"] for r in inputs[2] if r["block"] >= 47])
    description = {k: describe(v) for k, v in methods.items()}
    for k, v in methods.items():
        advance = budget(v)[:, 0]
        description[k]["target_only_recall_by_amplitude"] = {
            str(a): float(advance[strata == a].mean()) for a in [2, 4, 6, 10]
        }
    rng = np.random.default_rng(20261216)
    bootstrap = []
    for _ in range(2000):
        idx = (rng.integers(0, 17, 17)[:, None] * 32 + np.arange(32)).ravel()
        bootstrap.append(budget(score[idx])[:, 0].mean() - budget(diff[idx])[:, 0].mean())
    result = {
        "test_blocks": [47, 63],
        "groups": len(x),
        "cases": len(x) * 3,
        "priority_budget": len(x),
        "case_order": ["target_only", "shared", "original"],
        "metrics": description,
        "difference": description["model"]["target_only_recall"]
        - description["on_minus_off"]["target_only_recall"],
        "paired_block_bootstrap_95": np.quantile(bootstrap, [0.025, 0.975]).tolist(),
        "test_s": time.perf_counter() - t,
        "model_sha256": sha(args.model),
    }
    save(args.report, result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=["fit", "evaluate"])
    for item in ("day", "simulation", "model", "report"):
        p.add_argument(item, type=Path)
    opts = p.parse_args()
    (fit if opts.stage == "fit" else evaluate)(opts)
