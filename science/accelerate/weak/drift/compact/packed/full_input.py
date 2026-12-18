"""Paired cold GPU first passes with identical post-read operations."""

import json
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
from codec import check, restore
from cold_io import cold, validate_io
from columns import export
from finish import Finish
from first_read import counters, source
from input_order import EXPECTED, checked
from reference import digest
from storage import cold_file


def replay(first, pack, work):
    disk, speed = source(pack)
    core = Finish(work)
    runs = []
    for i, packed in enumerate([False, True, True, False, False, True]):
        folder = work / str(i)
        folder.mkdir()

        def execute(packed=packed, folder=folder):
            start = time.perf_counter()
            raw, sha = (
                restore(first, pack, "zstd", None)
                if packed
                else checked(first, "extent")
            )
            loaded = time.perf_counter()
            z, data, info, odd = core.compute(raw, 7, expand=True)
            computed = time.perf_counter()
            review, events, count = export(folder, data, odd)
            end = time.perf_counter()
            check(
                not info["fallback"]
                and sha == EXPECTED
                and (events, count, review["priority"]["union"]) == (3499, 234, 138),
                "Selection",
            )
            return {
                "read_s": loaded - start,
                "compute_s": computed - loaded,
                "write_s": end - computed,
                "seconds": end - start,
                "packed": packed,
            }, digest(z)

        if packed:
            state = cold_file(pack)
            before, s = counters(disk)
            row, h = execute()
            after, e = counters(disk)
            check(
                state["resident_before"] == 0
                and speed == "6.0 Gbps"
                and after - before >= state["input_bytes"]
                and (e - s) * 512 >= state["input_bytes"],
                "Cold packed read not verified",
            )
        else:
            state, (row, h) = cold(first, execute)
            validate_io(state)
        if i == 0:
            baseline = folder
            zero = h
        else:
            check(h == zero, "Changed zero powers")
            for name in ["windows.csv", "crossings.csv", "ledger.csv"]:
                check(
                    (baseline / name).read_bytes() == (folder / name).read_bytes(),
                    "Selection changed",
                )
            with (
                np.load(baseline / "maxima.npz") as x,
                np.load(folder / "maxima.npz") as y,
            ):
                check(
                    set(x) == set(y) and all(np.array_equal(x[k], y[k]) for k in x),
                    "Maxima changed",
                )
        runs.append(row)
        print(i, row, flush=True)
    return runs


if __name__ == "__main__":
    first, pack, out = map(Path, sys.argv[1:])
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        result = replay(first, pack, Path(tmp))
    with out.open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
