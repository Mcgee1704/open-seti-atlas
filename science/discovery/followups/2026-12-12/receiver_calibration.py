"""Recalibrate on one S-band reference and evaluate on two different pointings."""

from pathlib import Path
import json
import sys
import h5py
import hdf5plugin  # noqa: F401 - register archive compression filters
import numpy as np
from atlas import pipeline
from patches import load_model, local_bounds, ranks

HERE = Path(__file__).parent


def main():
    directory, model_path, out = map(Path, sys.argv[1:])
    register = json.loads((HERE.parents[1] / "gbt-0013.json").read_text())
    model = load_model(model_path, register)
    s = json.loads((HERE / "second-receiver.json").read_text())
    scores = {scan: {} for scan in ("0030", "0032", "0034")}
    for bank in ("blc25", "blc26"):
        phases = sorted(
            {v["channel"] % 1024 for v in s["candidates"].values() if v["bank"] == bank}
        )
        for scan, table in scores.items():
            src = s["archive"][f"{bank}-{scan}"]
            path = directory / src["file"]
            if pipeline.digest(path) != src["sha256"]:
                raise ValueError("S-band digest mismatch")
            with h5py.File(path) as h:
                power = h["data"][:, 0, :]
            for phase in phases:
                for ch in range(phase, power.shape[1], 1024):
                    lo, hi = local_bounds(ch)
                    if 0 <= lo and hi <= power.shape[1]:
                        table[f"{bank}-{ch}"] = ranks(power[:, lo:hi], lo, ch, model)
    cutoffs = {
        m: float(np.quantile([v[m] for v in scores["0030"].values()], 0.995))
        for m in ("native", "median_masked")
    }
    report = dict(thresholds=cutoffs, controls=scores)
    out.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
