"""Look for exactly matching final-stage arithmetic on three full planes."""

import json
import sys
import tempfile
from pathlib import Path

import numpy as np
from finish import Finish
from input_order import checked
from reference import digest


def probe(folder, output):
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        f = Finish(Path(tmp))
        x, _ = checked(folder, "extent")
        rates = [0, -16, 11]
        ref = f.base.full.run(x, merge=False, rates=rates)
        expected = "acd2c421d7aa2899df48411b2a2f2e90450285c1b7537d8294ff05e8f6b8b891"
        if digest(ref[0]) != expected:
            raise ValueError("Reference drift")
        results = {}
        for i in range(8):
            out = f.planes(x, i, rates)
            counts = [
                int(np.count_nonzero(a != b)) for a, b in zip(out, ref, strict=True)
            ]
            print(i, counts, flush=True)
            results[i] = counts
            del out
        with output.open("x") as stream:
            json.dump({"rates": rates, "mismatches": results}, stream, indent=2)


if __name__ == "__main__":
    probe(*map(Path, sys.argv[1:]))
