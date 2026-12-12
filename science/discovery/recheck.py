"""Recompute the six-scan measurements in the published register."""
import hashlib
import json
import sys
from pathlib import Path

import h5py
import hdf5plugin  # Registers the archive compression filter.

from atlas.review import measurement


def measure_scan(path, source, candidates):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != source["sha256"]:
            raise ValueError(f"Unexpected digest for {path.name}")
    with h5py.File(path) as observation:
        data = observation["data"]
        power = data[:, 0, :]
        measurements = {}
        for candidate in candidates:
            channel = candidate["channel"]
            frequency = data.attrs["fch1"] + channel * data.attrs["foff"]
            if abs(frequency - candidate["frequency_mhz"]) > 1e-8:
                raise ValueError(f"Frequency mismatch at channel {channel}")
            start = max(0, channel - 16)
            measurements[candidate["id"]] = measurement(
                power[:, start:channel + 17], channel - start
            )
        return measurements


if __name__ == "__main__":
    register = json.loads(Path(__file__).with_name("gbt-0013.json").read_text())
    for scan, source in register["scans"].items():
        values = measure_scan(Path(sys.argv[1]) / source["file"], source, register["candidates"])
        for candidate in register["candidates"]:
            if values[candidate["id"]] != candidate["measurements"][scan]:
                raise ValueError(f"Measurement mismatch for {candidate['id']} in {scan}")
    print("All recorded channel measurements reproduced.")
