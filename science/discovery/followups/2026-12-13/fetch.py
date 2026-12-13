"""Fetch the prescribed C-band subwindows and verify the checked-in sample digests."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import http.client
import json
from pathlib import Path
import sys
from urllib.parse import urlparse
import h5py
import hdf5plugin
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "2026-12-12"))
from parkes import ArchiveFile
from archive_windows import (
    read_prefix,
    decode_window,
    LZ4_BOUND,
    GROUP_BYTES,
    GROUP_FLOATS,
)
from lines import file_digest

BLOCKS = tuple(range(4, 61, 8))
CENTERS = tuple(range(4096, 32769, 4096))


def one(task):
    url, out, band = task
    scan = url.split(".rawspec")[0][-4:]
    uri = urlparse(url)
    with ArchiveFile(url) as remote, h5py.File(remote) as h:
        d = h["data"]
        width = d.chunks[-1]
        nt = d.shape[0]
        if d.chunks[:2] != (1, 1) or nt < 16 or width <= max(CENTERS) + 900:
            raise ValueError("Unexpected chunk geometry")
        meta = dict(
            url=url,
            shape=list(d.shape),
            chunk=list(d.chunks),
            **remote.source,
            **{k: float(d.attrs[k]) for k in ("tstart", "tsamp", "fch1", "foff")},
        )
        idx = {}
        for block in BLOCKS:
            for t in range(nt):
                v = d.id.get_chunk_info_by_coord((t, 0, block * width))
                if v.filter_mask:
                    raise ValueError("Unexpected filter mask")
                idx[t, block] = v.byte_offset, v.size
    conn = http.client.HTTPSConnection(uri.netloc, timeout=30)
    info = {}
    try:
        with h5py.File.in_memory() as mem:
            scratch = mem.create_dataset(
                "group",
                (GROUP_FLOATS,),
                chunks=(GROUP_FLOATS,),
                dtype="<f4",
                **hdf5plugin.Bitshuffle(nelems=GROUP_FLOATS, cname="lz4"),
            )
            for b in BLOCKS:
                name = f"{scan}-{b}.npy"
                dest = out / name
                if not dest.exists():
                    cube = np.empty((len(CENTERS), nt, 1801), dtype="<f4")
                    left = CENTERS[0] - 900
                    right = CENTERS[-1] + 901
                    for t in range(nt):
                        pos, size = idx[t, b]
                        n = min(
                            size,
                            12 + ((right - 1) // GROUP_FLOATS + 1) * (4 + LZ4_BOUND),
                        )
                        for attempt in range(3):
                            try:
                                packet = read_prefix(conn, uri.path, meta, pos, n)
                                break
                            except (OSError, http.client.HTTPException):
                                conn.close()
                                if attempt == 2:
                                    raise
                        vals = decode_window(packet, width, left, right, scratch)
                        for i, c in enumerate(CENTERS):
                            cube[i, t] = vals[c - 900 - left : c + 901 - left]
                    tmp = dest.with_suffix(".tmp")
                    with tmp.open("wb") as f:
                        np.save(f, cube, allow_pickle=False)
                    tmp.replace(dest)
                arr = np.load(dest, allow_pickle=False)
                if arr.shape != (len(CENTERS), nt, 1801):
                    raise ValueError(name)
                for c, z in zip(CENTERS, arr):
                    info[f"{band}-b{b}-f{c}"] = dict(
                        sha256=file_digest(z),
                        frequency_mhz=meta["fch1"] + (b * width + c) * meta["foff"],
                    )
                print(scan, b, "complete", flush=True)
    finally:
        conn.close()
    return scan, dict(header=meta, windows=info)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--band", choices=["C", "X", "Ci", "Xi"], default="C")
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(6) as pool:
        report = dict(
            pool.map(
                one,
                [
                    (u, args.directory, args.band)
                    for u in json.loads(
                        (
                            HERE
                            / (
                                "sources.json"
                                if args.band == "C"
                                else f"sources-{args.band.lower()}.json"
                            )
                        ).read_text()
                    )
                ],
            )
        )
    expected = HERE / (
        "samples.json" if args.band == "C" else f"samples-{args.band.lower()}.json"
    )
    if expected.exists() and json.loads(expected.read_text()) != report:
        raise ValueError("Archive differs from published manifest")
    args.manifest.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
