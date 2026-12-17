"""Append 45 verified channel-zero blocks to a separate private folder."""

import concurrent.futures
import json
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from raw_channel import BLOCK, ETAG, LENGTH, SIZE, URL, inspect, validated_index


def fetch(folder, b):
    if not 81 <= b <= 125:
        raise ValueError("Outside extension")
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
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=35) as r:
                if (
                    r.status != 206
                    or r.geturl() != URL
                    or r.headers.get("ETag") != ETAG
                    or r.headers.get("Content-Range") != f"bytes {start}-{end}/{SIZE}"
                    or int(r.headers["Content-Length"]) != LENGTH
                ):
                    raise ValueError("Wrong archive response")
                data = r.read(LENGTH + 1)
            rec = inspect(data, b)
            with dest.open("xb") as f:
                f.write(data)
            print("Checked", b, flush=True)
            return rec
        except OSError as err:
            print(b, str(err), flush=True)
            if attempt == 2:
                raise
            time.sleep(2**attempt)


def build(old, folder):
    folder.mkdir(exist_ok=True, parents=True)
    records = validated_index(old)["records"]
    if [r["block"] for r in records] != list(range(1, 81)):
        raise ValueError("Unexpected original sequence")
    t = time.monotonic()
    first = fetch(folder, 81)
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        rest = list(pool.map(lambda b: fetch(folder, b), range(82, 126)))
    result = {"url": URL, "etag": ETAG, "records": records + [first] + rest}
    with (folder / "index.json").open("x") as f:
        json.dump(result, f, indent=2)
    print("Elapsed seconds", time.monotonic() - t)


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
