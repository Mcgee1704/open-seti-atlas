"""Read the fine-resolution S pointing metadata for resumable partial reporting."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import h5py
from search import OLD, read, write
from parkes import ArchiveFile


def one(args):
    label, rec = args
    url = rec["url"].replace("0002.h5", "0000.h5")
    with ArchiveFile(url) as f, h5py.File(f) as h:
        d = h["data"]
        return label, dict(
            url=url,
            size=f.source["size"],
            etag=f.source["etag"],
            shape=list(d.shape),
            chunk=list(d.chunks),
            **{k: float(d.attrs[k]) for k in ("tstart", "tsamp", "fch1", "foff")},
        )


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--output", type=Path, required=True)
    o = a.parse_args()
    with ThreadPoolExecutor(6) as pool:
        out = dict(pool.map(one, read(OLD / "second-receiver.json")["archive"].items()))
    write(o.output, out)
