"""Prepare and independently check each local, reversible storage representation."""

import json
import os
import sys
import tempfile
import time
from contextlib import ExitStack
from pathlib import Path

import numpy as np
from codec import (
    MODES,
    TRAIN,
    N,
    build,
    check,
    decode,
    encode,
    header,
    predict,
    restore,
    train,
)
from compression import zstd
from raw_channel import HEAD, inspect, validated_index


def histogram(buf):
    data = np.frombuffer(buf, np.uint8).reshape(-1, 4)
    return np.stack([np.bincount(row, minlength=256) for row in data.T])


def bits(counts):
    p = counts / counts.sum(axis=-1, keepdims=True)
    return -float(np.sum(p * np.log2(np.where(p > 0, p, 1)), axis=-1).mean())


def prepare(folder, dest, tmp):
    dest.mkdir(exist_ok=False)
    fn = build(tmp)
    records = validated_index(folder)["records"]

    def read(i):
        raw = (folder / f"ch0-{i + 1:03}.dat").read_bytes()
        check(inspect(raw, i + 1) == records[i], "Header or block digest differs")
        return raw

    start = time.perf_counter()
    first = [read(i) for i in range(TRAIN)]
    t = time.perf_counter()
    weights = train([v[HEAD:] for v in first])
    report = {
        "train_s": time.perf_counter() - t,
        "zstd": zstd.zstd_version,
        "sizes": {},
        "compression_s": dict.fromkeys(MODES, 0.0),
    }
    counts = np.zeros((2, 2, 4, 256), dtype=np.int64)
    with ExitStack() as stack:
        paths = {m: dest / (m + ".bin") for m in MODES}
        files = {m: stack.enter_context(paths[m].open("xb")) for m in MODES}
        for m, f in files.items():
            f.write(header(m, weights))
        for i in range(N):
            block = first[i] if i < TRAIN else read(i)
            for m, f in files.items():
                tic = time.perf_counter()
                frame = encode(block, m, weights, fn)
                report["compression_s"][m] += time.perf_counter() - tic
                check(decode(frame[4:], m, weights, fn) == block, "Lossy round trip")
                f.write(frame)
            k = int(i >= TRAIN)
            counts[k, 0] += histogram(block[HEAD:])
            counts[k, 1] += histogram(predict(fn, block[HEAD:], weights))
            if i == TRAIN - 1:
                prefix = {m: f.tell() for m, f in files.items()}
            if (i + 1) % 8 == 0:
                print(i + 1, round(time.perf_counter() - start, 2), flush=True)
        for f in files.values():
            f.flush()
            os.fsync(f.fileno())
    report["study_preparation_s"] = time.perf_counter() - start
    for m, path in paths.items():
        n = path.stat().st_size
        report["sizes"][m] = {
            "total_bytes": n,
            "held_out_bytes": n - prefix[m],
            "allocated_bytes": path.stat().st_blocks * 512,
        }
        restore(folder, path, m, fn)
    report["entropy"] = {}
    for name, pair in (
        ("train", counts[0]),
        ("held_out", counts[1]),
        ("all", counts.sum(axis=0)),
    ):
        report["entropy"][name] = {
            "pooled": bits(pair[0].sum(axis=0)),
            "separate": bits(pair[0]),
            "residual": bits(pair[1]),
        }
    with (dest / "prepare.json").open("x") as f:
        print(json.dumps(report, indent=2, allow_nan=False), file=f)
    print(report)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        prepare(*map(Path, sys.argv[1:]), Path(work))
