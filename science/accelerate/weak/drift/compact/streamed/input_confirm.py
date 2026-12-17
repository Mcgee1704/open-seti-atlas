"""Fresh matched confirmation for input only. These times exclude the GPU."""

import json
import statistics
import sys
from pathlib import Path

from cold_io import cold, validate_io
from input_order import EXPECTED, MODES, checked


def confirm(folder, source, dest):
    evidence = json.loads(source.read_text())
    for item in evidence["trials"]:
        validate_io(item)
        if item["digest"] != EXPECTED:
            raise ValueError("Earlier hash mismatch")
    best = min(
        MODES,
        key=lambda m: statistics.median(
            r["wall"] for r in evidence["trials"] if r["mode"] == m
        ),
    )
    if best != evidence["choice"]:
        raise ValueError("Inconsistent screening selection")
    pairings = []
    for i in range(6):
        pair = {}
        for label in ("candidate", "original") if i % 2 else ("original", "candidate"):
            mode = best if label == "candidate" else "serial"
            timing, actual = cold(folder, lambda mode=mode: checked(folder, mode)[1])
            validate_io(timing)
            if actual != EXPECTED:
                raise ValueError("Channel hash mismatch")
            pair[label] = timing
            print(i, mode, timing["wall"], flush=True)
        pair["ratio"] = pair["original"]["wall"] / pair["candidate"]["wall"]
        pairings.append(pair)
    old, new = [
        statistics.median(r[k]["wall"] for r in pairings)
        for k in ("original", "candidate")
    ]
    summary = {
        "mode": best,
        "pairs": pairings,
        "digest": EXPECTED,
        "old": old,
        "new": new,
        "ratio_of_medians": old / new,
        "pair_median": statistics.median(v["ratio"] for v in pairings),
    }
    with dest.open("x") as f:
        json.dump(summary, f, indent=2, allow_nan=False)


if __name__ == "__main__":
    confirm(*map(Path, sys.argv[1:]))
