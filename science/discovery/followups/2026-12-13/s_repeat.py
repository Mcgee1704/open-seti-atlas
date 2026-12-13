"""Reobserve the 45 registered windows at fine resolution in a later receiver."""

import argparse
from concurrent.futures import ProcessPoolExecutor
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
from parkes import ArchiveFile
from archive_windows import (
    read_prefix,
    decode_window,
    GROUP_BYTES,
    GROUP_FLOATS,
    LZ4_BOUND,
)


def task(args):
    url, bank, keys, cache, lib = args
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
        entries = {}
        for key in keys:
            f = regs[key]["frequency_mhz"]
            center = round((f - header["fch1"]) / header["foff"])
            b, c = divmod(center, width)
            if c < 900 or c + 901 > width or center >= d.shape[-1]:
                raise ValueError(key)
            entries.setdefault(b, {})[key] = c
        idx = {}
        for b in entries:
            for t in range(nt):
                v = d.id.get_chunk_info_by_coord((t, 0, b * width))
                if v.filter_mask:
                    raise ValueError((b, t))
                idx[b, t] = v.byte_offset, v.size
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
            for b, centers in sorted(
                entries.items(), key=lambda kv: max(kv[1].values())
            ):
                if all(k in saved for k in centers):
                    continue
                cubes = {k: np.empty((nt, 1801), dtype="<f4") for k in centers}
                nbytes = 12 + ((max(centers.values()) + 900) // GROUP_FLOATS + 1) * (
                    4 + LZ4_BOUND
                )
                for t in range(nt):
                    offset, size = idx[b, t]
                    for attempt in range(3):
                        try:
                            packet = read_prefix(
                                conn, uri.path, header, offset, min(size, nbytes)
                            )
                            break
                        except (OSError, http.client.HTTPException):
                            conn.close()
                            if attempt == 2:
                                raise
                    for k, c in centers.items():
                        cubes[k][t] = decode_window(
                            packet, width, c - 900, c + 901, scratch
                        )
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
    finally:
        conn.close()
    return bank + "-" + scan, dict(header=header, windows=saved)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--cache", type=Path, required=True)
    a.add_argument("--library", type=Path, required=True)
    a.add_argument("--output", type=Path, required=True)
    a.add_argument("--workers", type=int, default=6)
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
            )
        )
    # Interleave recorder banks to avoid delaying partial cadence coverage.
    tasks.sort(key=lambda t: (t[0].split(".rawspec")[0][-4:], t[1]))
    with ProcessPoolExecutor(opt.workers) as pool:
        report = dict(pool.map(task, tasks))
    write(opt.output, report)
