"""Read only channel zero of blocks 126 through 250 of the same public scan."""

import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

from raw_channel import BLOCK, ETAG, HEAD, LENGTH, SIZE, URL, inspect

NEXT = URL.replace(".0000.raw", ".0001.raw")
VERSION = '"69438777-4000e0000"'


def source(index):
    if not 126 <= index <= 250 or SIZE != 128 * BLOCK or NEXT == URL:
        raise ValueError("Unexpected archive geometry")
    return (URL, ETAG) if index < 128 else (NEXT, VERSION)


def fetch(index, n):
    url, tag = source(index)
    start = (index % 128) * BLOCK
    end = start + n - 1
    request = urllib.request.Request(
        url,
        headers={
            "Range": f"bytes={start}-{end}",
            "If-Match": tag,
            "Accept-Encoding": "identity",
        },
    )
    with urllib.request.urlopen(request, timeout=32) as resp:
        if (
            resp.status != 206
            or resp.geturl() != url
            or resp.headers.get("ETag") != tag
            or resp.headers.get("Content-Range") != f"bytes {start}-{end}/{SIZE}"
            or int(resp.headers["Content-Length"]) != n
        ):
            raise ValueError("Wrong range, version or response")
        block = resp.read(n + 1)
    if len(block) != n:
        raise ValueError("Incomplete range")
    return block


def fields(block):
    data = {}
    for i in range(0, HEAD, 80):
        row = block[i : i + 80].decode("ascii")
        if row.strip() == "END":
            break
        k, sep, v = row.partition("=")
        if sep:
            data[k.strip()] = v.strip().strip("'").strip()
    return data


def verify(block, reference):
    actual = fields(block)
    for k in (
        "STTVALID",
        "STT_OFFS",
        "TELESCOP",
        "FRONTEND",
        "POL_TYPE",
        "SRC_NAME",
        "NRCVR",
        "OBSBW",
        "OFFSET0",
        "OFFSET1",
        "OFFSET2",
        "OFFSET3",
        "SCALE0",
        "SCALE1",
        "SCALE2",
        "SCALE3",
    ):
        if actual[k] != reference[k]:
            raise ValueError("Header changed at " + k)
    return actual


def acquire(previous, out, check_only=False):
    reference = fields((previous / "ch0-125.dat").read_bytes())
    if check_only:
        for i in (126, 127, 128, 129, 250):
            block = fetch(i, HEAD)
            m = verify(block, reference)
            print(
                i,
                {
                    k: m[k]
                    for k in ("PKTIDX", "NPKT", "STTVALID", "NDROP", "DROPBLK", "TBIN")
                },
                flush=True,
            )
            if int(m["PKTIDX"]) != i * 16384 or int(m["NPKT"]) != 16384:
                raise ValueError("Sequence discontinuity")
        return
    out.mkdir(exist_ok=True)
    records = []
    for i in range(126, 251):
        path = out / f"ch0-{i:03}.dat"
        if path.exists():
            block = path.read_bytes()
        else:
            start = time.monotonic()
            for attempt in range(3):
                try:
                    block = fetch(i, LENGTH)
                    break
                except OSError:
                    if attempt == 2:
                        raise
                    time.sleep(2**attempt)
            time.sleep(max(0, 1.0 - (time.monotonic() - start)))
        verify(block, reference)
        record = inspect(block, i)
        if not path.exists():
            with path.open("xb") as f:
                f.write(block)
        records.append(record)
        if i % 10 == 0 or i in (126, 127, 128):
            print(i, record["pktidx"], flush=True)
    payload = json.dumps(
        {"files": [[URL, ETAG], [NEXT, VERSION]], "records": records}, indent=2
    ).encode()
    dst = out / "index.json"
    if dst.exists():
        if dst.read_bytes() != payload:
            raise ValueError("Existing manifest changed")
    else:
        dst.write_bytes(payload)
    print("Manifest SHA-256", hashlib.sha256(payload).hexdigest())


if __name__ == "__main__":
    acquire(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:] == ["--headers"])
