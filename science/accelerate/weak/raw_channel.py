"""Read bounded ranges of a single public blc23 GUPPI RAW channel."""

import argparse
import concurrent.futures
import hashlib
import json
import time
import urllib.request
from pathlib import Path

URL = "https://bldata.berkeley.edu/ATLAS/GB_ATLAS_raw/blc23_guppi_61027_17226_DIAG_3I_ATLAS_0013.0000.raw"
ETAG = '"69438761-4000e0000"'
SIZE = 17180786688
HEAD, DATA, CHANNEL = 7168, 134217728, 2097152
BLOCK = HEAD + DATA
LENGTH = HEAD + CHANNEL
RATE = 2929687.5
INDEX_SHA256 = "0be927d6e7d3a15573861fea297e72a8eb7951653363d5a020a529ab0eb31b51"


def validated_index(folder):
    data = (folder / "index.json").read_bytes()
    if hashlib.sha256(data).hexdigest() != INDEX_SHA256:
        raise ValueError("Block list differs from the original 80-block acquisition")
    return json.loads(data)


def inspect(buf, b):
    if len(buf) != LENGTH:
        raise ValueError("Incomplete block")
    cards = {}
    for i in range(0, HEAD, 80):
        row = buf[i : i + 80].decode("ascii")
        if row.strip() == "END":
            break
        key, sep, val = row.partition("=")
        if sep:
            cards[key.strip()] = val.strip().strip("'").strip()
    else:
        raise ValueError("Missing header terminator")
    if (i + 80 + 511) // 512 * 512 != HEAD:
        raise ValueError("Unexpected padding")
    for field, v in {
        "BLOCSIZE": DATA,
        "OBSNCHAN": 64,
        "NPOL": 4,
        "NBITS": 8,
        "OVERLAP": 0,
        "PKTSIZE": 8192,
        "PKTIDX": 16384 * b,
        "DIRECTIO": 1,
        "SCAN": 13,
        "STT_IMJD": 61027,
        "STT_SMJD": 17226,
        "NDROP": 0,
        "DROPBLK": 0,
        "NPKT": 16384,
        "CHAN_BW": -2.9296875,
        "OBSFREQ": 1595.21484375,
    }.items():
        if float(cards[field]) != v:
            raise ValueError(f"{field} at {b} is {cards[field]}")
    if cards["BACKEND"] != "GUPPI" or abs(1 / float(cards["TBIN"]) - RATE) > 1e-5:
        raise ValueError("Invalid sample clock or backend")
    return {
        "block": b,
        "sha256": hashlib.sha256(buf).hexdigest(),
        "pktidx": int(cards["PKTIDX"]),
    }


def fetch(folder, b):
    dest = folder / f"ch0-{b:03}.dat"
    if dest.exists():
        return inspect(dest.read_bytes(), b)
    start = b * BLOCK
    end = start + LENGTH - 1
    req = urllib.request.Request(
        URL,
        headers={
            "Range": f"bytes={start}-{end}",
            "If-Match": ETAG,
            "Accept-Encoding": "identity",
        },
    )
    for trial in range(3):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                if (
                    r.status != 206
                    or r.headers.get("ETag") != ETAG
                    or r.headers.get("Content-Range") != f"bytes {start}-{end}/{SIZE}"
                    or int(r.headers["Content-Length"]) != LENGTH
                ):
                    raise ValueError("Unexpected server response")
                data = r.read(LENGTH + 1)
            rec = inspect(data, b)
            tmp = dest.with_suffix(".tmp")
            tmp.write_bytes(data)
            tmp.replace(dest)
            print(b, round(time.monotonic() - started, 2), flush=True)
            return rec
        except (OSError, ValueError) as err:
            print("error", b, str(err), flush=True)
            time.sleep(2**trial)
    return {"block": b, "missing": True}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    a = p.parse_args()
    started = time.monotonic()
    a.folder.mkdir(parents=True, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        records = list(pool.map(lambda b: fetch(a.folder, b), range(1, 81)))
    data = json.dumps({"url": URL, "etag": ETAG, "records": records}, indent=2).encode()
    if hashlib.sha256(data).hexdigest() != INDEX_SHA256:
        raise ValueError(
            "Incomplete or changed acquisition. Keep prior index and inspect affected blocks."
        )
    dest = a.folder / "index.json"
    if dest.exists():
        validated_index(a.folder)
    else:
        dest.write_bytes(data)
