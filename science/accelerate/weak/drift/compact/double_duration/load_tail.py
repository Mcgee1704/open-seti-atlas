"""Require a contiguous, hash-locked extension of one GUPPI channel."""

import numpy as np
from acquire_tail import NEXT, VERSION, fields, verify
from extension import (
    BINS,
    CHANNEL,
    ETAG,
    HEAD,
    URL,
    digest,
    ensure,
    inspect,
    load,
    read,
)

INDEX = "e6208f3d8cdce2ea66e427f42f70e8b2976ed0454dc9ef17b5c3af95cc6af8b0"


def observation(first, more, tail):
    path = tail / "index.json"
    ensure(digest(path.read_bytes()) == INDEX, "Unexpected tail manifest")
    manifest = read(path)
    ensure(
        manifest["files"] == [[URL, ETAG], [NEXT, VERSION]]
        and len(manifest["records"]) == 125,
        "Wrong source or number of blocks",
    )
    result = np.empty((2 * BINS, 4), dtype="i1")
    result[:BINS] = load(first, more)
    ref = fields((more / "ch0-125.dat").read_bytes())
    # Check the other acquisition fields across the whole prefix too.
    for i in range(1, 126):
        path = (first if i <= 80 else more) / f"ch0-{i:03}.dat"
        with path.open("rb") as f:
            verify(f.read(HEAD), ref)
    for i, rec in enumerate(manifest["records"], 126):
        block = (tail / f"ch0-{i:03}.dat").read_bytes()
        verify(block, ref)
        ensure(inspect(block, i) == rec, "Invalid continuation")
        result[(i - 1) * (CHANNEL // 4) : i * (CHANNEL // 4)] = np.frombuffer(
            block, "i1", offset=HEAD
        ).reshape(-1, 4)
    result.flags.writeable = False
    return result
