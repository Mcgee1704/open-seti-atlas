"""Find injected tracks on the same twelve backgrounds with turboSETI's per-scan hits."""

import argparse
import json
from pathlib import Path
import tempfile
import h5py
import numpy as np

from archive_windows import fetch_cube
from injections import inject
from lines import file_digest
from turbo_baseline import search_scan

HERE = Path(__file__).parent


def matches(hit, initial_mhz, rate, span_s, df_hz):
    error_hz = (hit["uncorrected_mhz"] - initial_mhz) * 1e6
    end_error = error_hz + (hit["drift_hz_s"] - rate) * span_s
    return bool(max(abs(error_hz), abs(end_error)) <= 2 * abs(df_hz))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--headers", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--cube-dir", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.scratch.mkdir(parents=True, exist_ok=True)
    read = lambda name: json.loads((HERE / name).read_text())
    report = read("lines.json")
    wide = read("fast-lines.json")
    base = read("turboseti.json")["candidates"]
    trials = read("injections.json")
    coarse = json.loads((HERE.parents[1] / "gbt-0013.json").read_text())
    archive = report["archive"]
    scans = sorted(archive)
    out = {}
    for key, test in trials.items():
        record = report["candidates"][key]
        cube = (
            np.load(args.cube_dir / (key + ".npy"))
            if args.cube_dir
            else fetch_cube(archive, record, 2304)
        )
        assert file_digest(cube) == wide[key]["slice_sha256"]
        narrow = cube[:, :, 1404:3205]
        df = archive[scans[0]]["foff"] * 1e6
        dt = archive[scans[0]]["tsamp"]
        seconds = np.array(
            [
                (archive[s]["tstart"] - report["frequency_epoch_mjd"]) * 86400
                + (np.arange(cube.shape[1]) + 0.5) * dt
                for s in scans
            ]
        )
        out[key] = []
        with tempfile.TemporaryDirectory(dir=args.scratch) as dest:
            for n, trial in enumerate(test["trials"]):
                rate, offset, amp = (
                    trial[k] for k in ("rate_hz_s", "offset_bin", "amplitude")
                )
                synthetic = inject(narrow, seconds, df, dt, rate, offset, amp)
                counts = []
                for i, s in enumerate(scans):
                    src = archive[s]
                    if i % 2 == 0:
                        power = cube[i].copy()
                        power[:, 1404:3205] = synthetic[i]
                        with h5py.File(args.headers / coarse["scans"][s]["file"]) as h:
                            a = h["data"].attrs
                            header = {
                                k: a[k]
                                for k in (
                                    "source_name",
                                    "src_raj",
                                    "src_dej",
                                    "telescope_id",
                                    "machine_id",
                                    "data_type",
                                    "ibeam",
                                    "nbeams",
                                )
                            }
                        hits = search_scan(
                            Path(dest) / f"trial-{n}-{s}.h5",
                            power,
                            src,
                            header,
                            record["frequency_mhz"],
                        )
                    else:
                        hits = base[key][s]
                    initial = (
                        record["frequency_mhz"]
                        + (offset * df + rate * seconds[i, 0]) * 1e-6
                    )
                    counts.append(
                        sum(
                            matches(
                                h, initial, rate, seconds[i, -1] - seconds[i, 0], df
                            )
                            for h in hits
                        )
                    )
                out[key].append(
                    dict(
                        rate_hz_s=rate,
                        amplitude=amp,
                        matched_hits_by_scan=counts,
                        recovered=all(counts[::2]) and not any(counts[1::2]),
                    )
                )
        print("Completed challenge", key, flush=True)
    args.output.write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
