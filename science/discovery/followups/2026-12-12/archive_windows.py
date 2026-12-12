"""Read verified high-resolution windows from logged Berkeley HTTP byte ranges."""

from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import http.client
from pathlib import Path
import struct
from urllib.parse import urlparse

import h5py
import hdf5plugin
import numpy as np

GROUP_BYTES = 8192
GROUP_FLOATS = GROUP_BYTES // 4
LZ4_BOUND = GROUP_BYTES + GROUP_BYTES // 255 + 16


def load_index():
    with gzip.open(Path(__file__).with_name("chunk-offsets.csv.gz"), "rt") as stream:
        return {
            (r["scan"], int(r["time_row"]), int(r["block"])): (
                int(r["offset"]),
                int(r["size"]),
            )
            for r in csv.DictReader(stream)
        }


def read_prefix(conn, path, source, start, length):
    end = start + length - 1
    conn.request(
        "GET",
        path,
        headers={"Range": f"bytes={start}-{end}", "If-Match": source["etag"]},
    )
    with conn.getresponse() as response:
        expected = f"bytes {start}-{end}/{source['size']}"
        if response.status != 206 or response.headers.get("Content-Range") != expected:
            raise OSError(
                f"Unexpected archive response for {path} (HTTP {response.status})"
            )
        data = response.read()
        if len(data) != length:
            raise OSError("Incomplete archive response")
        return data


def decode_window(data, block_size, start, stop, scratch):
    total, group_size = struct.unpack_from(">QI", data)
    if (total, group_size) != (4 * block_size, GROUP_BYTES):
        raise ValueError("Unexpected bitshuffle chunk header")
    first = start // GROUP_FLOATS
    last = (stop - 1) // GROUP_FLOATS
    pieces = []
    pos = 12
    for group in range(last + 1):
        packed_bytes = struct.unpack_from(">I", data, pos)[0]
        end = pos + 4 + packed_bytes
        if not 0 < packed_bytes <= LZ4_BOUND or end > len(data):
            raise ValueError("Invalid compressed group length")
        if group >= first:
            # Standard HDF5 decoding of one complete bitshuffle/LZ4 group.
            packet = struct.pack(">QI", GROUP_BYTES, GROUP_BYTES) + data[pos:end]
            scratch.id.write_direct_chunk((0,), packet)
            scratch.flush()
            scratch.refresh()
            pieces.append(scratch[:])
        pos = end
    offset = start - first * GROUP_FLOATS
    return np.concatenate(pieces)[offset : offset + stop - start]


def read_scan(task):
    scan, source, channel_mhz, times, half, index = task
    center = round((channel_mhz - source["fch1"]) / source["foff"])
    block, within = divmod(center, source["block"])
    start, stop = within - half, within + half + 1
    if not 0 <= start < stop <= source["block"]:
        raise ValueError("Window exceeds indexed HDF5 chunk")
    url = urlparse(source["url"])
    if url.scheme != "https" or url.hostname != "bldata.berkeley.edu":
        raise ValueError("Expected the Berkeley HTTPS archive")
    conn = http.client.HTTPSConnection(url.netloc, timeout=45)
    rows = []
    try:
        with h5py.File.in_memory() as memory:
            scratch = memory.create_dataset(
                "group",
                (GROUP_FLOATS,),
                chunks=(GROUP_FLOATS,),
                dtype="<f4",
                **hdf5plugin.Bitshuffle(nelems=GROUP_FLOATS, cname="lz4"),
            )
            for t in times:
                location, size = index[scan, t, block]
                groups = (stop - 1) // GROUP_FLOATS + 1
                length = min(size, 12 + groups * (4 + LZ4_BOUND))
                for attempt in range(3):
                    try:
                        data = read_prefix(conn, url.path, source, location, length)
                        break
                    except (OSError, http.client.HTTPException):
                        conn.close()
                        if attempt == 2:
                            raise
                rows.append(decode_window(data, source["block"], start, stop, scratch))
    finally:
        conn.close()
    return np.array(rows)


def fetch_cube(archive, record, half):
    index = load_index()
    tasks = [
        (scan, src, record["frequency_mhz"], record["rows"], half, index)
        for scan, src in sorted(archive.items())
    ]
    with ThreadPoolExecutor(6) as pool:
        return np.array(list(pool.map(read_scan, tasks)))
