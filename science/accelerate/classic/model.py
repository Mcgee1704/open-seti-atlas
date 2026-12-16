"""Read verified fits and create a separate list for every window."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from bank import DF, DT, FAMILIES, FIELDS, WIDTHS
from run import digest, tasks, version

FEATURES = [f"{family}_{role}" for family in FAMILIES for role in ("on", "off_support")]
ON = (0, 2, 4)
OFF = (1, 3, 5)


def load_array(f, path_digest):
    if digest(f) != path_digest:
        raise ValueError("Changed fit file")
    a = np.load(f, allow_pickle=False)
    if (
        a.shape != (6, 32, 15, 4, 6)
        or not np.isfinite(a).all()
        or not (a[..., 5] == np.array(WIDTHS)[None, None, :, None]).all()
    ):
        raise ValueError("Wrong result dimensions or values")
    return a


def survey(meta, folder, blocks=None):
    spec = json.loads((folder / "grid.json").read_bytes())
    if (
        spec["search"]["mode"] != "dense"
        or spec["engine_sha256"] != version()
        or tuple(spec["fields"]) != FIELDS
        or tuple(spec["families"]) != FAMILIES
        or tuple(spec["widths"]) != WIDTHS
    ):
        raise ValueError("Wrong search version")
    for group in tasks(meta, blocks):
        b = group[0][1]
        record = json.loads((folder / f"block-{b}.json").read_bytes())
        if (
            record["block"] != b
            or record["input"] != hashlib.sha256(json.dumps(group).encode()).hexdigest()
        ):
            raise ValueError("Wrong manifest")
        yield (
            b,
            [x[0] for x in group[0][-1]],
            load_array(folder / f"block-{b}.npy", record["sha256"]),
        )


def calibrate(training):
    # Estimate the background separately for each channel width and shape.
    peaks = training[..., 0].reshape(-1, len(WIDTHS), len(FAMILIES))
    loc = np.median(peaks, axis=0)
    scale = 1.4826 * np.median(np.abs(peaks - loc), axis=0)
    if not np.all(scale > 0):
        raise ValueError("Degenerate training data")
    return {"location": loc.tolist(), "scale": scale.tolist()}


def standardize(raw, model):
    loc, scale = [np.asarray(model[k], float) for k in ("location", "scale")]
    if (
        loc.shape != (15, 4)
        or scale.shape != loc.shape
        or not np.isfinite(loc).all()
        or not np.isfinite(scale).all()
        or (scale <= 0).any()
    ):
        raise ValueError("Bad calibration")
    return (raw[..., 0] - loc) / scale


def features(group, model):
    # Expected axes: scan, frequency width, family, fit parameter.
    z = standardize(group, model)
    arr = []
    peaks = []
    for f in range(4):
        above = z[list(ON), :, f]
        s, i = np.unravel_index(above.argmax(), above.shape)
        top = group[ON[s], i, f]
        level = above[s, i]
        other = group[list(OFF), :, f]
        # Check recurrence in local scan coordinates, not phase continuity.
        width = np.maximum(top[5], other[..., 5])
        dist = np.abs(other[..., 2] - top[2]) / (width + 2)
        if f:
            dist += np.abs(other[..., 1] - top[1]) * abs(24 * DT / DF) / (width + 2)
        if f > 1:
            dist += np.abs(other[..., 4] - top[4])
        support = np.max(np.maximum(z[list(OFF), :, f], 0) / (1 + dist))
        arr.extend([int(np.clip(np.rint(v * 2), 0, 64)) for v in (level, support)])
        peaks.append((level, ON[s], top))
    return arr, float(z[list(ON)].max() - z[list(OFF)].max()), peaks


def check_model(model):
    w = model["weights"]
    if (
        model.get("version") != 2
        or model["engine"] != version()
        or model["features"] != FEATURES
        or len(w) != 8
        or not any(w)
        or any(type(a) is not int or abs(a) > 2 for a in w)
    ):
        raise ValueError("Incompatible four-family model")


def rank(manifest, folder, model, output):
    check_model(model)
    meta = json.loads(manifest.read_bytes())
    rows = []
    for _, keys, raw in survey(meta, folder):
        for j, key in enumerate(keys):
            x, baseline, peaks = features(raw[:, j], model)
            priority = int(np.dot(x, model["weights"]))
            vals = []
            for level, i, fit in peaks:
                s = f"{45 + i:04}"
                freq = meta[s]["windows"][key]["frequency_mhz"] + fit[2] * DF / 1e6
                vals.extend([level, s, freq, *fit])
            rows.append([key, priority, baseline, *x, *vals])
    if len(rows) != len(meta["0045"]["windows"]) or {r[0] for r in rows} != set(
        meta["0045"]["windows"]
    ):
        raise ValueError("Changed window coverage")
    rows.sort(key=lambda r: (-r[1], r[0]))
    fields = [
        f"{fam}_{key}"
        for fam in FAMILIES
        for key in ("standardized", "scan", "frequency_mhz", *FIELDS)
    ]
    with output.open("x", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["window_id", "priority", "on_minus_off", *FEATURES, *fields])
        writer.writerows(rows)
    print(json.dumps({"retained": len(rows), "output_sha256": digest(output)}))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("manifest", "folder", "model", "output"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    rank(a.manifest, a.folder, json.loads(a.model.read_bytes()), a.output)
