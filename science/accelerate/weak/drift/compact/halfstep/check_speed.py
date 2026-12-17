"""Portable replay of the merged GPU stages with complete power checks and exports."""

import json
import statistics
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
from cold_io import cold, validate_io
from columns import export
from finish import Finish
from input_order import checked
from neighbours import require
from reference import N, digest


def replay(first, tmp):
    core = Finish(tmp)
    x, _ = checked(first, "extent")
    rates = list(range(-16, 17))
    for j in range(0, len(rates), 4):
        chunk = rates[j : j + 4]
        ref = core.base.full.run(x, merge=False, rates=chunk)
        require(np.array_equal(ref, core.planes(x, 7, chunk)), "Full power mismatch")
        del ref
    del x

    def run(folder, fast):
        start = time.perf_counter()
        x, _ = checked(first, "extent" if fast else "serial")
        loaded = time.perf_counter()
        zero, data, info, odd = (
            core.compute(x, 7, expand=True) if fast else core.baseline(x)
        )
        computed = time.perf_counter()
        counts = export(folder, data, odd)
        end = time.perf_counter()
        require(not info["fallback"], "Replay required")
        require(
            counts[0]["priority"]["union"] == 138 and counts[1:] == (3499, 234),
            "Changed decisions",
        )
        times = {
            "read": loaded - start,
            "compute": computed - loaded,
            "write": end - computed,
            "total": end - start,
        }
        return times, digest(zero)

    rows = []
    for j, fast in enumerate([False, True, True, False, False, True]):
        folder = tmp / str(j)
        folder.mkdir()
        io, (times, h) = cold(first, lambda folder=folder, fast=fast: run(folder, fast))
        validate_io(io)
        if j == 0:
            baseline = folder
            zero = h
        else:
            require(h == zero, "Changed zero spectrum")
            for name in ("windows.csv", "ledger.csv", "crossings.csv"):
                require(
                    (folder / name).read_bytes() == (baseline / name).read_bytes(),
                    "Changed CSV",
                )
            with (
                np.load(baseline / "maxima.npz") as a,
                np.load(folder / "maxima.npz") as b,
            ):
                require(
                    a.files == b.files and all(np.array_equal(a[k], b[k]) for k in a),
                    "Changed maxima",
                )
        rows.append({"merged": fast, **times})
    return {
        "runs": rows,
        "compared": len(rates) * N,
        "medians": [
            statistics.median(v["total"] for v in rows if v["merged"] == flag)
            for flag in (False, True)
        ],
    }


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        print(json.dumps(replay(Path(sys.argv[1]), Path(work)), indent=2))
