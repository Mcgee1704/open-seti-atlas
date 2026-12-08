"""Create paired filterbank work units and score them independently."""

import hashlib
import json
import math
import os
import shutil
import tempfile
from pathlib import Path
from urllib.request import urlopen

import numpy as np

from . import neural

SCHEMA = 1
MODEL = "reference-pca-1"
PRODUCTS = (
    "blc21_guppi_61027_17226_DIAG_3I_ATLAS_0013.rawspec.0002.h5",
    "blc21_guppi_61027_17543_DIAG_3I_ATLAS_OFF_0014.rawspec.0002.h5",
)
URLS = tuple("https://bldata.berkeley.edu/ATLAS/GB_ATLAS/" + name for name in PRODUCTS)
PILOT_SHA256 = (
    "04d52bdca1b6870f25af01531bd0ec96cbef65196bf6711da3a42bbcc637eec5",
    "cf5969af38d6842c5f20ffbd6e73b41b5acd34c4a80e46ce58933249b3aef7bf",
)
TILE = 32


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
    try:
        temp.write_text(json.dumps(value, allow_nan=False, separators=(",", ":")) + "\n", encoding="utf-8")
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def fetch(directory, report):
    return fetch_products(directory, tuple(zip(PRODUCTS, URLS, PILOT_SHA256)), report)


def fetch_products(directory, products, report):
    directory.mkdir(parents=True, exist_ok=True)
    for name, url, expected in products:
        path = directory / name
        if path.exists():
            if digest(path) != expected:
                raise ValueError(f"Cached observation checksum mismatch: {path}")
            report(f"Available: {name}")
            continue
        report(f"Downloading: {name}")
        with tempfile.NamedTemporaryFile(dir=directory, suffix=".part", delete=False) as stream:
            temp = Path(stream.name)
            try:
                with urlopen(url, timeout=45) as response:
                    shutil.copyfileobj(response, stream)
                stream.close()
                if digest(temp) != expected:
                    raise ValueError(f"Downloaded observation checksum mismatch: {name}")
                temp.replace(path)
            finally:
                temp.unlink(missing_ok=True)
    return tuple(directory / name for name, _, _ in products)


def axis(data):
    if data.ndim != 3 or data.shape[0] < 16 or data.shape[1] != 1 or data.shape[2] < 128:
        raise ValueError("Expected HDF5 data with at least 16 time samples, one feed and 128 channels.")
    first, step, cadence, mjd = (float(data.attrs[key]) for key in ("fch1", "foff", "tsamp", "tstart"))
    if not all(map(math.isfinite, (first, step, cadence, mjd))) or step == 0 or cadence <= 0:
        raise ValueError("Invalid frequency or time axis.")
    return first, step, cadence, mjd


def source(path, mjd):
    return {"file": path.name, "sha256": digest(path), "mjd": mjd,
            "url": URLS[PRODUCTS.index(path.name)] if path.name in PRODUCTS else None}


def prepare(on_path, off_path, queue, width, report, model=None):
    import h5py
    import hdf5plugin  # Registers the filter used by the public observations.

    if width < 128 or width > 16384 or width % TILE:
        raise ValueError("Package width must be a multiple of 32 between 128 and 16384.")
    model_json = None
    if model is not None:
        neural.parameters(model)
        model_json = json.dumps(model, sort_keys=True, allow_nan=False, separators=(",", ":"))
    queue.parent.mkdir(parents=True, exist_ok=True)
    if queue.exists():
        raise ValueError(f"Queue already exists: {queue}")
    with tempfile.TemporaryDirectory(prefix=".prepare-", dir=queue.parent) as temp:
        staging = Path(temp) / "queue"
        (staging / "units").mkdir(parents=True)
        with h5py.File(on_path) as on_file, h5py.File(off_path) as off_file:
            on, off = on_file["data"], off_file["data"]
            first, step, cadence, on_mjd = axis(on)
            off_first, off_step, off_cadence, off_mjd = axis(off)
            if on.shape[2] != off.shape[2] or (first, step, cadence) != (off_first, off_step, off_cadence):
                raise ValueError("Target and reference must share a frequency grid and sampling interval.")
            sources = {"on": source(on_path, on_mjd), "off": source(off_path, off_mjd)}
            channels = on.shape[2]
            bounds = list(range(0, channels, width)) + [channels]
            if bounds[-1] - bounds[-2] < 128:
                del bounds[-2]
            entries = []
            for lo, hi in zip(bounds, bounds[1:]):
                metadata = {
                    "schema": SCHEMA, "model": MODEL, "start_channel": lo,
                    "channels": hi - lo, "first_mhz": first + lo * step,
                    "step_mhz": step, "sample_s": cadence, "sources": sources,
                }
                payload = {}
                if model_json is not None:
                    metadata["model"] = neural.MODEL
                    metadata["model_sha256"] = hashlib.sha256(model_json.encode()).hexdigest()
                    payload["network"] = model_json
                encoded = json.dumps(metadata, sort_keys=True, allow_nan=False)
                unit_id = hashlib.sha256(encoded.encode()).hexdigest()[:20]
                path = staging / "units" / f"{unit_id}.npz"
                np.savez_compressed(path, metadata=encoded, on=on[:, 0, lo:hi], off=off[:, 0, lo:hi], **payload)
                entries.append({"id": unit_id, "sha256": digest(path), **metadata})
                report(f"Prepared {len(entries)}/{len(bounds) - 1}: {unit_id}")
        write_json(staging / "manifest.json", {"schema": SCHEMA, "units": entries})
        staging.rename(queue)
    return len(entries)


def normalize(power):
    """Normalize power against the local time–frequency neighbourhood."""
    valid = np.isfinite(power) & (power > 0)
    usable = valid.mean(axis=0) >= 0.9
    logged = np.zeros(power.shape, dtype=np.float64)
    np.log(power, out=logged, where=valid)
    relative = logged.copy()
    for lo in range(0, power.shape[1], TILE):
        view = relative[:, lo:lo + TILE]
        mask = valid[:, lo:lo + TILE]
        # An empty time row contributes zero after masking.
        baseline = np.ma.median(np.ma.array(view, mask=~mask), axis=1).filled(0)
        view -= baseline[:, None]
        view[~mask] = 0
    return usable, relative


def features(relative):
    q10, med, q90, q99 = np.quantile(relative, (0.10, 0.50, 0.90, 0.99), axis=0)
    values = np.column_stack((med, q90 - med, med - q10, q99 - q90, (relative > 0.1).mean(axis=0)))
    return values


def reference_model(training):
    """Fit a robustly scaled, regularized PCA model to reference-channel features."""
    center = np.median(training, axis=0)
    scale = np.maximum(1.4826 * np.median(np.abs(training - center), axis=0), 0.002)
    normalized = np.clip((training - center) / scale, -4, 4)
    _, singular, rotation = np.linalg.svd(normalized, full_matrices=False)
    variance = singular ** 2 / len(training) + 0.25

    def score(values):
        projected = ((values - center) / scale) @ rotation.T
        return np.sqrt((projected ** 2 / variance).sum(axis=1))

    return score


def waterfall(relative, channel=None):
    if channel is not None:
        lo = max(0, channel - 48)
        hi = min(relative.shape[1], channel + 49)
    else:
        lo, hi = 0, relative.shape[1]
    subset = relative[:, lo:hi]
    # Block maxima preserve isolated bright bins in the overview.
    rows = np.arange(0, subset.shape[0], math.ceil(subset.shape[0] / 72))
    cols = np.arange(0, subset.shape[1], math.ceil(subset.shape[1] / 128))
    preview = np.maximum.reduceat(np.maximum.reduceat(subset, rows, axis=0), cols, axis=1)
    return {
        "offset": lo, "stop": hi, "sample_count": relative.shape[0],
        "values": np.rint(np.clip(preview, 0, 0.6) * (255 / 0.6)).astype(np.uint8).tolist(),
    }


def analyze(package, output, expected=None):
    """Worker entry point. The package carries both observations and its model revision."""
    checksum = digest(package)
    if expected is not None and checksum != expected["sha256"]:
        raise ValueError(f"Input checksum mismatch: {package.name}")
    with np.load(package, allow_pickle=False) as payload:
        encoded = str(payload["metadata"].item())
        meta = json.loads(encoded)
        unit_id = hashlib.sha256(encoded.encode()).hexdigest()[:20]
        if meta["schema"] != SCHEMA or meta["model"] not in (MODEL, neural.MODEL):
            raise ValueError("Unsupported package schema or model.")
        if expected is not None and unit_id != expected["id"]:
            raise ValueError("Package metadata disagrees with the queue manifest.")
        on, off = payload["on"], payload["off"]
        network = None
        if meta["model"] == neural.MODEL:
            network_json = str(payload["network"].item())
            if hashlib.sha256(network_json.encode()).hexdigest() != meta["model_sha256"]:
                raise ValueError("Neural model checksum mismatch.")
            network = json.loads(network_json)
    for matrix in (on, off):
        if matrix.ndim != 2 or matrix.shape[1] != meta["channels"] or matrix.shape[0] < 16:
            raise ValueError("Invalid work-unit matrix dimensions.")
    on_valid, on_power = normalize(on)
    off_valid, off_power = normalize(off)
    candidates = []
    threshold = None
    if network is not None:
        on_scores = neural.score(neural.patches(on_power), network)
        off_scores = neural.score(neural.patches(off_power), network)
        threshold = float(network["threshold"])
        training_count = network["training_examples"]
        calibration_count = network["calibration_examples"]
    else:
        on_features, off_features = features(on_power), features(off_power)
        fit = np.zeros(len(off_valid), dtype=bool)
        # A stable shuffle avoids putting regularly spaced instrument bins in one split.
        shuffled = np.random.default_rng(42).permutation(len(off_valid))
        fit[shuffled[:len(shuffled) // 2]] = True
        training = off_features[fit & off_valid]
        calibration = off_features[~fit & off_valid]
        training_count, calibration_count = len(training), len(calibration)
        if training_count >= 32 and calibration_count >= 32:
            score = reference_model(training)
            threshold = float(np.quantile(score(calibration), 0.995))
            on_scores, off_scores = score(on_features), score(off_features)
    if threshold is not None:
        flagged = np.flatnonzero(on_valid & off_valid & (on_scores > threshold))
        ranked = sorted(flagged, key=lambda idx: (-on_scores[idx], idx))
        for idx in ranked:
            candidates.append({
                "channel": int(meta["start_channel"] + idx),
                "frequency_mhz": float(meta["first_mhz"] + idx * meta["step_mhz"]),
                "score": float(on_scores[idx]),
                "reference_score": float(off_scores[idx]),
                "also_in_reference": bool(off_scores[idx] > threshold),
            })
    peak = candidates[0]["channel"] - meta["start_channel"] if candidates else None
    result = {
        "id": unit_id, "input_sha256": checksum, **meta,
        "training_channels": training_count, "calibration_channels": calibration_count,
        "threshold": threshold, "flagged_count": len(candidates),
        "candidates": candidates, "on_preview": waterfall(on_power, peak),
        "off_preview": waterfall(off_power, peak),
    }
    if network is not None:
        result["training_examples"] = result.pop("training_channels")
        result["calibration_examples"] = result.pop("calibration_channels")
    write_json(output, result)
    return unit_id


def queue_status(queue):
    manifest = read_json(queue / "manifest.json")
    if manifest["schema"] != SCHEMA:
        raise ValueError("Unsupported queue schema.")
    completed = []
    pending = []
    for entry in manifest["units"]:
        path = queue / "results" / f'{entry["id"]}.json'
        try:
            result = read_json(path)
        except (FileNotFoundError, ValueError):
            pending.append(entry)
            continue
        if (result.get("id"), result.get("input_sha256"), result.get("model")) != (
            entry["id"], entry["sha256"], entry["model"]
        ):
            pending.append(entry)
            continue
        completed.append(result)
    return completed, pending


def run_job(queue, entry, duty=100):
    from .compute import ComputeBudget

    name = entry["id"]
    with ComputeBudget(duty_percent=duty).batch():
        return analyze(queue / "units" / f"{name}.npz", queue / "results" / f"{name}.json", entry)


def summary(completed, pending):
    candidates = sorted(
        (candidate for result in completed for candidate in result["candidates"]),
        key=lambda candidate: (-candidate["score"], candidate["channel"]),
    )
    return {
        "complete": len(completed), "queued": len(pending),
        "scored": sum(result["threshold"] is not None for result in completed),
        "flagged": sum(result["flagged_count"] for result in completed),
        "also_flagged_in_reference": sum(item["also_in_reference"] for item in candidates),
        "top": candidates[:20],
    }


def demo_queue(directory, model_path=None):
    if model_path is None:
        return directory / "queue"
    return directory / f"queue-{digest(model_path)[:12]}"


def train_neural(reference_path, output, report):
    import h5py
    import hdf5plugin  # Registers the filter used by the public observations.

    sets = {"train": [], "calibrate": [], "test": []}
    rng = np.random.default_rng(101)
    with h5py.File(reference_path) as source_file:
        data = source_file["data"]
        _, _, _, mjd = axis(data)
        for index, lo in enumerate(range(0, data.shape[2], 2048)):
            usable, normalized = normalize(data[:, 0, lo:lo + 2048])
            usable[:4] = False
            usable[-4:] = False
            choices = np.flatnonzero(usable)
            if not len(choices):
                continue
            selection = rng.choice(choices, min(len(choices), 256), replace=False)
            split = {3: "calibrate", 4: "test"}.get(index % 5, "train")
            sets[split].append(neural.patches(normalized)[selection])
    if not all(sets.values()):
        raise ValueError("The reference needs enough valid channels for separate training, calibration and evaluation bands.")
    model = neural.fit(*(np.concatenate(sets[key]) for key in ("train", "calibrate", "test")),
                       source(reference_path, mjd))
    write_json(output, model)
    report(f'Model: {output} · held-out injection recall {model["evaluation_injection_recall"]:.1%} '
           f'· held-out reference flag rate {model["evaluation_negative_flag_rate"]:.2%}')
