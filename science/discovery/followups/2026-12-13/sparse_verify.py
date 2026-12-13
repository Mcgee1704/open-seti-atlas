"""Compare both range-reader directions with standard HDF5 decompression at two observatories."""

import argparse, http.client
from pathlib import Path
from urllib.parse import urlparse
import h5py, hdf5plugin
import numpy as np
from search import HERE, OLD, read, write, file_digest
from remote import ResilientArchive
from sparse_reads import get_windows, GROUP_FLOATS


def validate(url):
    uri = urlparse(url)
    conn = http.client.HTTPSConnection(uri.netloc, timeout=30)
    rows = []
    try:
        with (
            ResilientArchive(url) as f,
            h5py.File(f) as h,
            h5py.File.in_memory() as mem,
        ):
            d = h["data"]
            w = d.chunks[-1]
            scratch = mem.create_dataset(
                "group",
                (GROUP_FLOATS,),
                chunks=(GROUP_FLOATS,),
                dtype="<f4",
                **hdf5plugin.Bitshuffle(nelems=GROUP_FLOATS, cname="lz4"),
            )
            for t, block in [(0, 2), (d.shape[0] - 1, 12)]:
                idx = d.id.get_chunk_info_by_coord((t, 0, block * w))
                full = d[t, 0, block * w : (block + 1) * w]
                for frac in (0.03, 0.58, 0.96):
                    c = int(w * frac)
                    loc = [(c - 900, c + 901), (c + 4096, c + 4097)]
                    arr, method = get_windows(
                        conn,
                        uri.path,
                        f.source,
                        idx.byte_offset,
                        idx.size,
                        w,
                        loc,
                        scratch,
                    )
                    for a, (lo, hi) in zip(arr, loc):
                        np.testing.assert_array_equal(a, full[lo:hi])
                    rows.append(
                        dict(
                            t=t,
                            block=block,
                            centers=[c, c + 4096],
                            direction=method,
                            main_slice_sha256=file_digest(arr[0]),
                        )
                    )
    finally:
        conn.close()
    if not any(r["direction"] == "suffix" for r in rows):
        raise ValueError("Suffix test missing")
    return rows


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--output", type=Path, required=True)
    o = a.parse_args()
    urls = [
        next(iter(read(HERE / "s-headers.json").values()))["url"],
        read(OLD / "parkes-sources.json")[0]["urls"][0].replace("0002.h5", "0000.h5"),
    ]
    write(o.output, {u: validate(u) for u in urls})
