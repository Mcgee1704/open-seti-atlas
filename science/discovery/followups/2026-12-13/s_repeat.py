"""Reobserve the 45 registered windows at fine resolution in a later receiver."""

import argparse
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import http.client
from pathlib import Path
from urllib.parse import urlparse
import sys
import h5py
import hdf5plugin
import numpy as np
from search import OLD, read, write, file_digest, detect
from matched import detect_shape

sys.path.insert(0, str(OLD))
from remote import ResilientArchive as ArchiveFile
from sparse_reads import get_windows
from archive_windows import (
    GROUP_FLOATS,
)


def task(args):
    url, bank, keys, cache, lib, readers = args
    scan = url.split(".rawspec")[0][-4:]
    uri = urlparse(url)
    dest = cache / (bank + "-" + scan + ".json")
    saved = read(dest) if dest.exists() else {}
    regs = read(OLD / "lines.json")["candidates"]
    with ArchiveFile(url) as remote, h5py.File(remote) as h:
        d = h["data"]
        width = d.chunks[-1]
        nt = d.shape[0]
        if d.chunks[:2] != (1, 1):
            raise ValueError(d.chunks)
        header = dict(
            url=url,
            size=remote.source["size"],
            etag=remote.source["etag"],
            shape=list(d.shape),
            chunk=list(d.chunks),
            **{k: float(d.attrs[k]) for k in ("tstart", "tsamp", "fch1", "foff")},
        )
        expected = Path(__file__).with_name("s-headers.json")
        if expected.exists() and read(expected)[bank + "-" + scan] != header:
            raise ValueError("Archive identity changed")
        if d._filters.get("32008", ())[-1:] != (2,):
            raise ValueError("Expected bitshuffle/LZ4")
        entries = {}
        for key in keys:
            f = regs[key]["frequency_mhz"]
            center = round((f - header["fch1"]) / header["foff"])
            b, c = divmod(center, width)
            if c < 900 or c + 901 > width or center >= d.shape[-1]:
                raise ValueError(key)
            entries.setdefault(b, {})[key] = c
        idx = {}
        for b, centers in entries.items():
            if all(k in saved for k in centers):
                continue
            for t in range(nt):
                v = d.id.get_chunk_info_by_coord((t, 0, b * width))
                if v.filter_mask:
                    raise ValueError((b, t))
                idx[b, t] = v.byte_offset, v.size
    with ThreadPoolExecutor(readers) as pool:
        for b, centers in sorted(
            entries.items(),
            key=lambda kv: min(max(kv[1].values()), width - min(kv[1].values())),
        ):
            if all(k in saved for k in centers):
                continue
            cubes = {k: np.empty((nt, 1801), dtype="<f4") for k in centers}
            locations = [(c - 900, c + 901) for c in centers.values()]

            def read_rows(first):
                conn = http.client.HTTPSConnection(uri.netloc, timeout=35)
                try:
                    with h5py.File.in_memory() as mem:
                        scratch = mem.create_dataset(
                            "group",
                            (GROUP_FLOATS,),
                            chunks=(GROUP_FLOATS,),
                            dtype="<f4",
                            **hdf5plugin.Bitshuffle(nelems=GROUP_FLOATS, cname="lz4"),
                        )
                        for t in range(first, nt, readers):
                            offset, size = idx[b, t]
                            arrays, _ = get_windows(
                                conn,
                                uri.path,
                                header,
                                offset,
                                size,
                                width,
                                locations,
                                scratch,
                            )
                            for k, arr in zip(centers, arrays):
                                cubes[k][t] = arr
                finally:
                    conn.close()

            list(pool.map(read_rows, range(readers)))
            for k, z in cubes.items():
                cachefile = cache / (scan + "-" + k + ".npy")
                np.save(cachefile, z, allow_pickle=False)
                dt = header["tsamp"]
                df = header["foff"] * 1e6
                fits = detect(z, df, dt)
                fits["shape"] = detect_shape(z, df, dt, lib)
                ch = b * width + centers[k]
                saved[k] = dict(
                    sha256=file_digest(z),
                    fine_channel=ch,
                    center_mhz=header["fch1"] + ch * header["foff"],
                    fits=fits,
                )
            write(dest, saved)
            print(bank, scan, len(saved), len(keys), flush=True)
    return bank + "-" + scan, dict(header=header, windows=saved)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--cache", type=Path, required=True)
    a.add_argument("--library", type=Path, required=True)
    a.add_argument("--output", type=Path, required=True)
    a.add_argument("--workers", type=int, default=6)
    a.add_argument("--row-readers", type=int, default=3, choices=range(1, 9))
    opt = a.parse_args()
    opt.cache.mkdir(exist_ok=True, parents=True)
    s = read(OLD / "second-receiver.json")
    tasks = []
    for tag, rec in sorted(s["archive"].items()):
        bank = tag.split("-")[0]
        keys = [k for k, v in s["candidates"].items() if v["bank"] == bank]
        tasks.append(
            (
                rec["url"].replace("0002.h5", "0000.h5"),
                bank,
                keys,
                opt.cache,
                opt.library,
                opt.row_readers,
            )
        )
    # Interleave recorder banks to avoid delaying partial cadence coverage.
    tasks.sort(key=lambda t: (t[0].split(".rawspec")[0][-4:], t[1]))
    with ProcessPoolExecutor(opt.workers) as pool:
        report = dict(pool.map(task, tasks))
    write(opt.output, report)
