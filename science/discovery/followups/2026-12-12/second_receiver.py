"""Reobserve the registered frequency hypotheses in the later S-band receiver cadence."""

from pathlib import Path
import json
import sys

import h5py
import hdf5plugin  # noqa: F401 - register archive compression filters
import numpy as np
from atlas import pipeline
from patches import load_model, local_bounds, ranks, injected

HERE = Path(__file__).parent
NEIGHBORS = np.r_[np.arange(-16, -2), np.arange(3, 17)]
HALF = 12
RATES = np.arange(-40, 41) / 10
OFFSETS = np.arange(-4, 5) / 8
AMPLITUDES = (0.02, 0.04, 0.08, 0.16, 0.32)


def local_contrast(power, center):
    block = power[:, center - HALF - 16 : center + HALF + 17].astype("f8")
    if not np.all(np.isfinite(block)) or np.any(block <= 0):
        raise ValueError("Invalid input within S-band measurement window")
    logged = np.log(block)
    positions = np.arange(16, 16 + 2 * HALF + 1)
    neighbors = logged[:, positions[:, None] + NEIGHBORS]
    med = np.median(neighbors, axis=-1)
    mad = np.median(abs(neighbors - med[:, :, None]), axis=-1)
    return (logged[:, positions] - med) / np.maximum(0.002, 1.4826 * mad)


def test_paths(contrast, seconds, frequency, fch1, step, center):
    best = [None, None]
    counts = [0, 0]
    for rate in RATES:
        hz = rate * seconds[:, :, None] + OFFSETS * abs(step) * 1e6
        channel = (
            np.rint((frequency - fch1 + hz * 1e-6) / step).astype(int) - center + HALF
        )
        if channel.min() < 0 or channel.max() >= contrast.shape[-1]:
            raise ValueError("Drift leaves the loaded slice")
        track = np.take_along_axis(contrast, channel, axis=2)
        fractions = (track >= 6).mean(axis=1)
        medians = np.median(track, axis=1)
        for role in (0, 1):
            weak = fractions[role::2].min(axis=0)
            ref = fractions[1 - role :: 2].max(axis=0)
            passes = (weak >= 0.60) & (ref < 0.60)
            counts[role] += int(passes.sum())
            for k, offset in enumerate(OFFSETS):
                key = (
                    bool(passes[k]),
                    float(weak[k] - ref[k]),
                    float(medians[role::2, k].min() - medians[1 - role :: 2, k].max()),
                )
                if best[role] is None or key > best[role][0]:
                    best[role] = (
                        key,
                        dict(
                            rate_hz_s=float(rate),
                            offset_coarse_bins=float(offset),
                            fraction_by_scan=fractions[:, k].tolist(),
                            median_by_scan=medians[:, k].tolist(),
                        ),
                    )
    return {
        r: dict(passing_templates=counts[i], best=best[i][1])
        for i, r in enumerate(("target", "swapped"))
    }


def main():
    directory, model_file, destination = map(Path, sys.argv[1:])
    register = json.loads((HERE.parents[1] / "gbt-0013.json").read_text())
    lines = json.loads((HERE / "lines.json").read_text())
    epoch = lines["frequency_epoch_mjd"]
    model = load_model(model_file, register)
    output = dict(archive={}, candidates={})
    for bank in ("blc25", "blc26"):
        files = sorted(
            p
            for p in directory.glob(f"{bank}_*.rawspec.0002.h5")
            if 29 <= int(p.name.split(".rawspec")[0][-4:]) <= 34
        )
        scans = [p.name.split(".rawspec")[0][-4:] for p in files]
        if scans != [f"{i:04}" for i in range(29, 35)]:
            raise ValueError(f"Incomplete S-band cadence for {bank}")
        data = []
        seconds = []
        for scan, path in zip(scans, files):
            with h5py.File(path) as h:
                d = h["data"]
                power = d[:, 0, :]
                first, step, dt, mjd = pipeline.axis(d)
                if data and (first, step, dt, power.shape) != (
                    fch1,
                    foff,
                    tsamp,
                    data[0].shape,
                ):
                    raise ValueError("Mismatch in receiver axis")
                fch1, foff, tsamp = first, step, dt
                expected_off = int(scan) % 2 == 0
                if ("_OFF_" in path.name) != expected_off:
                    raise ValueError("Unexpected pointing order")
                info = dict(
                    file=path.name,
                    url="https://bldata.berkeley.edu/ATLAS/GB_ATLAS/" + path.name,
                    sha256=pipeline.digest(path),
                    mjd=mjd,
                    role="OFF" if expected_off else "ON",
                    fch1=first,
                    foff=step,
                    tsamp=dt,
                    shape=list(d.shape),
                )
                data.append(power)
                seconds.append(
                    (mjd - epoch) * 86400 + (np.arange(len(power)) + 0.5) * dt
                )
                output["archive"][f"{bank}-{scan}"] = info
        for c in register["candidates"]:
            freq = c["frequency_mhz"]
            center = round((freq - fch1) / foff)
            if not 0 <= center < data[0].shape[1]:
                continue
            if c["id"] in output["candidates"]:
                raise ValueError("Ambiguous receiver bank")
            cube = np.stack([local_contrast(power, center) for power in data])
            paths = test_paths(cube, np.array(seconds), freq, fch1, foff, center)
            lo, hi = local_bounds(center)
            scores = {
                s: ranks(power[:, lo:hi], lo, center, model)
                for s, power in zip(scans, data)
            }
            simulation = {}
            base = data[-1][:, lo:hi]
            for a in AMPLITUDES:
                altered = injected(base, center - lo, c["channel"], a)
                simulation[str(a)] = ranks(altered, lo, center, model)
            output["candidates"][c["id"]] = dict(
                bank=bank,
                channel=center,
                actual_mhz=fch1 + center * foff,
                nearest_bin_error_hz=(fch1 + center * foff - freq) * 1e6,
                nearest_bin_fraction_by_scan=(cube[:, :, HALF] >= 6)
                .mean(axis=1)
                .tolist(),
                **paths,
                model_scores=scores,
                reference_injections=simulation,
            )
    if set(output["candidates"]) != {c["id"] for c in register["candidates"]}:
        raise ValueError("Missing candidate coverage")
    destination.write_text(json.dumps(output, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
