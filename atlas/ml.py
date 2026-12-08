"""Optional PyTorch training, calibration and scoring for Atlas work units."""

import json
import math
import tempfile
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from . import pipeline
from .ml_models import PATCH_SHAPE, new_model, score_model

FORMAT = "atlas-logpatch-1"
CHECKPOINT = 1


def configure_device(name, budget):
    if name == "auto":
        name = "cuda" if torch.cuda.is_available() else "cpu"
    if name == "cuda" and not torch.cuda.is_available():
        raise ValueError("CUDA is unavailable in this PyTorch installation.")
    torch.set_num_threads(budget.threads)
    return torch.device(name)


def data_patches(power, stride):
    """Keep only patches with full frequency context and valid channels."""
    height, width = PATCH_SHAPE
    usable, relative = pipeline.normalize(power)
    if relative.shape[0] < height or relative.shape[1] < width:
        return np.empty((0, height, width), dtype=np.float32), np.empty(0, dtype=int)
    time = np.stack([block.mean(axis=0) for block in np.array_split(relative, height)], axis=0)
    boxes = np.lib.stride_tricks.sliding_window_view(time, width, axis=1).transpose(1, 0, 2)
    valid = np.lib.stride_tricks.sliding_window_view(usable, width).all(axis=1)
    starts = np.arange(0, len(boxes), stride)
    starts = starts[valid[starts]]
    patches = np.clip(boxes[starts] * 20.0, -8, 8).astype(np.float32)
    return patches, starts + width // 2


def manifest_units(queue):
    manifest = pipeline.read_json(queue / "manifest.json")
    if manifest["schema"] != pipeline.SCHEMA:
        raise ValueError("Unsupported Atlas queue schema.")
    for item in manifest["units"]:
        path = queue / "units" / f'{item["id"]}.npz'
        if pipeline.digest(path) != item["sha256"]:
            raise ValueError(f"Package checksum mismatch: {path.name}")
        yield path


def package(path, role):
    with np.load(path, allow_pickle=False) as data:
        meta = json.loads(str(data["metadata"].item()))
        power = data[role]
    if meta["schema"] != pipeline.SCHEMA or power.ndim != 2 or power.shape[1] != meta["channels"]:
        raise ValueError(f"Invalid Atlas package: {path.name}")
    return power, meta


def save_npz(output, **fields):
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            np.savez_compressed(stream, **fields)
            stream.close()
            temp.replace(output)
        finally:
            temp.unlink(missing_ok=True)


def extract_background(queue, output, split, stride):
    """Use disjoint frequency packages from the off-target observation."""
    all_patches, groups = [], []
    for index, path in enumerate(manifest_units(queue)):
        held_out = index % 5 == 4
        if held_out != (split == "validation"):
            continue
        power, _ = package(path, "off")
        patches, _ = data_patches(power, stride)
        if len(patches):
            all_patches.append(patches)
            groups.extend([path.stem] * len(patches))
    if not all_patches:
        raise ValueError(f"No usable off-target patches for split {split}.")
    save_npz(output, x=np.concatenate(all_patches), format=FORMAT, group=np.asarray(groups))


def read_examples(path, kind):
    with np.load(path, allow_pickle=False) as data:
        if str(data["format"].item()) != FORMAT:
            raise ValueError(f"Expected {FORMAT} patches in {path}.")
        examples = data["x"].astype(np.float32)
        groups = data["group"]
        labels = data["y"] if kind == "rfi" else None
    if (examples.ndim != 3 or tuple(examples.shape[1:]) != PATCH_SHAPE
            or len(examples) < 16 or not np.isfinite(examples).all()
            or np.max(np.abs(examples)) > 8.001
            or groups.dtype.kind not in "US" or groups.shape != (len(examples),) or np.any(groups == "")):
        raise ValueError("Expected finite clipped patches and one non-empty split group per patch.")
    if labels is not None and (labels.shape != (len(examples),) or set(labels.tolist()) != {0, 1}):
        raise ValueError("RFI training and calibration each require non-RFI (0) and RFI (1) examples.")
    tensor = torch.from_numpy(examples[:, None])
    return tensor, torch.from_numpy(labels.astype(np.float32)) if labels is not None else None, set(groups.tolist())


def scores(model, kind, patches, device, budget):
    model.eval()
    values = []
    with torch.inference_mode():
        for chunk in patches.split(budget.batch_size):
            with budget.batch():
                values.append(score_model(model, kind, chunk.to(device)).cpu().numpy())
    return np.concatenate(values)


def train(kind, source, validation, output, device_name, epochs, provenance, budget):
    if source.resolve() == validation.resolve() or pipeline.digest(source) == pipeline.digest(validation):
        raise ValueError("Use separate training and calibration datasets.")
    device = configure_device(device_name, budget)
    torch.manual_seed(42)
    x, y, training_groups = read_examples(source, kind)
    xv, yv, validation_groups = read_examples(validation, kind)
    if training_groups & validation_groups:
        raise ValueError("Training and calibration overlap in their declared groups.")
    model = new_model(kind).to(device)
    loader = DataLoader(TensorDataset(x, y if y is not None else torch.zeros(len(x))),
                        batch_size=budget.batch_size, shuffle=True)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.001)
    loss_rfi = nn.BCEWithLogitsLoss()
    loss_reconstruction = nn.SmoothL1Loss()
    for _ in range(epochs):
        for inputs, labels in loader:
            with budget.batch():
                inputs, labels = inputs.to(device), labels.to(device)
                optimizer.zero_grad(set_to_none=True)
                if kind == "rfi":
                    loss = loss_rfi(model(inputs), labels)
                else:
                    masked = inputs * (torch.rand_like(inputs) >= 0.08)
                    loss = loss_reconstruction(model(masked), inputs)
                loss.backward()
                optimizer.step()
                if device.type == "cuda" and budget.duty_percent < 100:
                    torch.cuda.synchronize(device)

    calibrated = scores(model, kind, xv, device, budget)
    negatives = calibrated[yv.numpy() == 0] if kind == "rfi" else calibrated
    cutoff = float(np.quantile(negatives, 0.99))
    stats = {"kind": kind, "threshold": cutoff, "training_examples": len(x),
             "calibration_examples": len(xv), "calibration_background_flag_rate": float(np.mean(negatives > cutoff))}
    if kind == "rfi":
        stats["calibration_rfi_recall"] = float(np.mean(calibrated[yv.numpy() == 1] > cutoff))
    output.parent.mkdir(parents=True, exist_ok=True)
    checkpoint = {"schema": CHECKPOINT, "format": FORMAT, "kind": kind, "provenance": provenance,
                  "train_sha256": pipeline.digest(source), "calibration_sha256": pipeline.digest(validation),
                  **stats, "weights": {key: value.cpu() for key, value in model.state_dict().items()}}
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            torch.save(checkpoint, stream)
            stream.close()
            temp.replace(output)
        finally:
            temp.unlink(missing_ok=True)
    return stats


def load_checkpoint(path, kind, device):
    checkpoint = torch.load(path, map_location="cpu", weights_only=True)
    if (checkpoint["schema"], checkpoint["format"], checkpoint["kind"]) != (CHECKPOINT, FORMAT, kind):
        raise ValueError(f"Checkpoint {path.name} is incompatible with {kind} scoring.")
    model = new_model(kind)
    model.load_state_dict(checkpoint["weights"], strict=True)
    cutoff = float(checkpoint["threshold"])
    if not math.isfinite(cutoff) or cutoff < 0 or (kind == "rfi" and cutoff > 1):
        raise ValueError("Invalid checkpoint threshold.")
    return model.to(device), {"sha256": pipeline.digest(path), "threshold": cutoff,
                              "provenance": checkpoint["provenance"]}


def infer(source, output, checkpoints, device_name, stride, budget):
    device = configure_device(device_name, budget)
    loaded = {kind: load_checkpoint(path, kind, device) for kind, path in checkpoints.items()}
    files = manifest_units(source) if source.is_dir() else [source]
    units = []
    for path in files:
        power, meta = package(path, "on")
        patches, centers = data_patches(power, stride)
        flagged = []
        if len(centers):
            tensor = torch.from_numpy(patches[:, None])
            values = {kind: scores(model, kind, tensor, device, budget) for kind, (model, _) in loaded.items()}
            for i, channel in enumerate(centers):
                estimates = {kind: float(raw[i]) for kind, raw in values.items()}
                flags = {kind: value > loaded[kind][1]["threshold"] for kind, value in estimates.items()}
                if any(flags.values()):
                    operational_rfi = flags.get("rfi", False) and loaded["rfi"][1]["provenance"] == "observational"
                    flagged.append({"channel": int(meta["start_channel"] + channel),
                                    "frequency_mhz": float(meta["first_mhz"] + channel * meta["step_mhz"]),
                                    "scores": estimates, "flags": flags,
                                    "triage": "rfi_flagged" if operational_rfi else "retain_for_review"})
        units.append({"unit": path.stem, "tested_centers": len(centers), "flags": flagged})
    report = {"schema": 1, "format": FORMAT, "device": str(device), "stride": stride, "compute_budget": vars(budget),
              "checkpoints": {kind: props for kind, (_, props) in loaded.items()}, "units": units}
    pipeline.write_json(output, report)
    return report
