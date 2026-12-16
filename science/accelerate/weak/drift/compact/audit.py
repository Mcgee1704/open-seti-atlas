"""Recompute comparative timings and verify saved search decisions and controls."""

import csv
import json
import sys
import tempfile
from pathlib import Path
from statistics import median

import numpy as np
from accept import synthetic_result
from confirm import evaluate
from detection import analyze
from engine import HERE, verify
from raw_channel import LENGTH
from reference import UNITS, digest
from search import load_json


def ensure(ok, why):
    if not ok:
        raise ValueError(why)


def records(path):
    return [json.loads(v) for v in path.read_text().splitlines()]


def decisions(path):
    with path.open(newline="") as stream:
        return [
            tuple(v for k, v in row.items() if not k.endswith("_score"))
            for row in csv.DictReader(stream)
        ]


def verify_review(folder, root, cpu=False):
    base = root / "review"
    hashes = load_json(base / "complete.json")["sha256"]
    ensure(
        digest((folder / "crossings.csv").read_bytes()) == hashes["crossings.csv"],
        "Threshold list differs",
    )
    if cpu:
        ensure(
            decisions(folder / "windows.csv") == decisions(base / "windows.csv"),
            "CPU decisions changed",
        )
        ref = root / "cpu-a/reference.npz"
    else:
        ensure(
            digest((folder / "windows.csv").read_bytes()) == hashes["windows.csv"],
            "Window list differs",
        )
        ref = base / "all_windows.npz"
    with np.load(folder / "all_windows.npz") as data, np.load(ref) as expected:
        verify(data, expected)
    return True


def check_accepted(root, out):
    d = out / "acceptance"
    result = load_json(d / "complete.json")
    ensure(len(result["checks"]) == 6, "Missing validation channel")
    for label, row in result["checks"].items():
        group, key = label.split("/")
        fname = d / (label + ".npz")
        ref = (
            d / group / f"full-{key}.npz"
            if group == "fresh"
            else root / (label + ".npz")
        )
        ensure(
            digest(fname.read_bytes()) == row["archive"] and row["fallback"] is None,
            "Invalid acceptance file",
        )
        with np.load(fname) as data, np.load(ref) as truth:
            verify(data, truth)
            ensure(
                sum(len(data[f"above{i}"]) for i in range(len(UNITS)))
                == row["crossings"],
                "Missing positions",
            )
    ensure(
        synthetic_result(root, d) == result["independent"], "Changed synthetic metrics"
    )
    ensure(evaluate(d) == load_json(root / "confirm/results.json"), "Changed holdout")
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        ensure(
            analyze(d / "fused", Path(tmp) / "scores.json")
            == load_json(root / "detection.json"),
            "Changed pilot",
        )
    return sum(row["matched_maxima"] for row in result["checks"].values())


def verify_trials(root, out):
    selection = load_json(out / "selection.json")
    pre = load_json(out / "preflight.json")
    ensure(
        pre["overflow_replay"]["fallback"] == "capacity"
        and "threshold" in pre["probes"],
        "Missing checks",
    )
    for file, h in selection["versions"].items():
        ensure(
            digest((HERE / file).read_bytes()) == h, f"Changed implementation {file}"
        )
    trials = records(out / "trials.jsonl")
    winner = selection["selected"]
    ensure(
        [r["mode"] for r in trials[-4:]] == ["reference", winner, winner, "reference"],
        "Order",
    )
    for t in trials:
        ensure(t["ok"], "Confirmation failed")
        dest = out / t["name"]
        ensure(
            t["seconds"] == load_json(dest / "complete.json")["through_checks_and_csv"],
            "Elapsed time drift",
        )
        verify_review(dest, root)
    for k, target in selection["median_s"].items():
        ts = [r["seconds"] for r in trials[:-4] if r["mode"] == int(k)]
        ensure(len(ts) == 3 and median(ts) == target, "Selection changed")
    a, b, c, d = trials[-4:]
    ratios = [a["seconds"] / b["seconds"], d["seconds"] / c["seconds"]]
    ensure(ratios == selection["paired_speedup"], "Warm results changed")
    return {
        "warm_vs_full_gpu": ratios,
        "original_transfer": a["transfer"],
        "compact_transfer": b["transfer"],
        "reduction_percent": 100 * (1 - b["transfer"] / a["transfer"]),
        "checked_maxima_in_controls": check_accepted(root, out),
    }


def cold_stats(root, out):
    t = records(out / "cold/measurements.jsonl")
    ensure(
        [x["method"] for x in t]
        == [
            "single_cpu",
            "single_gpu",
            "single_gpu",
            "single_cpu",
            "cpu",
            "full_gpu",
            "compact",
            "compact",
            "full_gpu",
            "cpu",
        ],
        "Incomplete campaign",
    )
    baseline = load_json(root / "review/complete.json")
    for i, r in enumerate(t):
        ensure(
            r["index"] == i
            and r["resident_before"] == 0
            and r["process_read_bytes"] >= r["input_bytes"] == 80 * LENGTH
            and r["partition_read_sectors"] * 512 >= r["input_bytes"],
            "Unverified first read",
        )
        if i >= 4:
            folder = out / f"cold/run-{i}"
            verify_review(folder, root, r["method"] == "cpu")
            ensure(
                r["events"] == baseline["crossings"]
                and r["reviewed"] == baseline["reviewed"],
                "Changed cold review",
            )
            if r["method"] != "cpu":
                stats = load_json(folder / "complete.json")
                ensure(
                    stats["through_checks_and_csv"] == r["seconds"]
                    and not stats.get("fallback"),
                    "Changed GPU measurement",
                )
        if r["method"] == "single_cpu":
            ensure(r["check"]["accepted"], "Failed single transform")

    def ratio(positions):
        return [t[i]["seconds"] / t[j]["seconds"] for i, j in positions]

    links = {r["link"] for r in t}
    ensure(links == {"6.0 Gbps"}, "Recalculate the storage limit for the measured link")
    minimum = t[0]["input_bytes"] * 8 / 6e9
    return {
        "single_cold_speedup": ratio([(0, 1), (3, 2)]),
        "bank_cold_vs_cpu": ratio([(4, 6), (9, 7)]),
        "bank_cold_vs_full_gpu": ratio([(5, 6), (8, 7)]),
        "cold_s": [r["seconds"] for r in t],
        "minimum_input_s": minimum,
        "ideal_cold_cap_single": max(t[i]["seconds"] for i in (0, 3)) / minimum,
        "ideal_cold_cap_bank": max(t[i]["seconds"] for i in (4, 9)) / minimum,
    }


def storage_stats(root, out):
    info = load_json(out / "storage.json")
    ensure(info["link"] == "6.0 Gbps", "Storage link changed")
    prep = info["preparation"]
    rows = records(out / "storage.jsonl")
    sha = load_json(root.parent / "export/spectrum.json")["power_sha256"]
    methods = ["original", "parallel", "packed", "zstd"]
    ensure(
        [r["method"] for r in rows] == methods + methods[::-1],
        "Incomplete storage trials",
    )
    for r in rows:
        ensure(
            r["power_sha256"] == sha
            and r["resident_before"] == 0
            and r["process_read_bytes"] >= r["input_bytes"]
            and r["partition_read_sectors"] * 512 >= r["input_bytes"]
            and r["input_bytes"] == prep.get(r["method"], {}).get("bytes", 80 * LENGTH),
            "Different input or result",
        )
    result = {
        m: {
            "seconds": [r["seconds"] for r in rows if r["method"] == m],
            "prep_s": prep.get(m, {}).get("preparation_s", 0),
            "bytes": next(r["input_bytes"] for r in rows if r["method"] == m),
        }
        for m in methods
    }
    for method, row in result.items():
        row["minimum_input_s"] = row["bytes"] * 8 / 6e9
        row["total_first_use_s"] = [s + row["prep_s"] for s in row["seconds"]]
        saving = median(result["original"]["seconds"]) - median(row["seconds"])
        if method in prep and saving > 0:
            row["reads_to_recoup_prep"] = int(row["prep_s"] / saving) + 1
    return result


if __name__ == "__main__":
    root, out = map(Path, sys.argv[1:])
    report = verify_trials(root, out)
    report.update(cold_stats(root, out))
    report["storage"] = storage_stats(root, out)
    print(json.dumps(report, indent=2, allow_nan=False))
