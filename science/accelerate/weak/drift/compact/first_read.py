"""Measure local first reads without global cache operations (Linux only)."""

import argparse
import ctypes as ct
import json
import mmap
import os
import re
import subprocess
import time
from pathlib import Path

import numpy as np
from engine import Compact, verify
from fft_bench import compare, host
from raw_channel import LENGTH, validated_index
from reference import ZERO, cpu, digest, summary
from review import export, products, write_events, write_windows
from scheduled import Scheduled
from search import load_json, run
from voltage import load


def resident(f):
    n = os.fstat(f.fileno()).st_size
    if n != LENGTH:
        raise ValueError("Unexpected voltage file")
    count = (n + mmap.PAGESIZE - 1) // mmap.PAGESIZE
    vec = (ct.c_ubyte * count)()
    with mmap.mmap(f.fileno(), n, access=mmap.ACCESS_COPY) as mapping:
        addr = ct.addressof(ct.c_char.from_buffer(mapping))
        if ct.CDLL(None).mincore(ct.c_void_p(addr), ct.c_size_t(n), vec):
            raise OSError("mincore failed")
    return sum(int(p) & 1 for p in vec), count


def evict(folder):
    meta = validated_index(folder)
    paths = [folder / f"ch0-{r['block']:03}.dat" for r in meta["records"]]
    if len(paths) != 80 or any(p.is_symlink() or not p.is_file() for p in paths):
        raise ValueError("Expected 80 regular local files")
    for path in paths:
        with path.open("rb") as f:
            os.posix_fadvise(f.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)
    loaded = total = 0
    for path in paths:
        with path.open("rb") as f:
            k, n = resident(f)
            loaded += k
            total += n
    if loaded:
        raise RuntimeError(f"{loaded} voltage pages still cached")
    return {"resident_before": loaded, "total_pages": total, "input_bytes": 80 * LENGTH}


def source(folder):
    mount = subprocess.check_output(
        ["findmnt", "-n", "-o", "SOURCE", "-T", str(folder)], text=True
    )
    name = Path(mount.split("[")[0].strip()).name
    sysfs = (Path("/sys/class/block") / name).resolve(strict=True)
    m = re.search("/ata([0-9]+)/", str(sysfs))
    speed = (
        (Path("/sys/class/ata_link") / ("link" + m[1]) / "sata_spd").read_text().strip()
        if m
        else None
    )
    return sysfs / "stat", speed


def counters(stat):
    proc = dict(
        row.split(": ") for row in Path("/proc/self/io").read_text().splitlines()
    )
    return int(proc["read_bytes"]), int(stat.read_text().split()[2])


def cpu_survey(folder, root, out):
    out.mkdir(exist_ok=False)
    t0 = time.perf_counter()
    x = load(folder)
    t1 = time.perf_counter()
    y = cpu(x)
    t2 = time.perf_counter()
    data = summary(y)
    with np.load(root / "cpu-a/reference.npz") as original:
        verify(data, original)
    with np.load(root / "review/all_windows.npz") as gpu:
        verify(data, gpu, exact_peaks=False)
        for actual, ref in zip(products(data)[1:], products(gpu)[1:], strict=True):
            if not np.array_equal(actual, ref):
                raise ValueError("CPU location/decision disagreement")
    baseline = np.load(root.parent / "export/power.npy", mmap_mode="r")
    if not compare(y[ZERO], baseline)["accepted"]:
        raise ValueError("Uncorrected plane differs")
    reviewed = write_windows(out / "windows.csv", data)
    events = write_events(out / "crossings.csv", data)
    np.savez(out / "all_windows.npz", **data)
    t3 = time.perf_counter()
    return {
        "read_verify_s": t1 - t0,
        "through_transform": t2 - t0,
        "seconds": t3 - t0,
        "events": events,
        "reviewed": reviewed,
    }


def campaign(folder, root, experiment):
    accepted = load_json(experiment / "acceptance/complete.json")
    variant = accepted["selection"]
    dest = experiment / "cold"
    dest.mkdir(exist_ok=False)
    checked = Compact(dest)
    sched = Scheduled(dest)
    block, speed = source(folder)
    for i, method in enumerate(
        [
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
        ]
    ):
        out = dest / f"run-{i}"
        row = evict(folder)
        before, k = counters(block)
        row.update(index=i, method=method, link=speed)
        if method.startswith("single"):
            start = time.perf_counter()
            y = host(load(folder)) if method == "single_cpu" else sched.run(folder)[0]
            row["seconds"] = time.perf_counter() - start
            if method == "single_cpu":
                report = compare(
                    y, np.load(root.parent / "export/power.npy", mmap_mode="r")
                )
                if not report["accepted"]:
                    raise ValueError("Different single result")
                row["check"] = report
            elif (
                digest(y)
                != load_json(root.parent / "export/spectrum.json")["power_sha256"]
            ):
                raise ValueError("Single FFT hash changed")
            del y
        elif method == "cpu":
            row.update(cpu_survey(folder, root, out))
        else:
            if method == "full_gpu":
                export(folder, root, out)
                stats = load_json(out / "complete.json")
            else:
                stats = run(checked, folder, root, out, variant)
                if stats["fallback"]:
                    raise ValueError("Fallback during timing")
            row["seconds"] = stats["through_checks_and_csv"]
            row["to_ram_or_summary"] = stats.get(
                "input_to_ram", stats.get("input_to_summary")
            )
            row["events"] = stats["crossings"]
            row["reviewed"] = stats["reviewed"]
        after, l = counters(block)
        row.update(process_read_bytes=after - before, partition_read_sectors=l - k)
        if not method.startswith("single"):
            original = load_json(root / "review/complete.json")
            if (
                row["reviewed"] != original["reviewed"]
                or row["events"] != original["crossings"]
            ):
                raise ValueError("Different output")
            for filename in (
                ["crossings.csv"]
                if method == "cpu"
                else ["windows.csv", "crossings.csv"]
            ):
                if (
                    digest((out / filename).read_bytes())
                    != original["sha256"][filename]
                ):
                    raise ValueError("Different archived positions")
        with (dest / "measurements.jsonl").open("a") as log:
            log.write(json.dumps(row) + "\n")
        print(method, row["seconds"], after - before, l - k, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("folder", "root", "out"):
        p.add_argument(name, type=Path)
    opt = p.parse_args()
    campaign(opt.folder, opt.root, opt.out)
