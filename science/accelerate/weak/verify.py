"""Audit a completed local campaign without starting OpenCL or downloading data."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from pilot import digest, evaluate
from stack import geometry
from voltage import load


def audit(w, manifest, archive, lists):
    def get(path):
        return json.loads((w / path).read_bytes())

    def rows(path):
        with path.open(newline="") as stream:
            return list(csv.DictReader(stream))

    def require(ok, message):
        if not ok:
            raise ValueError(message)

    meta = json.loads(manifest.read_bytes())
    geom = geometry(meta)
    for name in ("pilot", "repeat"):
        stats = get(f"{name}/results.json")
        require(stats["manifest_sha256"] == digest(manifest), "Manifest mismatch")
        for file, value in get(f"{name}/frozen.json").items():
            require(digest(w / name / file) == value, f"Changed {name}/{file}")
        computed = evaluate(w / name, geom, name == "repeat")
        require(
            all(stats[k] == v for k, v in computed.items()), f"Changed {name} metrics"
        )
    cautious = evaluate(w / "repeat", geom, True, True)
    require(cautious == stats["cautious"], "Changed cautious results")
    cutoff = cautious["recovery"]["repeat"]["threshold"]
    primary = get("primary-controls.json")
    require(
        primary["repeat_localized"]
        == get("precision.json")["localized_before"]
        == cautious["joint_union"] - cautious["lost_standalone"],
        "Changed recovery count",
    )
    for group, key in [
        ("noise", "test_noise_flags"),
        ("common_interference", "test_rfi_flags"),
    ]:
        negative = primary["pre_vetting_controls"][group]
        require(
            negative["repeat"] == cautious["recovery"]["repeat"][key]
            and negative["union"] == negative["any_short_on"] + negative["additional"],
            "Control counts disagree",
        )
    results = rows(w / "review.csv")
    ids = set(meta["0045"]["windows"])
    for path in [w / "review.csv", *lists]:
        data = rows(path)
        require(
            len(data) == len(ids) == 1632 and {r["window_id"] for r in data} == ids,
            f"Missing windows in {path}",
        )
    require(
        digest(w / "review.csv") == digest(w / "replica/review.csv"), "Review changed"
    )
    flags = {
        r["window_id"]: float(r["repeat_score"]) for r in results if r["flag"] == "True"
    }
    require(
        all(
            (float(r["repeat_score"]) > cutoff) == (r["window_id"] in flags)
            for r in results
        ),
        "Wrong flag list",
    )
    checks = get("recheck.json")
    require(
        {r["window_id"] for r in checks} == flags.keys()
        and all(abs(flags[r["window_id"]] - r["grid_score"]) < 1e-6 for r in checks),
        "Missing CPU confirmation",
    )
    for folder in ("primary-check", "replica"):
        for b in range(48, 52):
            file = f"C26-{b}.json"
            require(
                digest(w / folder / file) == digest(archive / file), f"Changed {file}"
            )
    dense = [json.loads(v) for v in (w / "dense/ledger.jsonl").read_text().splitlines()]
    require(
        [r["block"] for r in dense[-51:]] == list(range(13, 64))
        and all(r["identical"] for r in dense)
        and all(r["mode"] == "balanced" for r in dense[-51:]),
        "Incomplete dense comparison",
    )
    v = get("frequency/voltage.json")
    require(
        hashlib.sha256(load(w / "voltage")).hexdigest() == v["sha256"],
        "Input hash mismatch",
    )
    require(
        v["injected"]["resolved_test_pair"] and not v["original"]["resolved_test_pair"],
        "Resolution test failed",
    )
    export = get("export/spectrum.json")
    y = np.load(w / "export/power.npy", mmap_mode="r")
    require(
        y.shape == (v["samples_per_polarization"],)
        and export["bins"] == len(y)
        and hashlib.sha256(y).hexdigest() == export["power_sha256"]
        and export["cpu_comparison"]["accepted"]
        and np.count_nonzero(y.astype("f8") > export["threshold"])
        == export["crossings"],
        "Spectrum audit failed",
    )
    paired = get("fft/overlap.json")
    serial = get("fft/compare.json")
    require(
        len(paired) == len(serial["trials"]) == 2
        and serial["injected"]["accepted"]
        and all(r["check"]["accepted"] for r in paired + serial["trials"]),
        "Transform comparison failed",
    )
    print(
        json.dumps(
            {
                "windows": len(ids),
                "review_sha256": digest(w / "review.csv"),
                "checked_flags": len(flags),
                "power_bins": len(y),
                "dense_elapsed_s": sum(r["elapsed"] for r in dense[-51:]),
                "gpu_ratios": [r["cpu"] / r["gpu"] for r in paired],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "manifest", "archive"):
        p.add_argument(name, type=Path)
    p.add_argument("lists", type=Path, nargs=2)
    a = p.parse_args()
    audit(a.root, a.manifest, a.archive, a.lists)
