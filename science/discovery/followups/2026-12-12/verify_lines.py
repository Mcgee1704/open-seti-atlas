"""Reproduce published fine-resolution experiments on local or online archive data."""

import argparse
from contextlib import ExitStack
import json
from pathlib import Path
from urllib.parse import urlparse

import h5py
import hdf5plugin  # noqa: F401 - register archive compression filters
import numpy as np

from archive_windows import fetch_cube
from curvature import scan_curves, challenge_curves
from injections import challenge, fast_challenge
from lines import analyze, fast_search, file_digest
from short_tracks import strongest
from prediction import predict, family_summary

HERE = Path(__file__).parent
FILES = {
    "slow": "lines.json",
    "curvature": "curves.json",
    "fast": "fast-lines.json",
    "bursts": "short-tracks.json",
    "injections": "injections.json",
    "fast-injections": "fast-injections.json",
    "prediction": "prediction.json",
    "sparse": "temporal-subsample.json",
    "sparse-injections": "temporal-subsample.json",
}


def compare(observed, expected):
    if isinstance(expected, dict):
        if observed.keys() != expected.keys():
            raise ValueError("Different result fields")
        for key in expected:
            compare(observed[key], expected[key])
    elif isinstance(expected, list):
        if len(observed) != len(expected):
            raise ValueError("Different number of results")
        for a, b in zip(observed, expected):
            compare(a, b)
    elif isinstance(expected, float):
        np.testing.assert_allclose(observed, expected, rtol=1e-6, atol=1e-6)
    elif observed != expected:
        raise ValueError(f"Expected {expected}, obtained {observed}")


def local_sources(stack, directory, archive):
    datasets = []
    for scan, src in sorted(archive.items()):
        path = directory / Path(urlparse(src["url"]).path).name
        if path.stat().st_size != src["size"]:
            raise ValueError(f"Unexpected file size for {scan}")
        data = stack.enter_context(h5py.File(path))["data"]
        if list(data.shape) != src["shape"] or any(
            float(data.attrs[k]) != src[k] for k in ("tstart", "tsamp", "fch1", "foff")
        ):
            raise ValueError(f"Archive header mismatch in scan {scan}")
        datasets.append(data)
    return datasets


def local_cube(datasets, record, half):
    power = []
    for data in datasets:
        freq = record["frequency_mhz"]
        center = int(round((freq - data.attrs["fch1"]) / data.attrs["foff"]))
        power.append(data[record["rows"], 0, center - half : center + half + 1])
    return np.array(power)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--directory", type=Path)
    source.add_argument(
        "--archive",
        action="store_true",
        help="Read only the required Berkeley byte ranges",
    )
    parser.add_argument(
        "--candidate",
        help="One stable candidate ID (default: all IDs in the selected experiment)",
    )
    parser.add_argument(
        "--cache",
        type=Path,
        help="Reuse checksum-verified wide NPY windows from a local directory",
    )
    parser.add_argument("--experiment", choices=FILES, default="slow")
    args = parser.parse_args()
    report = json.loads((HERE / "lines.json").read_text())
    archive = report["archive"]
    scans = sorted(archive)
    expected = json.loads((HERE / FILES[args.experiment]).read_text())
    options = expected
    if args.experiment in ("slow", "prediction"):
        expected = options["candidates"]
    if args.experiment.startswith("sparse"):
        expected = options[
            "unmodified" if args.experiment == "sparse" else "injections"
        ]
    curves = {"target": [], "swapped": []}
    if args.candidate and args.candidate not in expected:
        parser.error("This ID is outside the selected experiment")
    selected = [args.candidate] if args.candidate else expected.keys()
    wide = args.experiment in ("fast", "fast-injections")
    half = 2304 if wide or args.cache else 900
    if args.cache:
        args.cache.mkdir(parents=True, exist_ok=True)
    wide_rows = (
        json.loads((HERE / "fast-lines.json").read_text()) if half == 2304 else {}
    )
    epoch = report["frequency_epoch_mjd"]
    dt = archive[scans[0]]["tsamp"]
    df = archive[scans[0]]["foff"] * 1e6
    with ExitStack() as stack:
        datasets = (
            local_sources(stack, args.directory, archive) if args.directory else None
        )
        for key in selected:
            record = report["candidates"][key]
            cached = args.cache / (key + ".npy") if args.cache else None
            if cached and cached.exists():
                power = np.load(cached, allow_pickle=False)
            elif datasets:
                power = local_cube(datasets, record, half)
            else:
                power = fetch_cube(archive, record, half)
            digest = (
                wide_rows[key]["slice_sha256"]
                if half == 2304
                else record["slice_sha256"]
            )
            if file_digest(power) != digest:
                raise ValueError(f"Spectral-window checksum mismatch for {key}")
            if cached and not cached.exists():
                from tempfile import NamedTemporaryFile

                with NamedTemporaryFile(dir=args.cache, delete=False) as out:
                    np.save(out, power)
                    temp = Path(out.name)
                temp.replace(cached)
            if half == 2304 and not wide:
                power = power[:, :, 1404:3205]
                if file_digest(power) != record["slice_sha256"]:
                    raise ValueError(f"Narrow-window checksum mismatch for {key}")
            rows = np.array(record["rows"])
            if args.experiment.startswith("sparse"):
                which = np.isin(rows, options["rows"])
                rows, power = rows[which], power[:, which]
                if list(rows) != options["rows"]:
                    raise ValueError("Missing subsample rows")
            seconds = np.array(
                [
                    (archive[s]["tstart"] - epoch) * 86400 + (rows + 0.5) * dt
                    for s in scans
                ]
            )
            target = expected[key]
            if args.experiment in ("slow", "sparse"):
                actual = analyze(power, seconds, df)
                target = {k: target[k] for k in actual}
            elif args.experiment == "curvature":
                actual = scan_curves(power, seconds, df)
                if "injection" in target:
                    actual["injection"] = challenge_curves(
                        power, seconds, df, dt, record["channel"]
                    )
            elif args.experiment == "fast":
                actual = fast_search(power, seconds, df, dt)
                target = {k: target[k] for k in actual}
            elif args.experiment == "bursts":
                actual = {s: strongest(c, rows, df, dt) for s, c in zip(scans, power)}
            elif args.experiment == "prediction":
                actual, curves_here = predict(power, seconds, df)
                for role in curves:
                    curves[role].append(curves_here[role])
            elif args.experiment in ("injections", "sparse-injections"):
                actual = challenge(power, seconds, df, dt, record["channel"])
            else:
                actual = fast_challenge(power, seconds, df, dt, record["channel"])
            compare(actual, target)
            print(key, args.experiment, "verified", flush=True)

    if args.experiment == "prediction" and not args.candidate:
        for role in curves:
            compare(family_summary(curves[role]), options["family"][role])


if __name__ == "__main__":
    main()
