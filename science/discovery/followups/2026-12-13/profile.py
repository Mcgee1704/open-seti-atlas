"""Measure recovery of broadened, optionally interrupted lines in an unused reference scan."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
from pathlib import Path
import numpy as np
from search import HERE, MID, read, file_digest, match, detect
from matched import detect_shape
from summarize import table


def task(args):
    band, key, cache, lib, summary = args
    man = read(HERE / f"samples-{band.lower()}.json")
    scan = sorted(man)[3]
    head = man[scan]["header"]
    b, c = map(int, key.replace(band + "-b", "").split("-f"))
    arr = np.load(cache / f"{scan}-{b}.npy", allow_pickle=False)[c // 4096 - 1]
    if file_digest(arr) != man[scan]["windows"][key]["sha256"]:
        raise ValueError(key)
    dt = head["tsamp"]
    df = head["foff"] * 1e6
    seed = int.from_bytes(
        hashlib.sha256(f"gauss-v1:{key}".encode()).digest()[:8], "big"
    )
    rng = np.random.default_rng(seed)
    n = len(arr)
    start = int(rng.integers(0, n - 7))
    offset = float(rng.uniform(-320, 320))
    rate = float(rng.uniform(-1.9, 1.9))
    truth = dict(
        start_row=start,
        duration_rows=8,
        offset_bin_at_scan_midpoint=offset,
        rate_hz_s=rate,
    )
    out = []
    for gap in (False, True):
        for amp in (4, 8):
            z = np.array(arr, dtype="f8")
            for i in range(8):
                if gap and i in (2, 5):
                    continue
                t = start + i
                row = z[t]
                scale = 1.4826 * np.median(np.abs(row - np.median(row)))
                center = MID + offset + rate * (t - (n - 1) / 2) * dt / df
                channels = np.arange(round(center) - 12, round(center) + 13)
                sub = (np.arange(13) + 0.5) / 13 - 0.5
                d = channels[:, None] - center - rate * sub * dt / df
                kernel = np.exp(-0.5 * (d / 1.25) ** 2).mean(axis=1)
                row[channels] += amp * scale * kernel / kernel.sum()
            fits = detect(z, df, dt)
            fits["shape"] = detect_shape(z, df, dt, lib)
            for m, fit in fits.items():
                loc = match(fit, truth, n, dt, df)
                th = summary[m]["threshold"]
                out.append(
                    dict(
                        band=band,
                        window_id=key,
                        scan=scan,
                        seed=seed,
                        amplitude=amp,
                        interrupted=gap,
                        method=m,
                        recovered=bool(loc["localizes"] and fit["score"] > th),
                        threshold=th,
                        **fit,
                        **loc,
                    )
                )
    return out


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--root", type=Path, required=True)
    a.add_argument("--library", type=Path, required=True)
    a.add_argument("--summary", type=Path, required=True)
    a.add_argument("--output", type=Path, required=True)
    a.add_argument("--workers", type=int, default=4)
    o = a.parse_args()
    stats = read(o.summary)
    jobs = []
    for band in ("Ci", "Xi"):
        man = read(HERE / f"samples-{band.lower()}.json")
        for k in sorted(next(iter(man.values()))["windows"]):
            jobs.append(
                (
                    band,
                    k,
                    o.root / f"data-{band.lower()}",
                    o.library,
                    stats[band]["detectors"],
                )
            )
    with ProcessPoolExecutor(o.workers) as pool:
        records = [r for rows in pool.map(task, jobs) for r in rows]
    table(o.output, records)
