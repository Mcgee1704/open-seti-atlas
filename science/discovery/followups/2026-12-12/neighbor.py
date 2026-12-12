"""Measure how much of the ch514 model response comes from neighboring bins."""

import hashlib
import json
import sys
from pathlib import Path

import h5py
import hdf5plugin  # noqa: F401 - register archive compression filters
from atlas import neural, pipeline

folder = Path(__file__).parent
register = json.loads((folder.parents[1] / "gbt-0013.json").read_text())
source_dir, model_path, destination = map(Path, sys.argv[1:])
model = json.loads(model_path.read_text())
canonical = json.dumps(
    model, sort_keys=True, allow_nan=False, separators=(",", ":")
).encode()
assert hashlib.sha256(canonical).hexdigest() == register["detector"]
result = {}
for scan, source in register["scans"].items():
    path = source_dir / source["file"]
    assert pipeline.digest(path) == source["sha256"]
    with h5py.File(path) as obs:
        power = obs["data"][:, 0, :2048]
    _, relative = pipeline.normalize(power)
    patch = neural.patches(relative)[514]
    # Replace one column in the model input by the normalization baseline.
    # This measures model dependence while preserving every other feature.
    values = {"native": float(neural.score(patch[None], model)[0])}
    for delta in range(-4, 5):
        masked = patch.copy()
        masked[:, 4 + delta] = 0.0
        values[f"mask_ch{514 + delta}"] = float(neural.score(masked[None], model)[0])
    result[scan] = values
destination.write_text(json.dumps(result, indent=2) + "\n")
