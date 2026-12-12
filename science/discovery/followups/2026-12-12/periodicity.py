"""Predict sinusoidal intensity modulation in a later pointing at a frozen period and phase."""

import json
import sys
from pathlib import Path

import h5py
import hdf5plugin  # noqa: F401 - register archive compression filters
import numpy as np
from atlas import pipeline

HERE = Path(__file__).parent
NEIGHBORS = np.r_[np.arange(-16, -2), np.arange(3, 17)]
AMPLITUDES = (0.005, 0.01, 0.02, 0.04, 0.08)


def input_data(directory, register):
    channels = np.array([v["channel"] for v in register["candidates"]])
    target, background, times = [], [], []
    for scan, src in sorted(register["scans"].items()):
        path = directory / src["file"]
        if pipeline.digest(path) != src["sha256"]:
            raise ValueError(f"Input checksum mismatch for {scan}")
        with h5py.File(path) as h:
            data = h["data"]
            power = data[:, 0, :]
            values = power[:, channels]
            neighbors = power[:, channels[:, None] + NEIGHBORS]
            if (
                not np.all(np.isfinite(values))
                or not np.all(np.isfinite(neighbors))
                or np.min(values) <= 0
                or np.min(neighbors) <= 0
            ):
                raise ValueError("Nonpositive or nonfinite spectral measurement")
            target.append(values.astype("f8"))
            background.append(
                np.exp(np.median(np.log(neighbors.astype("f8")), axis=-1))
            )
            first = register["scans"]["0013"]["mjd"]
            times.append(
                (float(data.attrs["tstart"]) - first) * 86400
                + (np.arange(len(power)) + 0.5) * float(data.attrs["tsamp"])
            )
    return np.array(target), np.array(background), np.array(times)


def make_basis(times, rates):
    designs = []
    grams = []
    for scan in times:
        angles = 2 * np.pi * rates[:, None] * scan
        h = np.stack([np.cos(angles), np.sin(angles)], axis=1)
        h -= h.mean(axis=-1, keepdims=True)
        designs.append(h)
        grams.append(h @ np.swapaxes(h, 1, 2))
    return np.array(designs), np.array(grams)


def evaluate(power, background, design, gram, rates):
    series = np.log(power / background)
    series -= np.median(series, axis=1, keepdims=True)
    series = np.clip(
        series
        / np.maximum(0.002, 1.4826 * np.median(np.abs(series), axis=1, keepdims=True)),
        -8,
        8,
    )
    nscan, nfreq, _, ntime = design.shape
    # Vectorize scalar products over frequencies and candidate channels.
    projected = np.stack(
        [
            (design[s].reshape(-1, ntime) @ series[s]).reshape(nfreq, 2, -1)
            for s in range(nscan)
        ]
    )
    inv = np.linalg.inv(gram)
    free_phase = np.sqrt(
        np.maximum(0, np.einsum("sfkc,sfkl,sflc->sfc", projected, inv, projected))
    )
    result = []
    for role in (0, 1):
        train = (role, role + 2)
        b = np.linalg.inv(gram[train[0]] + gram[train[1]]) @ (
            projected[train[0]] + projected[train[1]]
        )
        numerator = np.einsum("fkc,sfkc->sfc", b, projected)
        norm = np.sqrt(np.maximum(1e-20, np.einsum("fkc,sfkl,flc->sfc", b, gram, b)))
        in_phase = numerator / norm
        weak = np.minimum(in_phase[role], in_phase[role + 2])
        refs = np.maximum(free_phase[1 - role], free_phase[3 - role])
        merit = weak - refs
        ix = np.argmax(merit, axis=0)
        rows = []
        for c, i in enumerate(ix):
            test = in_phase[4 + role, i, c]
            off = free_phase[5 - role, i, c]
            rows.append(
                dict(
                    frequency_hz=float(rates[i]),
                    period_s=float(1 / rates[i]),
                    phase_rad=float(np.arctan2(b[i, 1, c], b[i, 0, c])),
                    train_target_min=float(weak[i, c]),
                    train_reference_max=float(refs[i, c]),
                    validation_target=float(test),
                    validation_reference=float(off),
                    passed=bool(
                        weak[i, c] >= 4 and refs[i, c] <= 3 and test >= 4 and off <= 3
                    ),
                )
            )
        result.append(rows)
    return result


def main():
    directory, destination = map(Path, sys.argv[1:])
    register = json.loads((HERE.parents[1] / "gbt-0013.json").read_text())
    power, baseline, times = input_data(directory, register)
    freq_step = 1 / (4 * (times.max() - times.min()))
    rates = np.arange(1 / 75, 1 / 3 + 1e-12, freq_step)
    design, gram = make_basis(times, rates)
    forward, reverse = evaluate(power, baseline, design, gram, rates)
    ids = [v["id"] for v in register["candidates"]]
    records = {k: dict(target=x, swapped=y) for k, x, y in zip(ids, forward, reverse)}
    rng = np.random.default_rng(20261212)
    truth = 1 / np.exp(rng.uniform(np.log(5), np.log(65), len(ids)))
    phase = rng.uniform(-np.pi, np.pi, len(ids))
    waveform = (1 + np.cos(2 * np.pi * times[:, :, None] * truth + phase)) / 2
    checks = {}
    for amplitude in AMPLITUDES:
        changed = power.copy()
        changed[::2] += amplitude * baseline[::2] * waveform[::2]
        measurements, _ = evaluate(changed, baseline, design, gram, rates)
        checks[str(amplitude)] = [
            bool(r["passed"] and abs(r["frequency_hz"] - f) <= 2 * freq_step)
            for r, f in zip(measurements, truth)
        ]
    all_scans, _ = evaluate(
        power + 0.08 * baseline * waveform, baseline, design, gram, rates
    )
    leaked = sum(
        bool(r["passed"] and abs(r["frequency_hz"] - f) <= 2 * freq_step)
        for r, f in zip(all_scans, truth)
    )
    out = dict(
        frequency_start_hz=float(rates[0]),
        frequency_end_hz=float(rates[-1]),
        step_hz=float(freq_step),
        trial_frequencies=len(rates),
        candidates=records,
        simulation=dict(
            ids=ids,
            frequencies_hz=truth.tolist(),
            phases_rad=phase.tolist(),
            recovered_by_amplitude=checks,
            all_pointings_recovered=leaked,
        ),
    )
    destination.write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
