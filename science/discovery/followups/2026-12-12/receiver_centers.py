"""Cross-map subband centers between two receiver grids at the same sky frequencies."""

from pathlib import Path
import sys, json
import h5py
import hdf5plugin  # noqa: F401 - register archive compression filters
from atlas import pipeline
from atlas.review import measurement

HERE = Path(__file__).parent


def main():
    ldir, sdir, output = map(Path, sys.argv[1:])
    register = json.loads((HERE.parents[1] / "gbt-0013.json").read_text())
    second = json.loads((HERE / "second-receiver.json").read_text())
    selected = [r for r in register["candidates"] if r["channel"] % 1024 == 514]
    rows = {r["id"]: {} for r in selected}
    la = second["archive"]
    lstep = (
        json.loads((HERE.parents[2] / "observations.json").read_text())[
            "channel_step_hz"
        ]
        / 1e6
    )
    for group, folder, files in [("L", ldir, register["scans"]), ("S", sdir, la)]:
        for tag, src in files.items():
            path = folder / src["file"]
            if pipeline.digest(path) != src["sha256"]:
                raise ValueError(f"Checksum mismatch for {path.name}")
            with h5py.File(path) as h:
                d = h["data"]
                start, step, _, _ = pipeline.axis(d)
                for record in selected:
                    key = record["id"]
                    other = second["candidates"][key]
                    bank = other["bank"]
                    if group == "S" and not tag.startswith(bank):
                        continue
                    sgrid = la[bank + "-0029"]
                    centers = {
                        "L": record["frequency_mhz"] - 2 * lstep,
                        "S": sgrid["fch1"]
                        + (other["channel"] // 1024 * 1024 + 512) * sgrid["foff"],
                    }
                    for ref, frequency in centers.items():
                        k = round((frequency - start) / step)
                        arr = d[:, 0, k - 21 : k + 22]
                        if arr.shape[1] != 43:
                            raise ValueError("Center outside data")
                        measurements = [
                            measurement(arr[:, i : i + 33], 16) for i in range(11)
                        ]
                        rows[key].setdefault(
                            group + "_receiver_at_" + ref + "_center", {}
                        )[tag] = dict(
                            frequency_mhz=frequency,
                            measured_bin=k,
                            nearest_bin_error_hz=(start + k * step - frequency) * 1e6,
                            nearest=measurements[5],
                            profile_offset_hz=[
                                (start + (k + i) * step - frequency) * 1e6
                                for i in range(-5, 6)
                            ],
                            profile_median_contrast=[
                                m["median_robust_contrast"] for m in measurements
                            ],
                            any_persistent_within_one_bin=any(
                                m["persistent_excess"] for m in measurements[4:7]
                            ),
                        )
    output.write_text(json.dumps(rows, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
