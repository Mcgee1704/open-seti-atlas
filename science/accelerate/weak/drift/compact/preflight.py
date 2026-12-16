"""Check tie rules, bad inputs, near-cutoff replay and dense output on the device."""

import json
import sys
from pathlib import Path

import numpy as np
from engine import WINDOW, ZERO, Compact, summarize, verify
from voltage import load


def run(folder, out):
    engine = Compact(out)
    x = np.ones(WINDOW * 2, "f4")
    x[[65, 128, 4096 + 88]] = 30
    code, p, ids = engine.probe(x, 4)
    if (
        code
        or p["at"].tolist() != [65, 88]
        or sorted(ids[2:5].tolist()) != [65, 128, 4184]
    ):
        raise ValueError("Tie handling")
    code, p, ids = engine.probe(x, 2)
    if code != 2 or ids[0] != 3:
        raise ValueError("Overflow check failed")
    x[:] = 0
    x[:3] = [10, 4091, 4091]
    if engine.probe(x, 8)[0] != 3:
        raise ValueError("Cutoff check failed")
    x[1] = np.nan
    if engine.probe(x, 8)[0] != 4:
        raise ValueError("Nonfinite check failed")
    raw = load(folder)[: 5 * 2**16]
    full = engine.full.run(raw)
    expected = summarize(full)
    results = {}
    for variant in (0, 1, 2):
        try:
            zero, stat, info = engine.compute(raw, variant)
            verify(stat, expected)
            if info["fallback"] or not np.array_equal(zero, full[ZERO]):
                raise ValueError("Changed zero or unexpected fallback")
            results[str(variant)] = info
        except ValueError as e:
            results[str(variant)] = {"failed": str(e)}
    zero, stat, info = engine.compute(raw, 0, 1)
    if info["fallback"] != "capacity" or not np.array_equal(zero, full[ZERO]):
        raise ValueError("Missing complete replay")
    verify(stat, expected)
    results["overflow_replay"] = info
    results["probes"] = ["ties", "overflow", "threshold", "nonfinite"]
    print(json.dumps(results), flush=True)
    (out / "preflight.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
