"""Cross-check each measured frequency window with the published turboSETI implementation."""

import argparse
import importlib.metadata
import json
import logging
from pathlib import Path
import tempfile

import h5py
import numpy as np
from turbo_seti.find_doppler.find_doppler import FindDoppler
from archive_windows import fetch_cube
from lines import file_digest

HERE = Path(__file__).parent


def search_scan(path, power, src, header, frequency):
    cropped = power[:, 256:4352]  # 4096 channels around the registered frequency
    with h5py.File(path, "w") as h:
        h.attrs["CLASS"] = np.bytes_("FILTERBANK")
        h.attrs["VERSION"] = np.bytes_("2.0")
        data = h.create_dataset("data", data=cropped[:, None, :])
        for k, v in header.items():
            data.attrs[k] = v
        data.attrs.update(
            dict(
                nchans=cropped.shape[1],
                nfpc=cropped.shape[1],
                fch1=frequency - 2048 * src["foff"],
                foff=src["foff"],
                tsamp=src["tsamp"],
                tstart=src["tstart"],
                nbits=32,
                nifs=1,
            )
        )
        for dim, label in zip(data.dims, ("time", "feed_id", "frequency")):
            dim.label = label
    finder = FindDoppler(
        str(path),
        max_drift=4.0,
        min_drift=0.0,
        snr=10.0,
        n_coarse_chan=1,
        out_dir=str(path.parent),
        blank_dc=False,
        log_level_int=logging.WARNING,
    )
    finder.search(n_partitions=1)
    dat = path.with_suffix(".dat")
    hits = []
    lines = dat.read_text().splitlines()
    if not any("Top_Hit" in line for line in lines):
        raise ValueError(f"Incomplete turboSETI output for {path.name}")
    for line in lines:
        if not line.strip() or line.startswith("#"):
            continue
        cols = line.split()
        hits.append(
            dict(
                drift_hz_s=float(cols[1]),
                snr=float(cols[2]),
                uncorrected_mhz=float(cols[3]),
                corrected_mhz=float(cols[4]),
                bin_index=int(cols[5]),
                start_mhz=float(cols[6]),
                end_mhz=float(cols[7]),
            )
        )
    return hits


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--headers",
        type=Path,
        required=True,
        help="Directory holding the six intermediate HDF5 products",
    )
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument(
        "--cube-dir",
        type=Path,
        help="Optional local NPY cache of 4609-bin measured windows",
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--candidate")
    args = parser.parse_args()
    args.scratch.mkdir(parents=True, exist_ok=True)
    r = json.loads((HERE / "lines.json").read_text())
    coarse = json.loads((HERE.parents[1] / "gbt-0013.json").read_text())
    header = {}
    for s, src in coarse["scans"].items():
        with h5py.File(args.headers / src["file"]) as h:
            a = h["data"].attrs
            header[s] = {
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
    results = {}
    control = None
    for key, c in r["candidates"].items():
        if args.candidate and key != args.candidate:
            continue
        if args.cube_dir:
            cube = np.load(args.cube_dir / (key + ".npy"))
        else:
            cube = fetch_cube(r["archive"], c, 2304)
        if file_digest(cube[:, :, 1404:3205]) != c["slice_sha256"]:
            raise ValueError(f"Input checksum mismatch for {key}")
        if (HERE / "fast-lines.json").exists():
            expected = json.loads((HERE / "fast-lines.json").read_text())[key][
                "slice_sha256"
            ]
            if file_digest(cube) != expected:
                raise ValueError(f"Wide input mismatch for {key}")
        rows = {}
        with tempfile.TemporaryDirectory(dir=args.scratch) as out:
            for i, (scan, src) in enumerate(sorted(r["archive"].items())):
                rows[scan] = search_scan(
                    Path(out) / f"ch{c['channel']}-{scan}.h5",
                    cube[i],
                    src,
                    header[scan],
                    c["frequency_mhz"],
                )
            if control is None:
                scan = "0013"
                src = r["archive"][scan]
                example = cube[0].copy()
                rate = 0.25
                offset = 100
                for t, row in enumerate(example):
                    pos = (
                        2304
                        + offset
                        + round(rate * t * src["tsamp"] / (src["foff"] * 1e6))
                    )
                    row[pos] += 20 * np.std(row)
                hits = search_scan(
                    Path(out) / "simulated-check.h5",
                    example,
                    src,
                    header[scan],
                    c["frequency_mhz"],
                )
                expected = c["frequency_mhz"] + offset * src["foff"]
                control = dict(
                    channel=c["channel"],
                    injected_rate_hz_s=rate,
                    injected_initial_mhz=expected,
                    detected=any(
                        abs(h["drift_hz_s"] - rate) < 0.03
                        and abs(h["uncorrected_mhz"] - expected) < 0.00003
                        for h in hits
                    ),
                    hits=hits,
                )
        results[key] = rows
        print("Completed candidate", key, flush=True)
    if not results:
        raise ValueError("No matching candidate ID")
    output = dict(
        versions={
            k: importlib.metadata.version(k)
            for k in ("turbo-seti", "blimpy", "numpy", "h5py")
        },
        max_drift_hz_s=4,
        min_drift_hz_s=0,
        snr=10,
        blank_artificial_crop_center=False,
        crop_channels=4096,
        positive_control=control,
        candidates=results,
    )
    args.output.write_text(json.dumps(output, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
