"""Fit the eight integer coefficients and evaluate on separate frequency blocks."""

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from bank import DF, DT, FAMILIES, HERE
from model import (
    FEATURES,
    calibrate,
    check_model,
    features,
    load_array,
    standardize,
    survey,
)
from run import digest, version
from simulate import TEST, TRAIN, VALID, active, plan

sys.path.insert(0, str(HERE.parent / "ranking"))
from train import budget, describe, exhaust, save


def localized(fit, c):
    _, rate, center, t, d, _ = fit
    rows = active(c)
    delta = abs(
        center - c["offset"] + (rate - c["rate"]) * DT / DF * (rows[[0, -1]] - 24)
    )
    dt = abs(t - c["row"])
    if c["family"] == 0:
        time_ok = dt == 0
    elif c["family"] == 1:
        time_ok = dt <= 2
    elif c["family"] == 2:
        time_ok = dt <= 1 and d == c["scale"]
    else:
        time_ok = d == c["scale"] and min(dt, d - dt) <= 1
    return bool(time_ok and delta.max() <= max(2, abs(c["rate"] * DT / DF)))


def dataset(model, raw, injected, cases, blocks):
    x = []
    base = []
    truth = []
    for c in cases:
        b = c["block"]
        if b not in blocks:
            continue
        j = c["window"]
        on = 2 * c["pair"]
        f = c["family"]
        original = raw[b][:, j]
        target = original.copy()
        target[on] = injected[b][on, j]
        shared = target.copy()
        shared[on + 1] = injected[b][on + 1, j]
        best = standardize(target[on], model)[:, f].argmax()
        loc = localized(target[on, best, f], c)
        cases_x = []
        baseline = []
        for group in (target, shared, original):
            v, ref, _ = features(group, model)
            cases_x.append(v)
            baseline.append(ref)
        x.append(cases_x)
        base.append(baseline)
        truth.append((f, c["level"], loc, c["rate"]))
    assert len(x) == len(blocks) * 72
    return np.array(x), np.array(base), np.array(truth)


def read(a, blocks):
    meta = json.loads(a.manifest.read_bytes())
    info = json.loads((a.simulation / "simulation.json").read_bytes())
    cpath = a.simulation / "cases.json"
    cases = json.loads(cpath.read_bytes())
    if (
        cases != list(plan())
        or info["engine"] != version()
        or info["cases"] != digest(cpath)
        or info["manifest"] != digest(a.manifest)
    ):
        raise ValueError("Simulation version mismatch")
    raw = {b: x for b, _, x in survey(meta, a.folder, blocks)}
    inj = {
        b: load_array(a.simulation / f"block-{b}.npy", info["files"][f"block-{b}.npy"])
        for b in blocks
    }
    return raw, inj, cases


def fit(a):
    t = time.perf_counter()
    inputs = read(a, TRAIN + VALID)
    model = calibrate(np.stack([inputs[0][b] for b in TRAIN]))
    x = dataset(model, *inputs, TRAIN)[0]
    val = dataset(model, *inputs, VALID)[0]
    coeff, points, order = exhaust(x)
    top = order[:64]
    credit = np.array([budget(val @ coeff[i])[:, 0].mean() for i in top])
    win = top[credit.argmax()]
    model.update(
        version=2,
        engine=version(),
        features=FEATURES,
        weights=coeff[win].tolist(),
        simulation=digest(a.simulation / "simulation.json"),
        training_blocks=TRAIN,
        validation_blocks=VALID,
        purpose="Review order only. Retain all windows.",
    )
    check_model(model)
    save(a.model, model)
    stats = {
        "training": len(x),
        "selection": len(val),
        "tried": len(order),
        "shortlist": len(top),
        "train_pair_credit": float(points[win] / (len(x) * 8)),
        "selection_recall": float(credit.max()),
        "seconds": time.perf_counter() - t,
        "model_sha256": digest(a.model),
    }
    save(a.report, stats)
    print(json.dumps(stats))


def evaluate(a):
    model = json.loads(a.model.read_bytes())
    check_model(model)
    if model["simulation"] != digest(a.simulation / "simulation.json"):
        raise ValueError("Changed simulation")
    x, ref, truth = dataset(model, *read(a, TEST), TEST)
    score = x @ model["weights"]
    m = budget(score)[:, 0]
    r = budget(ref)[:, 0]

    def metrics(ix):
        return {
            "cases": int(ix.sum()),
            "localized": int(truth[ix, 2].sum()),
            "review_model": float(m[ix].mean()),
            "review_baseline": float(r[ix].mean()),
        }

    result = {
        "test_blocks": TEST,
        "target_cases": len(x),
        "queue": len(x) * 3,
        "slots": len(x),
        "model": describe(score),
        "baseline": describe(ref),
        "by_family": {fam: metrics(truth[:, 0] == i) for i, fam in enumerate(FAMILIES)},
        "by_level": {str(v): metrics(truth[:, 1] == v) for v in (5, 12)},
        "outside_old_drift": metrics((np.abs(truth[:, 3]) > 2) & (truth[:, 0] != 0)),
        "at_drift_limit": metrics((np.abs(truth[:, 3]) == 50) & (truth[:, 0] != 0)),
        "model_sha256": digest(a.model),
    }
    save(a.report, result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=["fit", "evaluate"])
    for name in ("manifest", "folder", "simulation", "model", "report"):
        p.add_argument(name, type=Path)
    args = p.parse_args()
    (fit if args.stage == "fit" else evaluate)(args)
