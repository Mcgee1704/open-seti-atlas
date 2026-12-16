"""Measure checked first reads on the current disk using three storage alternatives."""

import argparse
import ctypes as ct
import json
import mmap
import os
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path

import numpy as np
from compression import zstd
from first_read import counters, evict, source
from overlap import verify
from raw_channel import HEAD, LENGTH, validated_index
from reference import N, digest
from scheduled import Scheduled
from search import load_json


def pack(folder, path, compressed):
    """Build a bounded temporary comparison file from verified local blocks."""
    evict(folder)
    t0 = time.perf_counter()
    meta = validated_index(folder)
    with path.open("xb") as f:
        for i, rec in enumerate(meta["records"], 1):
            b = (folder / f"ch0-{i:03}.dat").read_bytes()
            verify(b, i, rec)
            v = zstd.compress(b, level=1) if compressed else b
            f.write(len(v).to_bytes(4, "little"))
            f.write(v)
        f.flush()
        os.fsync(f.fileno())
    return {
        "preparation_s": time.perf_counter() - t0,
        "bytes": path.stat().st_size,
        "allocated": path.stat().st_blocks * 512,
    }


def cold_file(path):
    with path.open("rb") as f:
        os.posix_fadvise(f.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)
        n = path.stat().st_size
        pages = (n + mmap.PAGESIZE - 1) // mmap.PAGESIZE
        flags = (ct.c_ubyte * pages)()
        with mmap.mmap(f.fileno(), n, access=mmap.ACCESS_COPY) as m:
            ptr = ct.addressof(ct.c_char.from_buffer(m))
            if ct.CDLL(None).mincore(ct.c_void_p(ptr), ct.c_size_t(n), flags) or any(
                t & 1 for t in flags
            ):
                raise ValueError("Packed file cache is not empty")
        return {"resident_before": 0, "total_pages": pages, "input_bytes": n}


def unpack(v, compressed, rec, target):
    if compressed:
        dec = zstd.ZstdDecompressor()
        value = dec.decompress(v, max_length=LENGTH + 1)
        if not dec.eof or dec.unused_data:
            raise ValueError("Incomplete or trailing compressed data")
    else:
        value = v
    verify(value, rec["block"], rec)
    target[:] = np.frombuffer(value, dtype=np.int8, offset=HEAD)


def read_batch(folder, mode, path=None):
    records = validated_index(folder)["records"]
    x = np.empty((80, LENGTH - HEAD), dtype="i1")
    with ThreadPoolExecutor(4) as pool:
        if mode == "parallel":

            def fetch(i):
                value = (folder / f"ch0-{i + 1:03}.dat").read_bytes()
                unpack(value, False, records[i], x[i])

            list(pool.map(fetch, range(len(records))))
        else:
            jobs = []
            with path.open("rb") as f:
                for i, rec in enumerate(records):
                    size = int.from_bytes(f.read(4), "little")
                    if not 0 < size <= 2 * LENGTH:
                        raise ValueError("Bad stored length")
                    value = f.read(size)
                    if len(value) != size:
                        raise ValueError("Short read")
                    jobs.append(pool.submit(unpack, value, mode == "zstd", rec, x[i]))
                if f.read(1):
                    raise ValueError("Trailing input")
            for job in jobs:
                job.result()
    x.flags.writeable = False
    return x.reshape(-1, 4)


@contextmanager
def prepare(gpu):
    with ThreadPoolExecutor(1) as pool:
        job = pool.submit(gpu.lib.prepare_session, gpu.source)
        try:
            yield job
        finally:
            gpu.lib.close_session(job.result())


def measure(folder, mode, path, gpu):
    t0 = time.perf_counter()
    if mode == "original":
        y = gpu.run(folder)[0]
        read = None
    else:
        with prepare(gpu) as job:
            x = read_batch(folder, mode, path)
            read = time.perf_counter() - t0
            handle = job.result()
            target = np.empty((1, N), dtype="f4")
            if not handle or gpu.lib.process(
                handle, x, 1, np.array([0], dtype=np.int32), target
            ):
                raise RuntimeError("GPU error")
            y = target[0]
    elapsed = time.perf_counter() - t0
    return {
        "method": mode,
        "seconds": elapsed,
        "read_verify_s": read,
        "power_sha256": digest(y),
    }


def campaign(folder, root, experiment):
    log = experiment / "storage.jsonl"
    if log.exists():
        raise ValueError("Use a fresh destination")
    expected = load_json(root.parent / "export/spectrum.json")["power_sha256"]
    block, speed = source(folder)
    methods = ["original", "parallel", "packed", "zstd"]
    with tempfile.TemporaryDirectory(dir=experiment) as tmp:
        tmp = Path(tmp)
        gpu = Scheduled(tmp)
        files = {"packed": tmp / "plain.bin", "zstd": tmp / "zstd.bin"}
        metadata = {
            key: pack(folder, path, key == "zstd") for key, path in files.items()
        }
        info = {
            "preparation": metadata,
            "link": speed,
            "zstd_version": zstd.zstd_version,
        }
        (experiment / "storage.json").write_text(json.dumps(info, indent=2))
        for mode in methods + methods[::-1]:
            path = files.get(mode)
            row = evict(folder) if path is None else cold_file(path)
            before, k = counters(block)
            row.update(measure(folder, mode, path, gpu))
            after, l = counters(block)
            row.update(process_read_bytes=after - before, partition_read_sectors=l - k)
            if row["power_sha256"] != expected:
                raise ValueError("Spectrum changed")
            with log.open("a") as f:
                f.write(json.dumps(row) + "\n")
            print(mode, row["seconds"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("folder", "root", "out"):
        p.add_argument(name, type=Path)
    opt = p.parse_args()
    campaign(opt.folder, opt.root, opt.out)
