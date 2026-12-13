"""Measure the benefit and cost of a six-of-eight interrupted-line search."""

import argparse, ctypes, hashlib, math
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
import numpy as np
from search import HERE, MID, OFFSETS, inject, match, read, write, file_digest
from matched import kernel, detect_shape
from recurrence import series
from summarize import table, count
from survey import CENTERS


@lru_cache(maxsize=4)
def broad_kernel(n, dt, df):
    rates, phases, starts, _ = kernel(n, dt, df)
    centers = rates[:, None] * (np.arange(n) - (n - 1) / 2) * dt / df + phases[:, None]
    bins = np.arange(-7, 8) + np.rint(centers)[:, :, None]
    sub = (np.arange(9) + 0.5) / 9 - 0.5
    delta = (
        bins[:, :, :, None]
        - centers[:, :, None, None]
        - rates[:, None, None, None] * sub * dt / df
    )
    w = np.exp(-0.5 * (delta / 1.25) ** 2).mean(axis=-1)
    w /= np.linalg.norm(w, axis=-1, keepdims=True)
    return rates, phases, starts, np.ascontiguousarray(w)


@lru_cache(maxsize=1)
def native(library):
    f = ctypes.CDLL(str(library.resolve())).strongest_eight
    ptr = np.ctypeslib.ndpointer
    f.argtypes = [
        ptr(np.float32, flags="C_CONTIGUOUS"),
        ctypes.c_int,
        ctypes.c_int,
        ptr(np.int32, flags="C_CONTIGUOUS"),
        ptr(np.float64, flags="C_CONTIGUOUS"),
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ptr(np.float64, flags="C_CONTIGUOUS"),
    ]
    f.restype = ctypes.c_int
    return f


def detect(arr, df, dt, shapelib, gaplib):
    z = np.ascontiguousarray(series(arr))
    rates, phases, starts, weights = broad_kernel(len(z), dt, df)
    out = np.zeros((2, 4))
    err = native(gaplib)(
        z, *z.shape, starts, weights, len(rates), 15, len(OFFSETS), out
    )
    if err:
        raise ValueError(err)
    fits = {"shape": detect_shape(arr, df, dt, shapelib)}
    for m, (v, p, t, c) in zip(("broad8", "best6of8"), out):
        j = int(p)
        fits[m] = dict(
            score=v,
            start_row=int(t),
            duration_rows=8,
            offset_bin_at_scan_midpoint=float(OFFSETS[int(c)] + phases[j]),
            rate_hz_s=float(rates[j]),
        )
    return fits


def simulated(arr, dt, df, seed, amp):
    rng = np.random.default_rng(seed)
    n = len(arr)
    z = arr.astype("f8", copy=True)
    start = int(rng.integers(0, n - 7))
    offset = float(rng.uniform(-320, 320))
    rate = float(rng.uniform(-1.9, 1.9))
    width = float(rng.uniform(0.7, 1.8))
    gaps = sorted(rng.choice(np.arange(1, 7), size=2, replace=False).tolist())
    jitter = rng.uniform(-0.4, 0.4, 8)
    weights = rng.lognormal(0, 0.35, 8)
    active = [i for i in range(8) if i not in gaps]
    weights /= weights[active].mean()
    for i in active:
        r = start + i
        row = z[r]
        sigma = 1.4826 * np.median(np.abs(row - np.median(row)))
        center = MID + offset + rate * (r - (n - 1) / 2) * dt / df + jitter[i]
        bins = np.arange(round(center) - 13, round(center) + 14)
        sub = (np.arange(13) + 0.5) / 13 - 0.5
        d = bins[:, None] - center - rate * sub * dt / df
        g = np.mean(np.exp(-0.5 * (d / width) ** 2), axis=-1)
        row[bins] += amp * weights[i] * sigma * g / g.sum()
    return z, dict(
        start_row=start,
        duration_rows=8,
        rate_hz_s=rate,
        offset_bin_at_scan_midpoint=offset,
        amplitude=amp,
        sigma_bins=width,
        missing_rows=gaps,
    )


def task(item):
    band, b, c, cache, dest, shape, gaps = item
    key = f"{band}-b{b}-f{c}"
    file = dest / (key + ".json")
    if file.exists():
        return read(file)
    man = read(HERE / f"survey-{band.lower()}-samples.json")
    scans = sorted(man)
    fits = {}
    injs = []
    for scan in scans:
        v = man[scan]
        h = v["header"]
        dt = h["tsamp"]
        df = h["foff"] * 1e6
        arr = np.load(
            cache / band.lower() / f"{scan}-{b}.npy", allow_pickle=False, mmap_mode="r"
        )[CENTERS.index(c)]
        if file_digest(arr) != v["windows"][key]["sha256"]:
            raise ValueError(key)
        fits[scan] = detect(arr, df, dt, shape, gaps)
        if scan != scans[3]:
            continue
        seed = int.from_bytes(
            hashlib.sha256(("gaps-v1:" + key).encode()).digest()[:8], "big"
        )
        for label, amp in [
            ("interrupted", 4),
            ("interrupted", 6),
            ("interrupted", 8),
            ("ideal", 6),
        ]:
            if label == "ideal":
                altered, truth = inject(arr, df, dt, seed, 8, amp)
            else:
                altered, truth = simulated(arr, dt, df, seed, amp)
            answers = detect(altered, df, dt, shape, gaps)
            for m, ans in answers.items():
                injs.append(
                    dict(
                        profile=label,
                        amplitude=amp,
                        method=m,
                        seed=seed,
                        truth=truth,
                        fit=ans,
                        **match(ans, truth, len(arr), dt, df),
                    )
                )
    r = dict(band=band, key=key, pointings=fits, injections=injs)
    write(file, r)
    return r


def aggregate(rows):
    results = {}
    trials = []
    events = []
    for b in ("Cs", "Xs"):
        records = [r for r in rows if r["band"] == b]
        sc = sorted(records[0]["pointings"])
        for mode, cal in [("frozen_first_OFF", sc[1:2]), ("equal_6_of_128", sc[3::2])]:
            ops = {}
            for m in ("shape", "broad8", "best6of8"):
                scores = sorted(
                    r["pointings"][s][m]["score"] for r in records for s in cal
                )
                th = scores[math.ceil(0.95 * len(scores)) - 1]
                ops[m] = dict(
                    threshold=th,
                    calibration=count([s > th for s in scores]),
                    test_OFF=count(
                        [
                            r["pointings"][s][m]["score"] > th
                            for r in records
                            for s in sc[3::2]
                        ]
                    ),
                    ON=count(
                        [
                            r["pointings"][s][m]["score"] > th
                            for r in records
                            for s in sc[::2]
                        ]
                    ),
                )
                if mode == "frozen_first_OFF":
                    for r in records:
                        for s in sc:
                            e = r["pointings"][s][m]
                            events.append(
                                dict(
                                    band=b,
                                    window_id=r["key"],
                                    scan=s,
                                    role="ON" if int(s) % 2 else "OFF",
                                    method=m,
                                    threshold=th,
                                    exceeds=e["score"] > th,
                                    **e,
                                )
                            )
                matched = {}
                for r in records:
                    for trial in r["injections"]:
                        if trial["method"] != m:
                            continue
                        fit = trial["fit"]
                        truth = trial["truth"]
                        recover = bool(trial["localizes"] and fit["score"] > th)
                        matched.setdefault(
                            (trial["profile"], trial["amplitude"]), []
                        ).append(recover)
                        trials.append(
                            dict(
                                band=b,
                                window_id=r["key"],
                                mode=mode,
                                method=m,
                                profile=trial["profile"],
                                amplitude=trial["amplitude"],
                                seed=trial["seed"],
                                injected_rate_hz_s=truth["rate_hz_s"],
                                injected_start=truth["start_row"],
                                injected_midpoint_offset=truth[
                                    "offset_bin_at_scan_midpoint"
                                ],
                                injected_sigma_bins=truth.get("sigma_bins"),
                                missing_rows=",".join(
                                    map(str, truth.get("missing_rows", []))
                                ),
                                threshold=th,
                                recovered=recover,
                                iou=trial["iou"],
                                max_bin_error=trial["max_bin_error"],
                                **fit,
                            )
                        )
                ops[m]["recovery"] = {
                    f"{p}_amp{a}": count(vals) for (p, a), vals in matched.items()
                }
            results.setdefault(b, {})[mode] = ops
    return results, trials, events


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--root", type=Path, required=True)
    a.add_argument("--work", type=Path, required=True)
    a.add_argument("--shape", type=Path, required=True)
    a.add_argument("--gaps", type=Path, required=True)
    a.add_argument("--workers", type=int, default=5)
    o = a.parse_args()
    o.work.mkdir(exist_ok=True, parents=True)
    jobs = [
        (band, b, c, o.root, o.work, o.shape, o.gaps)
        for band in ("Cs", "Xs")
        for b in range(2, 59, 8)
        for c in range(3072, 31745, 4096)
    ]
    with ProcessPoolExecutor(o.workers) as pool:
        records = list(pool.map(task, jobs))
    stats, rows, events = aggregate(records)
    write(HERE / "gaps-summary.json", stats)
    table(HERE / "gaps-injections.csv", rows)
    table(HERE / "gaps-events.csv", events)
