"""Install the local daily worker and compare all completed blc26 sections."""

import argparse
import csv
import ctypes
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

import numpy as np
from pairs import FOUR_STRIPS, GRID, SCANS, load_engine, prepare

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
REFERENCE = HERE.parent / "discovery/followups/2026-12-13"
FOLLOWUPS = PROJECT / "work/public/open-seti-atlas/science/discovery/followups"
if not FOLLOWUPS.is_dir():
    FOLLOWUPS = HERE.parent / "discovery/followups"


def digest(path):
    with path.open("rb") as fp:
        return hashlib.file_digest(fp, "sha256").hexdigest()


def write_json(path, value):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete_on_close=False) as tmp:
        tmp.write((json.dumps(value, indent=2, allow_nan=False) + "\n").encode())
        tmp.close()
        Path(tmp.name).replace(path)


def build(src, dest, native=False):
    flags = ["-O3", "-std=c++17", "-ffp-contract=off", "-fopenmp-simd", "-shared", "-fPIC"]
    if native:
        flags.append("-march=native")
    subprocess.run(["g++", *flags, str(src), "-o", str(dest)], check=True)


def install(work, cpu_only=False):
    """Run before starting workers. Do not mix different binaries on a resume."""
    sys.path.insert(0, str(REFERENCE))
    import matched

    work.mkdir(parents=True, exist_ok=True)
    if (work / "accelerator.json").is_file():
        existing = json.loads((work / "accelerator.json").read_bytes())
        for name in ("matched.so", "pairs.so", "reference.so", "batch.so"):
            if name in ("reference.so", "batch.so") and name not in existing["sha256"]:
                continue
            if digest(work / name) != existing["sha256"][name]:
                raise ValueError(f"{name} changed during a resumed run")
        if cpu_only and existing["filter"] == "opencl":
            raise ValueError("Use a fresh work directory to switch to CPU")
        return existing
    with tempfile.TemporaryDirectory(dir=work) as temporary:
        temp = Path(temporary)
        baseline = temp / "base.so"
        build(REFERENCE / "matched.cpp", baseline, native=True)
        selected = baseline
        reason = "CPU lacks AVX/FMA"
        flags = Path("/proc/cpuinfo").read_text().split("flags", 1)[-1].splitlines()[0].split()
        if {"fma", "avx"}.issubset(flags):
            try:
                candidate = temp / "daily.so"
                build(HERE / "daily_filter.cpp", candidate, native=True)
                rng = np.random.default_rng(61027)
                # The second case exercises the generic fallback for a shorter scan.
                for n in (49, 31):
                    power = rng.lognormal(size=(n, 1801)).astype("f4")
                    args = power, -2.7939677238464355, 6.084537002666661
                    if matched.detect_shape(*args, baseline) != matched.detect_shape(
                        *args, candidate
                    ):
                        raise ValueError("Reference and screened fits differ")
                selected, reason = candidate, None
            except (subprocess.CalledProcessError, ValueError, OSError) as exc:
                reason = str(exc)
        backend = "reference" if selected == baseline else "screened"
        if not cpu_only and backend == "screened" and Path("/dev/nvidia0").exists():
            try:
                subprocess.run(
                    ["bash", str(HERE / "raw/build-gpu.sh"), str(temp), "daily"], check=True
                )
                gpu = temp / "gpu.so"
                for n in (49, 31):
                    power = rng.lognormal(size=(n, 1801)).astype("f4")
                    args = power, -2.7939677238464355, 6.084537002666661
                    if matched.detect_shape(*args, baseline) != matched.detect_shape(*args, gpu):
                        raise ValueError("GPU self-test failed")
                if not ctypes.CDLL(str(gpu)).gpu_enabled():
                    raise ValueError("OpenCL unavailable")
                selected, backend = gpu, "opencl"
            except (subprocess.CalledProcessError, ValueError, OSError) as exc:
                reason = str(exc)
        pairs = temp / "pairs.so"
        build(HERE / "pairs.cpp", pairs)
        load_engine(pairs)
        outputs = {
            work / "matched.so": selected,
            work / "pairs.so": pairs,
            work / "reference.so": baseline,
        }
        batch_reason = reason
        if backend == "opencl":
            try:
                subprocess.run(["bash", str(HERE / "single/build.sh"), str(temp)], check=True)
                subprocess.run(
                    [
                        sys.executable,
                        str(HERE / "batch.py"),
                        "probe",
                        str(temp / "node.so"),
                        str(baseline),
                    ],
                    check=True,
                    timeout=60,
                    env={**os.environ, "OMP_WAIT_POLICY": "PASSIVE"},
                )
                outputs[work / "batch.so"] = temp / "node.so"
            except (subprocess.SubprocessError, OSError) as exc:
                batch_reason = str(exc)
        elif batch_reason is None:
            batch_reason = "CPU requested" if cpu_only else "GPU device unavailable"
        for target, src in outputs.items():
            if target.exists() and digest(target) != digest(src):
                raise ValueError(
                    f"{target} already contains a different worker. Use an isolated work directory."
                )
        for target, src in outputs.items():
            if not target.exists():
                os.link(src, target)
        result = {
            "filter": backend,
            "fallback_reason": reason,
            "batch": "opencl" if work / "batch.so" in outputs else "fallback",
            "batch_reason": batch_reason,
            "sha256": {p.name: digest(p) for p in outputs},
        }
        write_json(work / "accelerator.json", result)
        return result


def sections(root, current):
    date.fromisoformat(current)
    if current < "2026-12-16":
        raise ValueError("Use the four-strip snapshot or a later date")
    folders = list(FOUR_STRIPS)
    for day in sorted(root.glob("????-??-??")):
        if not "2026-12-16" <= day.name <= current:
            continue
        required = {}
        inventory = day / "inventory.json"
        if inventory.is_file():
            meta = json.loads(inventory.read_bytes())
            if meta.get("instrument") == "GBT blc26":
                required = {
                    str(Path(day.name) / key): record["windows"]
                    for key, record in meta["coverage"].items()
                    if record["windows"]
                }
        for path in sorted(day.rglob("events.csv")):
            folder = str(path.parent.relative_to(root))
            with path.open(newline="") as fp:
                row = next(csv.DictReader(fp), None)
            if row is None:
                if folder in required or (path.parent / "samples.json").is_file():
                    raise ValueError(f"Empty events file in {folder}")
                continue
            if row.get("band") == "C26" and folder not in folders:
                folders.append(folder)
        for folder, count in required.items():
            if folder not in folders:
                raise ValueError(f"Missing declared C26 section {folder}")
            if count != len(
                json.loads((root / folder / "samples.json").read_bytes())[SCANS[0]]["windows"]
            ):
                raise ValueError(f"Coverage differs from the inventory for {folder}")
    if not any(Path(f).parts[0] == current for f in folders):
        raise ValueError("No current C26 section. Do not present historical results as new.")
    return folders


def run_pairs(work, root, current):
    folders = sections(root, current)
    worker = json.loads((work / "accelerator.json").read_bytes())
    for name in ("matched.so", "pairs.so"):
        if worker["sha256"][name] != digest(work / name):
            raise ValueError(f"Worker changed since installation: {name}")
    index = prepare(
        root, folders, current, load_engine(work / "pairs.so"), cache=work / "pair-index"
    )
    # A missing entire six-scan window would still pass per-key completeness.
    expected = 0
    for folder in folders:
        manifest = json.loads((root / folder / "samples.json").read_bytes())
        expected += sum(len(manifest[s]["windows"]) for s in SCANS)
    if expected != index.windows * 6:
        raise ValueError("Events and manifest window counts differ")
    primary = index.query()
    grid = [
        {"bins": b, "rate_hz_s": d, "matches": len(index.query(b, d)["matches"])} for b, d in GRID
    ]
    info = {
        "day": current,
        "sections": folders,
        "windows": index.windows,
        "crossings": len(index.rows),
        "matches": len(primary["matches"]),
        "involves_new": sum(m["involves_new"] for m in primary["matches"]),
        "worker": worker,
        "exploratory_grid": grid,
    }
    write_json(work / "pair-audit.json", info)
    write_json(work / "global-pairs.json", primary)
    return {k: v for k, v in info.items() if k != "exploratory_grid"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["install", "batch", "pairs"])
    parser.add_argument("work", type=Path)
    parser.add_argument("--root", type=Path, default=FOLLOWUPS)
    parser.add_argument("--day", help="Dated follow-up folder YYYY-MM-DD")
    parser.add_argument("--cpu-only", action="store_true", help="Skip GPU on a fresh install")
    parser.add_argument("--manifest", type=Path, help="Verified samples.json for this section")
    parser.add_argument("--section", type=Path, help="Section directory containing c26/")
    parser.add_argument("--blocks", nargs="+", type=int, help="Subset of complete recorder blocks")
    args = parser.parse_args()
    if args.stage == "pairs" and not args.day:
        parser.error("--day is required for pairs")
    if args.stage == "batch":
        if args.manifest is None:
            parser.error("--manifest is required for batch")
        from batch import process

        print(
            json.dumps(
                process(
                    args.work,
                    args.section or args.work,
                    json.loads(args.manifest.read_bytes()),
                    args.blocks,
                ),
                indent=2,
            )
        )
        sys.exit(0)
    print(
        json.dumps(
            install(args.work, args.cpu_only)
            if args.stage == "install"
            else run_pairs(args.work, args.root, args.day),
            indent=2,
        )
    )
