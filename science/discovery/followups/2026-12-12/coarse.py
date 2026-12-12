"""Rescore registered channels across six scans and four normalization origins."""

import json
import sys
from pathlib import Path

import h5py
import hdf5plugin  # noqa: F401 - register archive compression filters
import numpy as np
from atlas import pipeline
from patches import SHIFTS, load_model, patch_scores

folder = Path(__file__).parent
register = json.loads((folder.parents[1] / "gbt-0013.json").read_text())
source_dir, model_path, destination = map(Path, sys.argv[1:])
model = load_model(model_path, register)
threshold = model["threshold"]
rows = {}
for item in register["candidates"]:
    rows[item["id"]] = dict(
        channel=item["channel"], frequency_mhz=item["frequency_mhz"], scores={}
    )
for scan, source in register["scans"].items():
    path = source_dir / source["file"]
    assert pipeline.digest(path) == source["sha256"]
    with h5py.File(path) as obs:
        data = obs["data"]
        power = data[:, 0, :]
        for r in rows.values():
            idx = r["channel"]
            native, masked = patch_scores(power, 0, idx, model)
            r["scores"][scan] = {str(k): float(v) for k, v in zip(SHIFTS, native)}
            if abs(idx % 1024 - 512) <= 4:
                r.setdefault("dc_masked_scores", {})[scan] = {
                    str(k): float(v) for k, v in zip(SHIFTS, masked)
                }
for item in register["candidates"]:
    scores = rows[item["id"]]["scores"]
    assert np.isclose(scores["0013"]["0"], item["score"], atol=1e-7)
    assert np.isclose(scores["0014"]["0"], item["reference_score"], atol=1e-7)
result = dict(
    threshold=threshold, normalization_width=32, subband_width=1024, channels=rows
)
destination.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
