"""Checked daily batch search on the six complete blc26 scans of an input block."""

import hashlib
import itertools
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
from daily import digest, write_json
from pairs import DEFAULT_CUT, SCANS
from single.bench import load, matched, metadata, pointer, setup


class WorkerError(RuntimeError):
    """The input is intact, but this implementation needs a reference replay."""


def normalized(raw):
    # Both axes have odd lengths. Select the middle element without sorting
    # the remaining values. Keep the reference log precision and cast order.
    if raw.shape != (49, 1801) or not np.isfinite(raw).all() or np.any(raw <= 0):
        raise ValueError("Invalid input to normalization audit")
    x = np.log(raw.astype(np.float64))
    x -= np.partition(x, 900, axis=1)[:, 900:901]
    mad = np.abs(x)
    mad.partition(900, axis=1)
    x /= np.maximum(1.4826 * mad[:, 900:901], 1e-6)
    np.clip(x, -12, 12, out=x)
    y = x.astype("f4")
    columns = y.T.copy()
    columns.partition(24, axis=1)
    y -= columns[:, 24]
    return y


def input_check(raw, expected):
    if matched.file_digest(raw) != expected:
        raise ValueError("Spectrum hash mismatch")


def checked_tasks(manifest, blocks=None):
    if set(manifest) != set(SCANS):
        raise ValueError("All six scans required")
    sets = []
    for scan in SCANS:
        keys = set(manifest[scan]["windows"])
        if any(not re.fullmatch(r"C26-b(?:0|[1-9][0-9]*)-f[1-9][0-9]*", k) for k in keys):
            raise ValueError("Invalid blc26 key")
        sets.append(keys)
    present = {int(k.split("-")[1][1:]) for k in sets[0]}
    if blocks is None:
        if any(keys != sets[0] for keys in sets):
            raise ValueError("Window sets differ")
        blocks = sorted(present)
    if not blocks or len(set(blocks)) != len(blocks) or not set(blocks) <= present:
        raise ValueError("No complete blocks, repeated blocks, or unknown block")
    tasks = metadata(manifest, blocks)
    offsets = None
    for s, b, dt, df, first, keys in tasks:
        h = manifest[s]["header"]
        centers = [int(key.split("-f")[1]) for key, _ in keys]
        if offsets is None:
            offsets = centers
        if centers != offsets or any(v - u != 1024 for u, v in itertools.pairwise(centers)):
            raise ValueError("Unexpected strip offsets")
        if (
            h["shape"][0] != 49
            or not (dt > 0 and df < 0)
            or first
            or b < 0
            or (b + 1) * h["chunk"][-1] > h["shape"][-1]
            or centers[0] < 900
            or centers[-1] + 900 >= h["chunk"][-1]
        ):
            raise ValueError("Invalid blc26 geometry")
        for (key, _), c in zip(keys, centers, strict=True):
            freq = h["fch1"] + (b * h["chunk"][-1] + c) * h["foff"]
            if manifest[s]["windows"][key]["frequency_mhz"] != freq:
                raise ValueError(f"Incorrect frequency for {key}")
    return tasks


@lru_cache(maxsize=1)
def runtime(lib, dt, df):
    try:
        return setup(lib, 0, 32, [("", 0, dt, df, 0, [])])
    except (OSError, ValueError, AttributeError) as e:
        raise WorkerError(str(e)) from e


def gpu_file(engine, arr, hashes, pool):
    d, rates, phases = engine
    out = np.zeros((32, 5))
    times = np.zeros(5)
    z = np.empty_like(arr, subok=False)
    futures = [pool.submit(normalized, x) for x in arr]
    rc = d.full(32, pointer(arr), hashes, pointer(out), pointer(times), pointer(z))
    if rc == 2:
        raise ValueError("Invalid power values or input digest mismatch")
    if rc:
        raise WorkerError(f"OpenCL batch failed ({rc})")
    result = []
    for i, (score, path, row, col, length) in enumerate(out):
        if not np.array_equal(futures[i].result(), z[i]):
            raise WorkerError(f"Normalization mismatch at window {i}")
        if (
            not np.isfinite(score)
            or not (0 <= path < 162 and path.is_integer())
            or not (0 <= col < 1024 and col.is_integer())
            or length not in (2, 3, 4, 6, 8, 12, 16)
            or row not in range(50 - int(length))
        ):
            raise WorkerError("Invalid GPU fit")
        p = int(path)
        result.append(
            {
                "score": score,
                "start_row": int(row),
                "duration_rows": int(length),
                "rate_hz_s": float(rates[p]),
                "offset_bin_at_scan_midpoint": float(matched.OFFSETS[int(col)] + phases[p]),
            }
        )
    return result


def probe(lib, reference):
    dt, df = 6.084537002666661, -2.7939677238464355
    x = np.random.default_rng(61027).lognormal(size=(32, 49, 1801)).astype("f4")
    x[0] = 1
    x[1] = np.arange(1, 1802, dtype="f4")
    hashes = b"".join(hashlib.sha256(a).digest() for a in x)
    with ThreadPoolExecutor(4) as pool:
        fits = gpu_file(runtime(lib, dt, df), x, hashes, pool)
        for i in [0, 1, 2, 31]:
            if fits[i] != matched.detect_shape(x[i], df, dt, reference):
                raise WorkerError("Preflight disagrees with reference")


def compute(cache, manifest, tasks, pool, library, reference, mode):
    events = []
    checks = []
    for scan, b, dt, df, _, keys in tasks:
        arr = load(cache, (scan, b, dt, df, 0, keys))
        index = (b + int(scan)) % len(keys)
        if mode != "reference":
            control = pool.submit(matched.detect_shape, arr[index], df, dt, reference)
        if mode == "batch":
            sha = b"".join(bytes.fromhex(h) for _, h in keys)
            fits = gpu_file(runtime(library, dt, df), arr, sha, pool)
        else:

            def fit(x, item, df=df, dt=dt):
                input_check(x, item[1])
                return matched.detect_shape(x, df, dt, library)

            fits = list(pool.map(fit, arr, keys))
        if mode != "reference":
            checks.append((fits[index], control, scan, b))
        for (key, _), fit in zip(keys, fits, strict=True):
            events.append(
                {
                    "band": "C26",
                    "window_id": key,
                    "scan": scan,
                    "role": "ON" if int(scan) % 2 else "OFF",
                    "calibration": False,
                    "method": "shape",
                    "threshold": DEFAULT_CUT,
                    "exceeds": bool(fit["score"] > DEFAULT_CUT),
                    "center_mhz": manifest[scan]["windows"][key]["frequency_mhz"],
                    "dt_s": dt,
                    "df_hz": df,
                    **fit,
                }
            )
    for candidate, control, scan, block in checks:
        if candidate != control.result():
            raise WorkerError(f"Reference mismatch in {scan}, block {block}")
    if len(events) != 192:
        raise ValueError("Incomplete block")
    return events


def process(work, section, manifest, blocks=None):
    """Verify every block before making its survey-compatible file available."""
    start = time.perf_counter()
    work, section = Path(work), Path(section)
    tasks = checked_tasks(manifest, blocks)
    state = json.loads((work / "accelerator.json").read_bytes())
    for name in ("reference.so", "matched.so", "batch.so"):
        if name == "batch.so" and state.get("batch") != "opencl":
            continue
        if digest(work / name) != state["sha256"][name]:
            raise ValueError(f"Changed binary {name}")
    reference = work / "reference.so"
    mode = "batch" if state.get("batch") == "opencl" else "fallback"
    lib = work / ("batch.so" if mode == "batch" else "matched.so")
    reports = []
    with ThreadPoolExecutor(4) as pool:
        for i in range(0, len(tasks), 6):
            sub = tasks[i : i + 6]
            b = sub[0][1]
            t = time.perf_counter()
            reason = None
            try:
                events = compute(section / "c26", manifest, sub, pool, lib, reference, mode)
            except WorkerError as exc:
                reason = str(exc)
                mode, lib = "reference", reference
                print(
                    f"Block {b} and remaining blocks use the original filter: {exc}",
                    file=sys.stderr,
                )
                events = compute(section / "c26", manifest, sub, pool, lib, reference, mode)
            dest = section / f"C26-{b}.json"
            if dest.exists():
                if json.loads(dest.read_bytes()) != events:
                    raise ValueError(
                        f"Conflicting prior {dest}. Isolate and investigate before continuing."
                    )
            else:
                write_json(dest, events)
            report = {
                "block": b,
                "method": mode,
                "fallback": reason,
                "spectra": len(events),
                "crossings": sum(r["exceeds"] for r in events),
                "sha256": digest(dest),
                "source_digest": hashlib.sha256(
                    json.dumps(sub, allow_nan=False).encode()
                ).hexdigest(),
                "reference_checks": 192 if mode == "reference" else 6,
                "wall_s": time.perf_counter() - t,
            }
            write_json(section / f"batch-{b}.json", report)
            reports.append(report)
    return {
        "spectra": sum(r["spectra"] for r in reports),
        "blocks": reports,
        "wall_s": time.perf_counter() - start,
    }


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] != "probe":
        raise SystemExit("Use daily.py batch for the survey")
    probe(Path(sys.argv[2]), Path(sys.argv[3]))
