"""Reproduce the CPU-trained companion models for three distinct OFF observations."""

import argparse
from pathlib import Path

import numpy as np

from . import ml, pipeline
from .compute import ComputeBudget


def patches_from_observation(path):
    import h5py
    import hdf5plugin  # Registers compression filters for the public data.

    blocks, groups = [], []
    checksum = pipeline.digest(path)
    with h5py.File(path) as observation:
        data = observation["data"]
        pipeline.axis(data)
        for start in range(0, data.shape[2], 2048):
            patches, _ = ml.data_patches(data[:, 0, start:start + 2048], stride=48)
            if len(patches):
                blocks.append(patches)
                groups.extend([f"{checksum}:{start}"] * len(patches))
    if not blocks:
        raise ValueError(f"No valid background patches in {path.name}.")
    return np.concatenate(blocks), np.asarray(groups), checksum


def inject(patches, seed):
    """Add simulated drifting or broad intermittent interference to measured backgrounds."""
    rng = np.random.default_rng(seed)
    n, rows, width = patches.shape
    time = np.linspace(-1, 1, rows)[None, :]
    channel = np.arange(width)[None, None, :]
    center = rng.uniform(10, width - 10, (n, 1))
    drift = rng.uniform(2, 9, (n, 1)) * rng.choice((-1, 1), (n, 1))
    broad = rng.random((n, 1, 1)) < .35
    dispersion = np.where(broad, rng.uniform(2, 5, (n, 1, 1)), rng.uniform(.65, 1.65, (n, 1, 1)))
    track = center + drift * time
    burst = (np.sin(time * rng.uniform(2, 5, (n, 1)) + rng.uniform(0, 6, (n, 1))) ** 2)
    envelope = np.where(broad, burst[:, :, None], 0.65 + 0.35 * burst[:, :, None])
    signal = np.exp(-0.5 * ((channel - track[:, :, None]) / dispersion) ** 2)
    amplitudes = rng.uniform(1.3, 5.2, (n, 1, 1))
    return np.clip(patches + amplitudes * signal * envelope, -8, 8).astype(np.float32)


def local_train(train_scan, calibration_scan, evaluation_scan, output, epochs, budget):
    import torch

    sources = (train_scan, calibration_scan, evaluation_scan)
    checksums = [pipeline.digest(source) for source in sources]
    if len(set(checksums)) != 3:
        raise ValueError("Training, calibration and evaluation require three distinct observation files.")
    sets = [patches_from_observation(path) for path in sources]
    for name, (patches, groups, _), seed in zip(("train", "calibration"), sets, (2027, 2031)):
        ml.save_npz(output / f"background-{name}.npz", x=patches, group=groups, format=ml.FORMAT)
        ml.save_npz(output / f"rfi-{name}.npz", x=np.concatenate((patches, inject(patches, seed))),
                    y=np.repeat((0, 1), len(patches)), group=np.tile(groups, 2), format=ml.FORMAT)
    patches, _, _ = sets[2]
    evaluation = torch.from_numpy(np.concatenate((patches, inject(patches, 2099)))[:, None])
    models = {}
    for kind, prefix, provenance in (("anomaly", "background", "observational"), ("rfi", "rfi", "synthetic")):
        print(f"Training {kind} on CPU", flush=True)
        checkpoint = output / f"atlas-{kind}.pt"
        stats = ml.train(kind, output / f"{prefix}-train.npz", output / f"{prefix}-calibration.npz",
                         checkpoint, "cpu", epochs, provenance, budget)
        model, metadata = ml.load_checkpoint(checkpoint, kind, torch.device("cpu"))
        baseline, injected = np.split(ml.scores(model, kind, evaluation, torch.device("cpu"), budget), 2)
        models[kind] = {
            "checkpoint": checkpoint.name,
            **metadata,
            **stats,
            "evaluation_background_examples": len(baseline),
            "evaluation_injected_examples": len(injected),
            "evaluation_background_flag_rate": float(np.mean(baseline > stats["threshold"])),
            "evaluation_injected_recall": float(np.mean(injected > stats["threshold"])),
        }
        print(f"{kind}: {models[kind]['evaluation_injected_recall']:.1%} injection recall", flush=True)
    report = {
        "schema": 1, "device": "cpu", "compute_budget": vars(budget), "epochs": epochs,
        "observations": {role: {"file": path.name, "sha256": checksum}
                         for role, path, checksum in zip(("train", "calibration", "evaluation"), sources, checksums)},
        "models": models,
        "limits": "Unmodified backgrounds are unlabeled; recall applies only to injected signals."
    }
    pipeline.write_json(output / "training-report.json", report)
    return report


def main():
    from .__main__ import duty_percent, positive

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", type=Path, required=True)
    parser.add_argument("--calibration", type=Path, required=True)
    parser.add_argument("--evaluation", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--epochs", type=positive, default=8)
    parser.add_argument("--threads", type=positive, default=2)
    parser.add_argument("--batch-size", type=positive, default=32)
    parser.add_argument("--duty", type=duty_percent, default=50)
    args = parser.parse_args()
    local_train(args.train, args.calibration, args.evaluation, args.output, args.epochs,
                ComputeBudget(args.threads, args.batch_size, args.duty))
    print(args.output / "training-report.json")


if __name__ == "__main__":
    main()
