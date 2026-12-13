"""Fit shape templates to the registered L-band windows using verified archive slices."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from search import OLD, read, write, file_digest, fetch_cube
from matched import detect_shape


def fit(args):
    key, record, archive, cache, dest, lib = args
    file = cache / (key + ".npy") if cache else None
    if file and file.exists():
        cube = np.load(file, allow_pickle=False)[:, :, 1404:3205]
    else:
        cube = fetch_cube(archive, record, 900)
    if file_digest(cube) != record["slice_sha256"]:
        raise ValueError(key)
    fits = {
        s: detect_shape(arr, archive[s]["foff"] * 1e6, archive[s]["tsamp"], lib)
        for s, arr in zip(sorted(archive), cube)
    }
    write(dest / (key + ".json"), dict(window_id=key, pointings=fits, injections=[]))


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--cache", type=Path)
    a.add_argument("--work", type=Path, required=True)
    a.add_argument("--library", type=Path, required=True)
    a.add_argument("--workers", type=int, default=3)
    o = a.parse_args()
    lines = read(OLD / "lines.json")
    o.work.mkdir(exist_ok=True, parents=True)
    jobs = [
        (k, v, lines["archive"], o.cache, o.work, o.library)
        for k, v in lines["candidates"].items()
    ]
    with ProcessPoolExecutor(o.workers) as pool:
        list(pool.map(fit, jobs))
