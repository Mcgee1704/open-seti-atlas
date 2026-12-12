"""Look for short positive excesses using receiver-phase-matched comparisons."""

import json
import sys
from pathlib import Path

import h5py
import hdf5plugin  # noqa: F401 - register archive compression filters
import numpy as np
from atlas import pipeline

WIDTHS = (1, 4, 16)
NEIGHBORS = np.r_[np.arange(-16, -2), np.arange(3, 17)]


def transient_series(power, channel):
    neighbors = channel + NEIGHBORS
    neighbors = neighbors[(neighbors >= 0) & (neighbors < power.shape[1])]
    values = np.column_stack((power[:, channel], power[:, neighbors])).astype("f8")
    if not np.all(np.isfinite(values)) or np.any(values <= 0):
        return None
    logged = np.log(values)
    local = logged[:, 0] - np.median(logged[:, 1:], axis=1)
    centered = local - np.median(local)
    scale = max(1.4826 * np.median(np.abs(centered)), 0.002)
    return centered / scale


def strongest(series):
    prefix = np.r_[0, np.cumsum(series)]
    best = None
    for width in WIDTHS:
        values = (prefix[width:] - prefix[:-width]) / np.sqrt(width)
        start = int(np.argmax(values))
        hit = dict(score=float(values[start]), width=width, start_row=start)
        if best is None or hit["score"] > best["score"]:
            best = hit
    return best


def main():
    directory, destination = map(Path, sys.argv[1:])
    register = json.loads(
        (Path(__file__).parent.parents[1] / "gbt-0013.json").read_text()
    )
    output = {c["id"]: {} for c in register["candidates"]}
    for scan, src in register["scans"].items():
        path = directory / src["file"]
        assert pipeline.digest(path) == src["sha256"]
        with h5py.File(path) as h:
            power = h["data"][:, 0, :]
            subband = int(h["data"].attrs["nfpc"])
            dt = float(h["data"].attrs["tsamp"])
        phases = {c["channel"] % subband for c in register["candidates"]}
        for phase in sorted(phases):
            lookup = {}
            for channel in range(phase, power.shape[1], subband):
                z = transient_series(power, channel)
                if z is not None:
                    lookup[channel] = strongest(z)
            for c in register["candidates"]:
                channel = c["channel"]
                if channel % subband != phase:
                    continue
                hit = lookup[channel]
                rank = sum(v["score"] >= hit["score"] for v in lookup.values())
                output[c["id"]][scan] = dict(
                    **hit,
                    rank=rank,
                    population=len(lookup),
                    start_s=hit["start_row"] * dt,
                    duration_s=hit["width"] * dt,
                )
    destination.write_text(json.dumps(output, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
