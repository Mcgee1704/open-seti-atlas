"""Recalculate the study metrics from local evidence and check both output lists."""

import argparse
import csv
import json
import tempfile
from pathlib import Path

import numpy as np
from confirm import evaluate
from detection import analyze, compare_results
from reference import GROUPS, HERE, UNITS, ZERO, N, digest
from review import audit_set, products, write_events, write_windows
from voltage import load


def require(test, label):
    if not test:
        raise ValueError(label)


def audit(root, voltage):
    def get(path):
        return json.loads((root / path).read_bytes())

    first, second = [get(f"cpu-{k}/time.json") for k in ("a", "b")]
    require(
        digest(load(voltage)) == first["raw_hash"] == second["raw_hash"],
        "Input mismatch",
    )
    require(
        first["output_sha256"] == second["output_sha256"]
        and first["bins"] == second["bins"] == N * 17,
        "CPU replay differs",
    )
    require(
        second["script_sha256"] == digest((HERE / "reference.py").read_bytes()),
        "Changed reference",
    )
    require(
        all(v["accepted"] for ar in get("dev.json").values() for v in ar),
        "Development gate",
    )
    cpu = np.load(root / "cpu-a/reference.npz")
    other = np.load(root / "cpu-b/reference.npz")
    require(
        all(np.array_equal(cpu[k], other[k]) for k in cpu.files), "Changed CPU peaks"
    )
    bank = get("first-1/time.json")["power_sha256"]
    times = {}
    for name in ("first-0", "first-1", "reverse-0", "reverse-1"):
        run = get(f"{name}/time.json")
        require(
            run["power_sha256"] == bank
            and run["check"]["accepted"]
            and run["bins"] == N * 17,
            name,
        )
        require(
            digest((HERE / "bank.cpp").read_bytes()) == run["host_sha256"]
            and digest(
                (HERE.parent / "fft.cl").read_bytes()
                + b"\n"
                + (HERE / "bank.cl").read_bytes()
            )
            == run["source_sha256"],
            "GPU source change",
        )
        with np.load(root / name / "summary.npz") as r:
            audit_set(r, cpu)
            require(np.array_equal(r["index"], cpu["index"]), "Window peak changes")
            for u, v in zip(products(r)[1:], products(cpu)[1:], strict=True):
                require(np.array_equal(u, v), "CPU review changes")
        times[name] = run["seconds"]
    timing = [
        json.loads(line)
        for line in (root / "timing/ledger.jsonl").read_text().splitlines()
    ]
    require(
        len(timing) == 9 and all(r["accepted"] for r in timing), "Timing checks failed"
    )
    original = get("../export/spectrum.json")
    for row in timing:
        if row["method"] == "cpu":
            require(row["check"]["accepted"], "Failed single transform")
        else:
            require(
                row["power_sha256"]
                == (
                    bank
                    if row["method"] == "scheduled_bank"
                    else original["power_sha256"]
                ),
                "Timing output differs",
            )
    compare_results(root / "plain", root / "fused")
    for name in ("noise", "injections"):
        r = get("injections.json")[name]
        require(
            r["fused"]["output_sha256"] == r["plain"]["output_sha256"], "Probe mismatch"
        )
        for method in ("fused", "plain"):
            require(
                r[method]["summary_sha256"]
                == digest((root / method / f"{name}.npz").read_bytes()),
                "Test changed",
            )
        c = get("confirm/record.json")[name]
        require(
            c["power"]["False"] == c["power"]["True"]
            and c["summary"] == digest((root / "confirm" / f"{name}.npz").read_bytes()),
            "Confirmation changed",
        )
    require(
        get("confirm/record.json")["direct_samples"] == 64, "Missing time signal check"
    )
    require(evaluate(root) == get("confirm/results.json"), "Changed holdout metrics")
    results = get("review/complete.json")
    with tempfile.TemporaryDirectory(dir=root) as folder:
        d = Path(folder)
        require(
            analyze(root / "fused", d / "results.json") == get("detection.json"),
            "Changed test metrics",
        )
        with np.load(root / "review/all_windows.npz") as r:
            audit_set(r, cpu)
            require(
                np.array_equal(r["index"], cpu["index"]),
                "Saved window peak positions changed",
            )
            require(
                write_windows(d / "windows.csv", r) == results["reviewed"],
                "Changed list",
            )
            require(
                write_events(d / "crossings.csv", r) == sum(first["crossings"]),
                "Changed crossing counts",
            )
        for name, value in results["sha256"].items():
            require(
                digest((root / "review" / name).read_bytes()) == value,
                "Output checksum mismatch",
            )
            if name.endswith(".csv"):
                require(digest((d / name).read_bytes()) == value, "Changed rows")
    with (root / "review/windows.csv").open() as f:
        rows = list(csv.DictReader(f))
    require(
        len(rows) == GROUPS
        and all(
            int(row["window"]) == i
            and int(row["zero_flag"]) <= int(row["priority_union"]) <= int(row["union"])
            for i, row in enumerate(rows)
        ),
        "Lost original decisions",
    )
    measured = {
        m: [r["seconds"] for r in timing if r["method"] == m]
        for m in ("cpu", "original", "scheduled")
    }
    median = {m: float(np.median(v)) for m, v in measured.items()}
    return {
        "planes": len(UNITS),
        "checked_positions": sum(first["crossings"]),
        "zero_positions": len(cpu[f"above{ZERO}"]),
        "window_peak_checks": GROUPS * len(UNITS),
        "cpu_s": [first["seconds"], second["seconds"]],
        "gpu_s": times,
        "bank_speedups": [
            first["seconds"] / times["first-1"],
            second["seconds"] / times["reverse-0"],
        ],
        "single_medians_s": median,
        "single_speedup": median["cpu"] / median["scheduled"],
        "single_gain_over_previous": median["original"] / median["scheduled"],
        "complete": True,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("root", type=Path)
    opt = p.parse_args()
    print(json.dumps(audit(opt.root, opt.folder), indent=2))
