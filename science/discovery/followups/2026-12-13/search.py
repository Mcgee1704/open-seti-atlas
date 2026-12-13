"""Blind short-track comparison on verified GBT scans. See protocol.md."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "2026-12-12"
sys.path.insert(0, str(OLD))
from lines import MID, OFFSETS, file_digest, normalize
from short_tracks import RATES, LENGTHS
from archive_windows import fetch_cube

EXPANDED = (2, 3, 4, 6, 8, 12, 16)


def read(path):
    return json.loads(path.read_text())


def write(path, result):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    temp.replace(path)


def detect(power, df, dt):
    z = normalize(power)
    z -= np.median(z, axis=0, keepdims=True)
    t = (np.arange(len(z)) + 0.5) * dt
    mid = (t[0] + t[-1]) / 2
    best = {"baseline": None, "expanded": None}
    for rate in RATES:
        shift = np.rint(rate * (t - mid) / df).astype(int)
        idx = MID + OFFSETS[None, :] + shift[:, None]
        aligned = np.take_along_axis(z, idx, axis=1)
        sums = np.zeros((len(z) + 1, len(OFFSETS)), dtype=np.float64)
        np.cumsum(aligned, axis=0, dtype=np.float64, out=sums[1:])
        for length in EXPANDED:
            diff = sums[length:] - sums[:-length]
            j = int(np.argmax(diff))
            start, col = divmod(j, len(OFFSETS))
            score = float(diff[start, col] / np.sqrt(length))
            for method in (
                ("baseline", "expanded") if length in LENGTHS else ("expanded",)
            ):
                if best[method] is None or score > best[method]["score"]:
                    best[method] = dict(
                        score=score,
                        start_row=start,
                        duration_rows=length,
                        rate_hz_s=float(rate),
                        offset_bin_at_scan_midpoint=int(OFFSETS[col]),
                    )
    return best


def inject(power, df, dt, seed, length, amplitude):
    rng = np.random.default_rng(seed)
    n = len(power)
    start = int(rng.integers(0, n - length + 1))
    offset = float(rng.uniform(-320, 320))
    rate = float(rng.uniform(-1.9, 1.9))
    output = power.astype(np.float64, copy=True)
    for r in range(start, start + length):
        row = output[r]
        sigma = 1.4826 * np.median(np.abs(row - np.median(row)))
        center = MID + offset + rate * (r - (n - 1) / 2) * dt / df
        bins = np.arange(int(np.floor(center)) - 9, int(np.ceil(center)) + 10)
        subs = (np.arange(9) + 0.5) / 9 - 0.5
        kernel = np.mean(
            np.sinc(bins[:, None] - center - rate * subs * dt / df) ** 2, axis=1
        )
        row[bins] += amplitude * sigma * kernel / kernel.sum()
    return output, dict(
        start_row=start,
        duration_rows=length,
        rate_hz_s=rate,
        offset_bin_at_scan_midpoint=offset,
        amplitude=amplitude,
    )


def match(fit, truth, n, dt, df):
    a = fit["start_row"]
    b = a + fit["duration_rows"]
    c = truth["start_row"]
    d = c + truth["duration_rows"]
    lo, hi = max(a, c), min(b, d)
    iou = max(0, hi - lo) / (max(b, d) - min(a, c))
    if hi <= lo:
        return dict(iou=iou, max_bin_error=None, localizes=False)
    delta = fit["offset_bin_at_scan_midpoint"] - truth["offset_bin_at_scan_midpoint"]
    dr = fit["rate_hz_s"] - truth["rate_hz_s"]
    err = max(abs(delta + dr * (r - (n - 1) / 2) * dt / df) for r in (lo, hi - 1))
    return dict(
        iou=iou, max_bin_error=float(err), localizes=bool(iou >= 0.5 and err <= 2)
    )


def run_window(item):
    band, key, root, out = item
    if band == "L":
        ls = read(OLD / "lines.json")
        md = ls["candidates"][key]
        f = md["frequency_mhz"]
        src = ls["archive"]
        first = src["0013"]
        scans = sorted(src)
        path = root / (key + ".npy") if root else None
        if path and path.is_file():
            cube = np.load(path, allow_pickle=False)[:, :, 1404:3205]
        else:
            cube = fetch_cube(src, md, 900)
        if file_digest(cube) != md["slice_sha256"]:
            raise ValueError(key)
    else:
        mani = read(
            HERE / ("samples.json" if band == "C" else f"samples-{band.lower()}.json")
        )
        scans = sorted(mani)
        first = mani[scans[0]]["header"]
        b, c = map(int, key.replace(band + "-b", "").split("-f"))
        cube = []
        for s in scans:
            z = np.load(root / f"{s}-{b}.npy", allow_pickle=False, mmap_mode="r")[
                c // 4096 - 1
            ]
            record = mani[s]["windows"][key]
            f = record["frequency_mhz"]
            if file_digest(z) != record["sha256"]:
                raise ValueError((key, s))
            cube.append(z)
    dt = first["tsamp"]
    df = first["foff"] * 1e6
    result = dict(
        window_id=key,
        band=band,
        center_mhz=f,
        dt_s=dt,
        df_hz=df,
        pointings={},
        injections=[],
    )
    for scan, power in zip(scans, cube):
        result["pointings"][scan] = detect(power, df, dt)
    if band == "L":
        old = read(OLD / "short-tracks.json")[key]
        for s, val in result["pointings"].items():
            for field, value in val["baseline"].items():
                if abs(old[s][field] - value) > 1e-8:
                    raise ValueError((key, s, field, value, old[s][field]))
    else:
        for length in (2, 4, 8, 16):
            seed = int.from_bytes(
                hashlib.sha256(f"20261213:{key}:{length}".encode()).digest()[:8], "big"
            )
            for amp in (2, 4, 8):
                altered, truth = inject(cube[-1], df, dt, seed, length, amp)
                fits = detect(altered, df, dt)
                for fit in fits.values():
                    fit.update(match(fit, truth, len(altered), dt, df))
                result["injections"].append(dict(seed=seed, truth=truth, fits=fits))
    write(out / (key + ".json"), result)
    return key


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("band", choices=["C", "L", "X", "Ci", "Xi"])
    a.add_argument("--cache", type=Path)
    a.add_argument("--work", type=Path, required=True)
    a.add_argument("--workers", type=int, default=2)
    opt = a.parse_args()
    opt.work.mkdir(exist_ok=True, parents=True)
    keys = (
        sorted(read(OLD / "lines.json")["candidates"])
        if opt.band == "L"
        else sorted(
            next(
                iter(
                    read(
                        HERE
                        / (
                            "samples.json"
                            if opt.band == "C"
                            else f"samples-{opt.band.lower()}.json"
                        )
                    ).values()
                )
            )["windows"]
        )
    )
    with ProcessPoolExecutor(opt.workers) as pool:
        for key in pool.map(
            run_window, [(opt.band, k, opt.cache, opt.work) for k in keys]
        ):
            print(key, flush=True)
