"""Compare a grid- and DC-aware ranking with the original on real OFF data."""

import json
import sys
from pathlib import Path

import h5py
import hdf5plugin  # noqa: F401 - register archive compression filters
import numpy as np

from atlas import pipeline
from patches import local_bounds, ranks, injected, load_model

FOLDER = Path(__file__).parent
AMPLITUDES = (0.02, 0.04, 0.08, 0.16, 0.32)


def main():
    directory, model_path, dest = map(Path, sys.argv[1:])
    register = json.loads((FOLDER.parents[1] / "gbt-0013.json").read_text())
    model = load_model(model_path, register)
    phases = sorted({c["channel"] % 1024 for c in register["candidates"]})
    tables = {}
    injections = {}
    for scan in ("0014", "0018"):
        src = register["scans"][scan]
        path = directory / src["file"]
        assert pipeline.digest(path) == src["sha256"]
        with h5py.File(path) as h:
            power = h["data"][:, 0, :]
        scores = {}
        for phase in phases:
            for ch in range(phase, power.shape[1], 1024):
                lo, hi = local_bounds(ch)
                if lo < 0 or hi > power.shape[1]:
                    continue
                scores[ch] = ranks(power[:, lo:hi], lo, ch, model)
        tables[scan] = scores
        if scan == "0018":
            for c in register["candidates"]:
                ch = c["channel"]
                lo, hi = local_bounds(ch)
                local = power[:, lo:hi]
                injections[c["id"]] = {}
                for amplitude in AMPLITUDES:
                    altered = injected(local, ch - lo, ch, amplitude)
                    injections[c["id"]][str(amplitude)] = ranks(altered, lo, ch, model)
    calibration = tables["0014"]
    thresholds = {
        name: float(np.quantile([v[name] for v in calibration.values()], 0.995))
        for name in ("native", "median_masked")
    }
    out = {
        "phases": phases,
        "thresholds": thresholds,
        "controls": tables,
        "injected": injections,
    }
    dest.write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
