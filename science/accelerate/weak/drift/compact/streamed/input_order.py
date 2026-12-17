"""Checked input scheduling for a local benchmark. Data files are opened read-only."""

import fcntl
import json
import statistics
import struct
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from cold_io import cold
from raw_channel import CHANNEL, ETAG, HEAD, LENGTH, URL, inspect, validated_index
from reference import digest
from voltage import load

EXPECTED = "bb474f90b7b1a601ecae20ad32796d450ed1d7924323c01effc17ebf8e5991c4"
MODES = ("serial", "overlap", "extent", "parallel", "extent-parallel")


def first_extent(p):
    # Linux x86-64 FS_IOC_FIEMAP, one extent requested. This key is only
    # a scheduling hint. Read the actual bytes through the file system.
    query = bytearray(32 + 56)
    struct.pack_into("=QQIIII", query, 0, 0, (1 << 64) - 1, 0, 0, 1, 0)
    with p.open("rb") as f:
        fcntl.ioctl(f, 0xC020660B, query)
    if struct.unpack_from("=I", query, 20)[0] != 1:
        raise ValueError("File extent unavailable")
    return struct.unpack_from("=Q", query, 40)[0]


def validate(buf, item):
    if inspect(buf, item["block"]) != item:
        raise ValueError("Input failed integrity check")


def assembled(folder, mode):
    if mode not in MODES:
        raise ValueError("Unknown input order")
    if mode == "serial":
        return load(folder)
    meta = validated_index(folder)
    records = meta["records"]
    if (
        meta["url"] != URL
        or meta["etag"] != ETAG
        or [r["block"] for r in records] != list(range(1, 81))
    ):
        raise ValueError("Archive index changed")
    files = [(folder / f"ch0-{i + 1:03}.dat", i) for i in range(80)]
    if mode.startswith("extent"):
        files.sort(key=lambda pair: first_extent(pair[0]))
    x = np.empty((80, CHANNEL), np.int8)

    def read(pair):
        path, i = pair
        with path.open("rb", buffering=0) as f:
            buf = f.read(LENGTH + 1)
        if len(buf) != LENGTH:
            raise ValueError("Incomplete block")
        x[i] = np.frombuffer(buf, np.int8, offset=HEAD)
        return buf, records[i]

    def worker(pair):
        validate(*read(pair))

    with ThreadPoolExecutor(max_workers=4) as pool:
        if mode.endswith("parallel"):
            for _ in pool.map(worker, files):
                pass
        else:
            jobs = [pool.submit(validate, *read(pair)) for pair in files]
            for job in jobs:
                job.result()
    return x.reshape(-1, 4)


def checked(folder, mode):
    raw = assembled(folder, mode)
    raw.flags.writeable = False
    h = digest(raw)
    if h != EXPECTED:
        raise ValueError("Assembled channel has changed")
    return raw, h


def screen(folder, out):
    runs = []
    for i in range(3):
        order = MODES[i:] + MODES[:i]
        for mode in order[::-1] if i == 1 else order:

            def measure(mode=mode):
                return checked(folder, mode)[1]

            row, h = cold(folder, measure)
            runs.append(dict(row, mode=mode, digest=h))
            print(i, mode, round(row["wall"], 4), flush=True)
    med = {
        m: statistics.median(r["wall"] for r in runs if r["mode"] == m) for m in MODES
    }
    with out.open("x") as f:
        json.dump(
            {"trials": runs, "median": med, "choice": min(med, key=med.get)},
            f,
            indent=2,
        )


if __name__ == "__main__":
    screen(*map(Path, sys.argv[1:]))
