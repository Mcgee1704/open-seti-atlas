"""Overlap input checks with full voltage processing; release only verified outputs."""

import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from fft_bench import accelerated, compare, compile_lib, host
from raw_channel import CHANNEL, ETAG, HEAD, LENGTH, URL, inspect, validated_index
from voltage import load


def verify(data, b, rec):
    if inspect(data, b) != rec:
        raise ValueError(f"Changed input {b}")


def pipeline(folder, process):
    meta = validated_index(folder)
    if meta["url"] != URL or meta["etag"] != ETAG or len(meta["records"]) != 80:
        raise ValueError("Wrong archive or coverage")
    raw = np.empty((80, CHANNEL), "i1")
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = []
        for i, rec in enumerate(meta["records"]):
            data = (folder / f"ch0-{i + 1:03}.dat").read_bytes()
            if len(data) != LENGTH:
                raise ValueError("Incomplete block")
            jobs.append(pool.submit(verify, data, i + 1, rec))
            raw[i] = np.frombuffer(data, "i1", offset=HEAD)
        raw.flags.writeable = False
        value = process(raw.reshape(-1, 4))
        for job in jobs:
            job.result()
    return value


def main(folder, out):
    out.mkdir(exist_ok=True, parents=True)
    lib = compile_lib(out)
    trials = []
    for order in (("cpu", "gpu"), ("gpu", "cpu")):
        results = {}
        trial = {"order": order}
        for name in order:
            t = time.perf_counter()
            results[name] = (
                host(load(folder))
                if name == "cpu"
                else pipeline(folder, lambda x: accelerated(x, lib))
            )
            trial[name] = time.perf_counter() - t
        trial["speedup"] = trial["cpu"] / trial["gpu"]
        trial["check"] = compare(results["cpu"], results["gpu"])
        print(json.dumps(trial), flush=True)
        trials.append(trial)
        del results
    (out / "overlap.json").write_text(json.dumps(trials, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    main(args.folder, args.out)
