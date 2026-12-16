"""Advance by one verified channel of the same Green Bank voltage observation."""

import argparse
import fcntl
import json
import tempfile
import time
import urllib.request
from pathlib import Path

import numpy as np
from engine import Compact, verify
from fft_bench import compare, host
from raw_channel import BLOCK, CHANNEL, ETAG, HEAD, SIZE, URL, validated_index
from reference import GROUPS, UNITS, ZERO, N, T, digest, summary
from review import products, write_events, write_windows
from voltage import load

CONTROL = {
    "windows.csv": "41246f592a4d41b74cea786683d4b53e35e5aefff4535f36e3bebc5ba49b67eb",
    "crossings.csv": "90291a7959363f9b67453e3e1676a92eb8f4c8e7675739aee348dfaa39b52558",
}
POWER = "acd2c421d7aa2899df48411b2a2f2e90450285c1b7537d8294ff05e8f6b8b891"
OUTPUTS = (*CONTROL, "all_windows.npz", "zero.npy")


def bounds(block, channel):
    if not (1 <= block <= 80 and 1 <= channel < 64):
        raise ValueError("Outside the verified observation")
    start = block * BLOCK + HEAD + channel * CHANNEL
    return start, start + CHANNEL - 1


def download(start, end):
    req = urllib.request.Request(
        URL,
        headers={
            "Range": f"bytes={start}-{end}",
            "If-Match": ETAG,
            "Accept-Encoding": "identity",
        },
    )
    with urllib.request.urlopen(req, timeout=25) as response:
        if (
            response.status != 206
            or response.geturl() != URL
            or response.headers.get("ETag") != ETAG
            or response.headers.get("Content-Range") != f"bytes {start}-{end}/{SIZE}"
            or int(response.headers["Content-Length"]) != CHANNEL
        ):
            raise ValueError("Unexpected archive range or version")
        return response.read(CHANNEL + 1)


def piece(cache, block, channel, fetch):
    """Bind the saved checksum to the archive version and exact byte range."""
    start, end = bounds(block, channel)
    prefix = f"c{channel:02}-b{block:03}"
    files = list(cache.glob(prefix + "-*.dat"))
    if len(files) > 1:
        raise ValueError("Ambiguous cached input")
    if files:
        data = files[0].read_bytes()
    elif fetch:
        data = download(start, end)
    else:
        raise FileNotFoundError(f"{prefix} is pending. Fetch disabled.")
    if len(data) != CHANNEL:
        raise ValueError("Incomplete channel payload")
    h = digest(f"{URL} {ETAG} {start} {end}\n".encode() + data)
    dest = cache / f"{prefix}-{h}.dat"
    if files:
        if files != [dest]:
            raise ValueError("Cached payload changed")
    else:
        part = cache / (prefix + ".part")
        part.write_bytes(data)
        part.replace(dest)
    return data


def inputs(basis, cache, channel, fetch):
    # Revalidate every header, packet index and checksum against channel zero.
    raw = load(basis)
    if channel:
        records = validated_index(basis)["records"]
        slices = raw.reshape(80, CHANNEL)
        for i, rec in enumerate(records):
            data = piece(cache, rec["block"], channel, fetch)
            slices[i] = np.frombuffer(data, dtype="i1")
    raw.flags.writeable = False
    return raw


def verified(engine, x):
    zero, stats, info = engine.compute(x, 1)
    # New channels have no archival reference. Check every reduced decision
    # against the full GPU return and the uncorrected spectrum against NumPy.
    y = engine.full.run(x)
    full = summary(y)
    if not np.array_equal(zero, y[ZERO]):
        raise ValueError("Uncorrected plane differs")
    del y
    verify(stats, full)
    for actual, ref in zip(products(stats)[1:], products(full)[1:], strict=True):
        if not np.array_equal(actual, ref):
            raise ValueError("Review differs from the full scan")
    cpu = host(x)
    check = compare(cpu, zero)
    if not check["accepted"] or not np.array_equal(
        np.flatnonzero(cpu > check["cut"]), stats[f"above{ZERO}"]
    ):
        raise ValueError("Original CPU crossings differ")
    return zero, stats, info


def next_channel(state):
    for channel in range(64):
        folder = state / f"channel-{channel:02}"
        if not folder.exists():
            return channel
        record = json.loads((folder / "complete.json").read_bytes())
        if (
            record["channel"] != channel
            or record["url"] != URL
            or record["etag"] != ETAG
            or record["windows"] != GROUPS
            or record["rates"] != len(UNITS)
            or record["blocks"] != [1, 80]
            or set(record["sha256"]) != set(OUTPUTS)
        ):
            raise ValueError("Invalid completed channel")
        for file in OUTPUTS:
            if digest((folder / file).read_bytes()) != record["sha256"][file]:
                raise ValueError("Completed channel output changed")
    return None


def advance(basis, state, fetch):
    start = time.monotonic()
    channel = next_channel(state)
    if channel is None:
        return {"status": "exhausted", "new_channels": 0}
    cache = state / "cache"
    cache.mkdir(exist_ok=True)
    raw = inputs(basis, cache, channel, fetch)
    ready = time.monotonic()
    with tempfile.TemporaryDirectory(dir=state) as tmp:
        stage = Path(tmp) / "result"
        stage.mkdir()
        zero, stats, info = verified(Compact(Path(tmp)), raw)
        counts = write_windows(stage / "windows.csv", stats)
        n = write_events(stage / "crossings.csv", stats)
        np.savez(stage / "all_windows.npz", **stats)
        np.save(stage / "zero.npy", zero, allow_pickle=False)
        hashes = {f: digest((stage / f).read_bytes()) for f in OUTPUTS}
        if channel == 0 and (
            digest(zero) != POWER or any(hashes[f] != h for f, h in CONTROL.items())
        ):
            raise ValueError("Archived voltage control changed")
        record = {
            "status": "control" if channel == 0 else "checked",
            "new_channels": int(channel != 0),
            "channel": channel,
            "url": URL,
            "etag": ETAG,
            "blocks": [1, 80],
            "input_sha256": digest(raw),
            "sha256": hashes,
            "windows": GROUPS,
            "rates": len(UNITS),
            "spacing_hz": 1 / T,
            "bins_per_rate": N,
            "crossings": n,
            "zero_crossings": len(stats[f"above{ZERO}"]),
            "reviewed": counts,
            "reduction": info,
            "input_s": ready - start,
            "total_s": time.monotonic() - start,
        }
        (stage / "complete.json").write_text(
            json.dumps(record, indent=2, allow_nan=False) + "\n"
        )
        stage.rename(state / f"channel-{channel:02}")
        return record


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("basis", type=Path)
    p.add_argument("state", type=Path)
    p.add_argument(
        "--fetch",
        action="store_true",
        help="Allow missing ranges from the pinned public archive",
    )
    a = p.parse_args()
    a.state.mkdir(exist_ok=True, parents=True)
    with (a.state / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        print(json.dumps(advance(a.basis, a.state, a.fetch)))
