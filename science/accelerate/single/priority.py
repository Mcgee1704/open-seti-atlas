"""Fit an experimental priority score. Every original spectrum still needs a full search."""

import argparse
import csv
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from bench import CACHE, DAY, load, matched, metadata, pointer, setup

CUT = 5.359151704977687
BATCH = 192


def classify(device, x, model, training=False):
    if (
        x.dtype != np.float32
        or x.shape[1:] != (49, 1801)
        or len(x) % 32
        or len(x) > BATCH
        or model.dtype != np.float32
        or model.shape != (9,)
    ):
        raise ValueError("Bad batch")
    scores = np.empty(len(x), "f4")
    features = np.empty((len(x), 8), "f4") if training else None
    t = np.zeros(2)
    if device.rank_batch(
        len(x),
        pointer(x),
        pointer(model),
        pointer(scores),
        pointer(features) if training else None,
        pointer(t),
    ):
        raise ValueError("Ranking failed")
    if not np.all(np.isfinite(scores)):
        raise ValueError("Invalid scores")
    return scores, features, t


def fit_model(x, y):
    # Regularized logistic regression via Newton updates. Only training data set the scale.
    x = x.astype("f8")
    center = x.mean(0)
    scale = x.std(0)
    a = np.column_stack(((x - center) / scale, np.ones(len(x))))
    beta = np.zeros(a.shape[1])
    penalty = np.diag([10.0] * 8 + [0.0])
    for _ in range(16):
        p = 1 / (1 + np.exp(-np.clip(a @ beta, -40, 40)))
        h = a.T @ (a * (p * (1 - p))[:, None]) + penalty
        beta -= np.linalg.solve(h, a.T @ (p - y) + penalty @ beta)
    w = beta[:8] / scale
    return np.array([*w, beta[8] - w @ center], "f4")


def verified(task):
    x = load(CACHE, task)
    for row, (_, digest) in zip(x, task[-1], strict=True):
        if matched.file_digest(row) != digest:
            raise ValueError("Corrupt input")
    if not np.all(np.isfinite(x)) or np.any(x <= 0):
        raise ValueError("Invalid data")
    return x


def dataset(tasks, events, device, model, training):
    scores = []
    labels = []
    features = []
    times = []
    start = time.perf_counter()
    with ThreadPoolExecutor(4) as pool:
        for i in range(0, len(tasks), 6):
            group = tasks[i : i + 6]
            batch = np.concatenate(list(pool.map(verified, group)))
            y = [events[task[0], key] > CUT for task in group for key, _ in task[-1]]
            result, part, t = classify(device, batch, model, training)
            scores.extend(result)
            labels.extend(y)
            times.append(t)
            if training:
                features.append(part)
    elapsed = time.perf_counter() - start
    return (
        np.array(scores),
        np.array(labels),
        np.vstack(features) if training else None,
        {
            "wall_s": elapsed,
            "batches": len(times),
            "upload_s": sum(v[0] for v in times),
            "gpu_s": sum(v[1] for v in times),
            "spectra": len(labels),
            "gpu_batch_s": [v[1] for v in times],
        },
    )


def synthetic(tasks, device, model, seed, training, base):
    # A balanced amplitude sweep on separate backgrounds, stratified across all six scans.
    dt, df = tasks[0][2:4]
    samples = np.concatenate([verified(t) for t in tasks[:6]])
    amps = np.tile([2, 4, 8, 16], 48)
    truth = []
    for i, x in enumerate(samples):
        sim, label = matched.inject(x, df, dt, seed + i, (2, 3, 4, 6, 8, 12, 16)[i % 7], amps[i])
        samples[i] = sim
        truth.append(label)

    def check(i):
        fit = matched.detect_shape(samples[i], df, dt, base)
        return fit["score"] > CUT and matched.match(fit, truth[i], 49, dt, df)["localizes"]

    with ThreadPoolExecutor(4) as pool:
        ok = np.array(list(pool.map(check, range(len(samples)))), bool)
    scores, features, _ = classify(device, samples, model, training)
    return scores, features, ok, amps


def quality(y, selected):
    return {
        "total": len(y),
        "reference": int(y.sum()),
        "prioritized": int(np.sum(selected)),
        "prioritized_reference": int(np.sum(y & selected)),
        "missed_reference": int(np.sum(y & ~selected)),
        "prioritized_below_cut": int(np.sum(~y & selected)),
    }


def run(args):
    with (DAY / "events.csv").open() as fp:
        events = {(r["scan"], r["window_id"]): float(r["score"]) for r in csv.DictReader(fp)}
    manifest = json.loads((DAY / "samples.json").read_bytes())
    train = metadata(manifest, range(13, 44))
    val = metadata(manifest, range(44, 48))
    t = time.perf_counter()
    device, _, _ = setup(args.library, 0, BATCH, train, ranking=args.tracks)
    if device.prepare_rank(args.tracks):
        raise ValueError("Cannot initialize ranking")
    report = {"tracks": args.tracks, "setup_s": time.perf_counter() - t}
    if not args.test:
        model = np.zeros(9, "f4")
        _, y, x, _ = dataset(train, events, device, model, True)
        _, sx, sy, _ = synthetic(train, device, model, 14001, True, args.baseline)
        model = fit_model(np.vstack((x, sx)), np.r_[y, sy])
        scores, y, _, times = dataset(val, events, device, model, False)
        threshold = float(np.quantile(scores, 0.75))
        report.update(
            weights=model.tolist(),
            threshold=threshold,
            validation=quality(y, scores >= threshold),
            timings=times,
        )
        with args.model.open("x") as fp:
            json.dump(report, fp, indent=2, allow_nan=False)
    else:
        saved = json.loads(args.model.read_bytes())
        if saved["tracks"] != args.tracks:
            raise ValueError("Wrong feature set")
        model = np.array(saved["weights"], "f4")
        threshold = saved["threshold"]
        test = metadata(manifest, range(48, 64))
        scores, y, _, times = dataset(test, events, device, model, False)
        report.update(test=quality(y, scores >= threshold), timings=times)
        sim, _, ok, amps = synthetic(test, device, model, 90001, False, args.baseline)
        report["injections"] = {
            str(a): quality(ok[amps == a], sim[amps == a] >= threshold) for a in [2, 4, 8, 16]
        }
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("library", type=Path)
    p.add_argument("baseline", type=Path)
    p.add_argument("model", type=Path)
    p.add_argument("--test", action="store_true")
    p.add_argument("--tracks", type=int, choices=(1, 3), default=3)
    run(p.parse_args())
