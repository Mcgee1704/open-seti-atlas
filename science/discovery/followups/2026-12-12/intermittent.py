"""Look for a slow track present in at least two of three target pointings."""

import argparse
import json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations

import numpy as np
from lines import RATES, OFFSETS, file_digest, normalize, template_scores

HERE = Path(__file__).parent
# Each labeling uses three of six scans as putative target pointings.
ROLES = list(combinations(range(6), 3))


def search(power, seconds, df):
    z = normalize(power)
    counts = np.zeros(len(ROLES), dtype=int)
    best = [None] * len(ROLES)
    others = [sorted(set(range(6)) - set(role)) for role in ROLES]
    for rate in RATES:
        scores = template_scores(z, np.rint(rate * seconds / df).astype(int))
        cores = scores[:, 1:-1]
        veto = np.maximum.reduce([scores[:, :-2], cores, scores[:, 2:]])
        for i, (role, off) in enumerate(zip(ROLES, others)):
            second = np.partition(cores[list(role)], 1, axis=0)[1]
            peak = veto[off].max(axis=0)
            passing = (second >= 6) & (peak <= 3)
            counts[i] += passing.sum()
            margin = second - np.maximum(0, peak)
            idx = (
                np.argmax(np.where(passing, margin, -np.inf))
                if passing.any()
                else np.argmax(margin)
            )
            key = (bool(passing[idx]), float(margin[idx]))
            if best[i] is None or key > best[i][0]:
                best[i] = (
                    key,
                    dict(
                        rate_hz_s=float(rate),
                        offset_bin=int(OFFSETS[idx]),
                        scan_scores=cores[:, idx].tolist(),
                        max_reference=float(peak[idx]),
                    ),
                )
    return {
        "".join(str(s + 1) for s in role): dict(passing_templates=int(n), best=entry[1])
        for role, n, entry in zip(ROLES, counts, best)
    }


def run(item):
    key, record, archive, epoch, cache = item
    path = cache / (key + ".npy") if cache else None
    if path and path.is_file():
        wide = np.load(path, allow_pickle=False)
        power = wide[:, :, 1404:3205]
    else:
        from archive_windows import fetch_cube

        power = fetch_cube(archive, record, 900)
    if file_digest(power) != record["slice_sha256"]:
        raise ValueError(f"Different samples for {key}")
    scans = sorted(archive)
    first = archive[scans[0]]
    dt = first["tsamp"]
    seconds = np.array(
        [
            (archive[s]["tstart"] - epoch) * 86400
            + (np.array(record["rows"]) + 0.5) * dt
            for s in scans
        ]
    )
    return key, search(power, seconds, first["foff"] * 1e6)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wide-cache", type=Path)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    base = json.loads((HERE / "lines.json").read_text())
    tasks = [
        (key, r, base["archive"], base["frequency_epoch_mjd"], args.wide_cache)
        for key, r in base["candidates"].items()
    ]
    with ProcessPoolExecutor(args.workers) as pool:
        candidates = dict(pool.map(run, tasks))
    totals = {
        role: sum(v[role]["passing_templates"] for v in candidates.values())
        for role in next(iter(candidates.values()))
    }
    args.output.write_text(
        json.dumps(
            dict(
                role_key="1 to 6 means scans 0013 to 0018; 135 is true target",
                templates_by_role=totals,
                candidates=candidates,
            ),
            indent=2,
            allow_nan=False,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
