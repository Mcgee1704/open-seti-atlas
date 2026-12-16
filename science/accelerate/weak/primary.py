"""Descriptive overlap of repeat flags with existing short-track fits."""

import argparse
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from batch import gpu_file, matched, runtime
from pairs import DEFAULT_CUT
from pilot import digest, line, synthetic
from stack import geometry, read


def control_audit(geom, device, work, trial, threshold):
    """Measure any ON crossing before further vetting, on the same negative trials."""
    rng = np.random.default_rng(6102822)
    _, df, dt = geom
    flags = np.zeros(1024, bool)
    repeat = np.load(trial / "control.npy")[:, 1, 0] > threshold
    with ThreadPoolExecutor(4) as pool:
        for start in range(0, 1024, 32):
            batch = [
                synthetic(rng, geom, i >= 512).reshape(6, 49, 1801)
                for i in range(start, start + 32)
            ]
            for scan in (0, 2, 4):
                group = np.stack([r[scan] for r in batch])
                hashes = b"".join(hashlib.sha256(z).digest() for z in group)
                values = gpu_file(device, group, hashes, pool)
                j = (scan + start // 32) % 32
                if values[j] != matched.detect_shape(
                    group[j], df, dt, work / "reference.so"
                ):
                    raise ValueError("Control reference check failed")
                flags[start : start + 32] |= [v["score"] > DEFAULT_CUT for v in values]
    return {
        label: {
            "groups": len(s),
            "any_short_on": int(s.sum()),
            "repeat": int(r.sum()),
            "additional": int((r & ~s).sum()),
            "union": int((s | r).sum()),
        }
        for label, s, r in (
            ("noise", flags[:512], repeat[:512]),
            ("common_interference", flags[512:], repeat[512:]),
        )
    }


def audit(a):
    meta = json.loads(a.manifest.read_bytes())
    geom = geometry(meta)
    t, df, dt = geom
    scores = json.loads((a.trial / "results.json").read_bytes())
    if scores["manifest_sha256"] != digest(a.manifest):
        raise ValueError("Wrong pilot inputs")
    for name, value in json.loads((a.trial / "frozen.json").read_bytes()).items():
        if digest(a.trial / name) != value:
            raise ValueError("Changed pilot output")
    truth = np.load(a.trial / "truth.npy")
    ids = np.load(a.trial / "ids.npy")
    fits = np.load(a.trial / "fits.npy")[:, 1]
    err = abs(
        (fits[:, 2] - truth[:, 2])[:, None]
        + (fits[:, 1] - truth[:, 1])[:, None] * t[[0, -1]] / df
    )
    repeated = (fits[:, 0] > scores["cautious"]["recovery"]["repeat"]["threshold"]) & (
        err.max(axis=1) <= 1
    )
    if repeated.sum() != scores["cautious"]["recovery"]["repeat"]["recovered"]:
        raise ValueError("Changed threshold or score")
    state = json.loads((a.work / "accelerator.json").read_bytes())
    for name in ("batch.so", "reference.so"):
        if digest(a.work / name) != state["sha256"][name]:
            raise ValueError("Changed binary")
    device = runtime(a.work / "batch.so", dt, df)
    short = np.zeros(len(ids), bool)
    checks = 0
    count = 0
    with ThreadPoolExecutor(4) as pool:
        for index, (b, key, x) in enumerate(read(meta, a.cache, scores["blocks"])):
            if key != ids[index]:
                raise ValueError("Injection mismatch")
            amp, slope, offset = truth[index]
            line(x, geom, slope, offset, amp, True)
            if index % 32 == 0:
                batch = []
            batch.append(x.reshape(6, 49, 1801))
            if len(batch) != 32:
                continue
            for scan in (0, 2, 4):
                group = np.stack([r[scan] for r in batch])
                hashes = b"".join(hashlib.sha256(z).digest() for z in group)
                values = gpu_file(device, group, hashes, pool)
                j = (scan + b) % 32
                if values[j] != matched.detect_shape(
                    group[j], df, dt, a.work / "reference.so"
                ):
                    raise ValueError("Reference check failed")
                checks += 1
                for j, v in enumerate(values):
                    k = index - 31 + j
                    if v["score"] <= DEFAULT_CUT:
                        continue
                    count += 1
                    start = v["start_row"]
                    local = np.array([start, start + v["duration_rows"] - 1])
                    freq = truth[k, 2] + truth[k, 1] * t[49 * scan + local] / df
                    at = (
                        v["offset_bin_at_scan_midpoint"]
                        + v["rate_hz_s"] * (local - 24) * dt / df
                    )
                    if np.max(abs(freq - at)) <= 1:
                        short[k] = True
    if index + 1 != len(ids) or checks != 48:
        raise ValueError("Incomplete primary replay")
    result = {
        "tested_groups": len(ids),
        "on_spectra": len(ids) * 3,
        "reference_checks": checks,
        "on_crossings": count,
        "short_localized": int(short.sum()),
        "repeat_localized": int(repeated.sum()),
        "both": int((short & repeated).sum()),
        "only_short": int((short & ~repeated).sum()),
        "only_repeat": int((~short & repeated).sum()),
        "union": int((short | repeated).sum()),
    }
    if a.controls:
        result["pre_vetting_controls"] = control_audit(
            geom,
            device,
            a.work,
            a.trial,
            scores["cautious"]["recovery"]["repeat"]["threshold"],
        )
    print(json.dumps(result))
    with a.output.open("x") as stream:
        json.dump(result, stream, indent=2)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--controls", action="store_true")
    for name in ("manifest", "cache", "trial", "work", "output"):
        p.add_argument(name, type=Path)
    audit(p.parse_args())
