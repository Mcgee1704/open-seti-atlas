"""Frozen persistent-line pilot. No production thresholds are changed."""

import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
from stack import Engine, geometry, read

LEVELS = (0.4, 0.65, 0.85, 1.05)
BLOCKS = tuple(range(28, 44))
NAMES = ("single", "combined")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def line(x, geom, rate, off, amp, on_only):
    t, df, dt = geom
    r = np.arange(294)
    if on_only:
        r = r[(r // 49) % 2 == 0]
    center = 900 + off + rate * t[r] / df
    col = np.floor(center[:, None]).astype(int) + np.arange(-9, 11)
    if col.min() < 0 or col.max() >= 1801:
        raise ValueError("Injection out of bounds")
    subs = (np.arange(17) + 0.5) / 17 - 0.5
    k = np.mean(
        np.sinc(col[:, :, None] - center[:, None, None] - rate * subs * dt / df) ** 2,
        axis=2,
    )
    k /= k.sum(axis=1, keepdims=True)
    if on_only:
        rows = x[r].astype(float)
        scale = 1.4826 * np.median(
            np.abs(rows - np.median(rows, axis=1, keepdims=True)), axis=1
        )
    else:
        scale = np.full(len(r), np.sqrt(34))
    x[r[:, None], col] += amp * k * scale[:, None]


def synthetic(rng, geom, rfi):
    x = rng.standard_gamma(34, size=(294, 1801), dtype=np.float32)
    if rfi:
        line(x, geom, 0, rng.uniform(-465, -10), rng.uniform(1, 4), False)
        line(
            x,
            geom,
            rng.uniform(-0.25, 0.25),
            rng.uniform(10, 465),
            rng.uniform(1, 4),
            False,
        )
    return x


def controls(engine, out, seed):
    rng = np.random.default_rng(seed)
    scores = []
    started = time.perf_counter()
    for j in range(1024):
        scores.append(engine.fit(synthetic(rng, engine.geom, j >= 512)))
        if j % 128 == 127:
            print(out.name, j + 1, round(time.perf_counter() - started, 3), flush=True)
    np.save(out, np.stack(scores), allow_pickle=False)
    return time.perf_counter() - started


def interval(values):
    rng = np.random.default_rng(6102724)
    d = values.reshape(16, 32).mean(axis=1)
    return np.quantile(
        d[rng.integers(16, size=(2000, 16))].mean(axis=1), [0.025, 0.975]
    ).tolist()


def evaluate(out, geom, repeat=False, cautious=False):
    def get(name):
        return np.load(out / f"{name}.npy", allow_pickle=False)

    cal = get("cal")[:, :, 0]
    control = get("control")[:, :, 0]
    measured = get("original")[:, :, 0]
    truth = get("truth")
    fits = get("fits")
    cutoff = np.sort(cal, axis=0)[-11]
    if cautious:
        cutoff[1] = np.sort(cal[:, 1])[-2]
    positive = fits[:, :, 0] > cutoff
    err = abs(
        (fits[:, :, 2] - truth[:, None, 2])[:, :, None]
        + (fits[:, :, 1] - truth[:, None, 1])[:, :, None] * geom[0][[0, -1]] / geom[1]
    )
    recovered = positive & (err.max(axis=2) <= 1)
    results = {}
    for i, name in enumerate(("single", "repeat") if repeat else NAMES):
        results[name] = {
            "threshold": float(cutoff[i]),
            "calibration_flags": int((cal[:, i] > cutoff[i]).sum()),
            "test_noise_flags": int((control[:512, i] > cutoff[i]).sum()),
            "test_rfi_flags": int((control[512:, i] > cutoff[i]).sum()),
            "real_unmodified_flags": int((measured[:, i] > cutoff[i]).sum()),
            "all_crossings_with_injections": int(positive[:, i].sum()),
            "recovered": int(recovered[:, i].sum()),
            "recovered_by_amplitude": {
                str(a): int(recovered[truth[:, 0] == a, i].sum()) for a in LEVELS
            },
        }
    delta = recovered[:, 1].astype(int) - recovered[:, 0]
    fp = (control > cutoff).astype(int)
    fp_delta = fp[:, 1] - fp[:, 0]
    rng = np.random.default_rng(6102724)
    ix = rng.integers(512, size=(2000, 512))
    iy = rng.integers(512, size=(2000, 512)) + 512
    return {
        "recovery": results,
        "cases": len(fits),
        "per_level": 128,
        "controls_per_stratum": 512,
        "added": int((delta > 0).sum()),
        "lost_standalone": int((delta < 0).sum()),
        "joint_union": int(recovered.any(axis=1).sum()),
        "control_union": int(fp.any(axis=1).sum()),
        "real_unmodified_union": int((measured > cutoff).any(axis=1).sum()),
        "paired_delta": float(delta.mean()),
        "paired_block_95": interval(delta),
        "false_alarm_delta_per_1000": float(1000 * fp_delta.mean()),
        "paired_false_alarm_95_per_1000": np.quantile(
            500 * (fp_delta[ix].mean(axis=1) + fp_delta[iy].mean(axis=1)),
            [0.025, 0.975],
        ).tolist(),
    }


def pilot(a):
    t = time.perf_counter()
    out = a.output
    out.mkdir(parents=True, exist_ok=False)
    meta = json.loads(a.manifest.read_bytes())
    geom = geometry(meta)
    engine = Engine(geom, out, repeat=a.repeat)
    seed_delta = 100 if a.repeat else 0
    blocks = tuple(range(21, 28)) + tuple(range(44, 53)) if a.repeat else BLOCKS
    timings = {"setup": time.perf_counter() - t}
    for path, seed in [("cal", 6102721), ("control", 6102722)]:
        timings[path] = controls(engine, out / (path + ".npy"), seed + seed_delta)
    t0 = time.perf_counter()
    rng = np.random.default_rng(6102723 + seed_delta)
    fits, base, truth, ids = [], [], [], []
    for b, key, x in read(meta, a.cache, blocks):
        j = len(truth) % 32
        if not j:
            levels = rng.permutation(np.repeat(LEVELS, 8))
        amp = levels[j]
        slope = rng.uniform(-0.30, 0.30)
        offset = rng.uniform(-474, 474)
        base.append(engine.fit(x))
        y = x.copy()
        line(y, geom, slope, offset, amp, True)
        fits.append(engine.fit(y))
        truth.append([amp, slope, offset])
        ids.append(key)
    if len(set(ids)) != 512:
        raise ValueError("Missing or repeated windows")
    for name, obj in [
        ("fits", fits),
        ("original", base),
        ("truth", truth),
        ("ids", ids),
    ]:
        np.save(out / (name + ".npy"), np.asarray(obj), allow_pickle=False)
    timings["real_pairs"] = time.perf_counter() - t0
    hashes = {p.name: digest(p) for p in sorted(out.glob("*.npy"))}
    (out / "frozen.json").write_text(json.dumps(hashes, indent=2))
    stats = evaluate(out, geom, a.repeat)
    if a.repeat:
        stats["cautious"] = evaluate(out, geom, True, True)
    stats["blocks"] = blocks
    timings["total"] = time.perf_counter() - t
    stats["timing_s"] = timings
    stats["manifest_sha256"] = digest(a.manifest)
    (out / "results.json").write_text(json.dumps(stats, indent=2) + "\n")
    print(json.dumps(stats))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("manifest", "cache", "output"):
        p.add_argument(name, type=Path)
    p.add_argument("--repeat", action="store_true")
    pilot(p.parse_args())
