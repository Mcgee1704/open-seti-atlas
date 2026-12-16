"""Blindly score both control and target copies and freeze the results."""

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np
from gpu import GPU
from reference import HERE, digest, summary

sys.path.insert(0, str(HERE.parent))
from signals import design, null, synthesize
from voltage import load


def run(folder, root):
    gpu = GPU(root)
    meta = {}
    for i, name in enumerate(("plain", "fused")):
        d = root / name
        d.mkdir(exist_ok=False)
        prior = root / f"first-{i}"
        if not json.loads((prior / "time.json").read_bytes())["check"]["accepted"]:
            raise ValueError("Reference check failed")
        shutil.copyfile(prior / "summary.npz", d / "original.npz")
    raw = load(folder)
    if digest(raw) != json.loads((root / "cpu-a/time.json").read_bytes())["raw_hash"]:
        raise ValueError("Unexpected input")
    for group in ("noise", "injections"):
        start = time.perf_counter()
        if group == "noise":
            x = null()
        else:
            x, meta["injection_stats"] = synthesize(raw, design())
        meta[group] = {"creation": time.perf_counter() - start, "inputs": digest(x)}
        print(group, meta[group], flush=True)
        x.flags.writeable = False
        for merge in (False, True):
            name = "fused" if merge else "plain"
            t = time.perf_counter()
            y = gpu.run(x, merge)
            elapsed = time.perf_counter() - t
            stat = summary(y)
            out = root / name / f"{group}.npz"
            np.savez(out, **stat)
            meta[group][name] = {
                "seconds": elapsed,
                "output_sha256": digest(y),
                "summary_sha256": digest(out.read_bytes()),
            }
            del y
            print(name, elapsed, flush=True)
        del x
    with (root / "injections.json").open("x") as f:
        json.dump(meta, f, indent=2)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("root", type=Path)
    a = p.parse_args()
    run(a.folder, a.root)
