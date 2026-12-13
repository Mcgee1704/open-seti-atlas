"""Blind deployment of calibrated shape filter in previously untouched recorder blocks."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from search import HERE, read, write, file_digest
from matched import detect_shape
from summarize import table, count
import fetch

BLOCKS = tuple(range(2, 63, 4))
CENTERS = tuple(range(2048, 33793, 1024))


def get(task):
    fetch.BLOCKS = BLOCKS
    fetch.CENTERS = CENTERS
    return fetch.one(task)


def measure(args):
    band, b, root, man, lib, threshold = args
    dest = root / f"{band}-{b}.json"
    label = band.lower()
    if dest.exists():
        return read(dest)
    rows = []
    for scan, m in sorted(man.items()):
        arr = np.load(
            root / label / f"{scan}-{b}.npy", allow_pickle=False, mmap_mode="r"
        )
        h = m["header"]
        for c, z in zip(CENTERS, arr):
            k = f"{band}-b{b}-f{c}"
            meta = m["windows"][k]
            if file_digest(z) != meta["sha256"]:
                raise ValueError(k)
            fit = detect_shape(z, h["foff"] * 1e6, h["tsamp"], lib)
            rows.append(
                dict(
                    band=band,
                    window_id=k,
                    scan=scan,
                    role="ON" if int(scan) % 2 else "OFF",
                    calibration=False,
                    method="shape",
                    threshold=threshold,
                    exceeds=bool(fit["score"] > threshold),
                    center_mhz=meta["frequency_mhz"],
                    dt_s=h["tsamp"],
                    df_hz=h["foff"] * 1e6,
                    **fit,
                )
            )
    write(dest, rows)
    print(band, b, "scored", flush=True)
    return rows


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--root", type=Path, required=True)
    a.add_argument("--library", type=Path, required=True)
    a.add_argument("--output-dir", type=Path, required=True)
    a.add_argument("--workers", type=int, default=5)
    a.add_argument(
        "--from-manifests",
        action="store_true",
        help="Re-score existing local spectra after verifying their published slice hashes",
    )
    o = a.parse_args()
    out = o.output_dir
    root = o.root
    root.mkdir(exist_ok=True, parents=True)
    stats = read(out / "summary.json")
    pool_jobs = []
    for band, parent in [("Cs", "Ci"), ("Xs", "Xi")]:
        cache = root / band.lower()
        cache.mkdir(exist_ok=True)
        for u in read(HERE / f"sources-{parent.lower()}.json"):
            pool_jobs.append((u, cache, band))
    if o.from_manifests:
        records = [
            item
            for band in ("cs", "xs")
            for item in sorted(read(out / f"survey-{band}-samples.json").items())
        ]
    else:
        with ProcessPoolExecutor(o.workers) as pool:
            records = list(pool.map(get, pool_jobs))
    everything = []
    jobs = []
    for i, (band, parent) in enumerate([("Cs", "Ci"), ("Xs", "Xi")]):
        man = dict(records[6 * i : 6 * i + 6])
        manifest = out / f"survey-{band.lower()}-samples.json"
        if manifest.exists() and read(manifest) != man:
            raise ValueError("Archive differs from published manifests")
        write(manifest, man)
        jobs.extend(
            (
                band,
                b,
                root,
                man,
                o.library,
                stats[parent]["detectors"]["shape"]["threshold"],
            )
            for b in BLOCKS
        )
    with ProcessPoolExecutor(o.workers) as pool:
        for rows in pool.map(measure, jobs):
            everything.extend(rows)
    table(out / "survey-events.csv", everything)
    write(
        out / "survey-summary.json",
        {
            b: {
                role: count(
                    [
                        e["exceeds"]
                        for e in everything
                        if e["band"] == b and e["role"] == role
                    ]
                )
                for role in ("ON", "OFF")
            }
            for b in ("Cs", "Xs")
        },
    )
