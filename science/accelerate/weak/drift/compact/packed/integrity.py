"""Repeat aggregate verification, including selected failures on real frames."""

import json
import sys
import tempfile
from pathlib import Path

from codec import MODES, PREFIX, SIZE, build, check, read_header, restore, take, zstd
from cold_io import validate_io
from input_order import EXPECTED
from raw_channel import LENGTH


def verify(first, folder, tmp):
    prepared = json.loads((folder / "prepare.json").read_bytes())
    summary = json.loads((folder / "result.json").read_bytes())
    rows = [
        json.loads(line) for line in (folder / "checked.jsonl").read_text().splitlines()
    ]
    plan = [
        (m, x)
        for row in summary["screen_s"] + summary["pairs_s"]
        for m, x in row.items()
    ]
    check(len(rows) == len(plan) == 21, "Missing timing record")
    for row, (mode, t) in zip(rows, plan, strict=True):
        check((row["mode"], row["wall"]) == (mode, t), "Trial mismatch")
        if mode == "extent":
            validate_io(row)
        else:
            n = prepared["sizes"][mode]["total_bytes"]
            check(
                row["resident_before"] == 0
                and row["link"] == "6.0 Gbps"
                and row["input_bytes"] == n
                and row["read_bytes"] >= n
                and row["sectors"] * 512 >= n,
                "Read evidence",
            )
    fn = build(tmp)
    for mode in MODES:
        path = folder / (mode + ".bin")
        check(restore(first, path, mode, fn)[1] == EXPECTED, "Incorrect voltage bytes")
    src = folder / "zstd.bin"
    with src.open("rb") as f:
        read_header(f, "zstd")

        def frame():
            n = SIZE.unpack(take(f, SIZE.size))[0]
            check(0 < n <= 2 * LENGTH, "Source frame size")
            return take(f, n)

        a, b = frame(), frame()
        more = b"".join(SIZE.pack(len(v)) + v for v in (frame() for _ in range(4)))
    head = src.open("rb")
    with head:
        prefix = take(head, PREFIX.size)
    corrupt = bytearray(zstd.decompress(a))
    corrupt[-1] ^= 1
    rejected = []
    for label, bad in [
        ("reordered", b),
        ("changed_sample", zstd.compress(corrupt)),
        ("unfinished", a[:-1]),
        ("extra_frame", a + a),
    ]:
        path = tmp / (label + ".bin")
        # Six complete frames make the reader check the first pending
        # validation before it can encounter EOF on the shortened test pack.
        path.write_bytes(
            prefix + SIZE.pack(len(bad)) + bad + SIZE.pack(len(b)) + b + more
        )
        try:
            restore(first, path, "zstd", fn)
        except (ValueError, zstd.ZstdError) as err:
            check("Unexpected end" not in str(err), "Inconclusive damage check")
            rejected.append(label)
        else:
            raise ValueError("Malformed frame accepted")
    return {
        "verified_reads": len(rows),
        "restored_archives": len(MODES),
        "rejected_cases": rejected,
    }


if __name__ == "__main__":
    first, folder, out = map(Path, sys.argv[1:])
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        result = verify(first, folder, Path(tmp))
    with out.open("x") as f:
        json.dump(result, f, indent=2)
    print(result)
