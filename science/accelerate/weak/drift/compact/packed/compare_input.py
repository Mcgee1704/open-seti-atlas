"""Measure checked local input under per-file cache controls on Linux."""

import json
import statistics
import sys
import tempfile
import time
from pathlib import Path

from codec import MODES, build, check, restore
from cold_io import cold, validate_io
from first_read import counters, source
from input_order import EXPECTED, checked
from storage import cold_file


def read_one(folder, root, fn, mode):
    if mode == "extent":
        row, h = cold(folder, lambda: checked(folder, mode)[1])
        validate_io(row)
    else:
        path = root / (mode + ".bin")
        check(path.is_file() and not path.is_symlink(), "Expected a regular pack")
        disk, speed = source(path)
        row = cold_file(path)
        before, old = counters(disk)
        t = time.perf_counter()
        values, h = restore(folder, path, mode, fn)
        elapsed = time.perf_counter() - t
        after, new = counters(disk)
        row.update(
            wall=elapsed, read_bytes=after - before, sectors=new - old, link=speed
        )
        del values
        check(
            row["resident_before"] == 0
            and row["link"] == "6.0 Gbps"
            and row["read_bytes"] >= row["input_bytes"]
            and row["sectors"] * 512 >= row["input_bytes"],
            "Could not establish cold read",
        )
    check(h == EXPECTED, "Unexpected assembled channel")
    return dict(row, mode=mode)


def compare(folder, root, tmp):
    fn = build(tmp)
    trials = []
    log = root / "checked.jsonl"

    def run(mode):
        row = read_one(folder, root, fn, mode)
        with log.open("a") as f:
            print(json.dumps(row), file=f)
        print(mode, round(row["wall"], 4), flush=True)
        return row["wall"]

    check(not log.exists(), "Use a clean study directory")
    for j in range(3):
        trials.append({m: run(m) for m in MODES[j:] + MODES[:j]})
    med = {m: statistics.median(r[m] for r in trials) for m in MODES}
    best = min(med, key=med.get)
    pairs = []
    for i in range(6):
        order = [best, "extent"] if i % 2 else ["extent", best]
        pairs.append({m: run(m) for m in order})
    base, new = [statistics.median(v[k] for v in pairs) for k in ("extent", best)]
    data = {
        "screen_s": trials,
        "median_s": med,
        "winner": best,
        "pairs_s": pairs,
        "original_s": base,
        "packed_s": new,
        "ratio": base / new,
    }
    with (root / "result.json").open("x") as f:
        print(json.dumps(data, indent=2, allow_nan=False), file=f)
    print(data)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        compare(*map(Path, sys.argv[1:]), Path(tmp))
