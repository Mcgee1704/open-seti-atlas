"""Measure exact changes to the order of finite max/min operations."""

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "classic"))
import bank
from run import tasks, verified_strip


def balanced(expr):
    while len(expr) > 1:
        expr = [
            f"fmax({expr[i]},{expr[i + 1]})" if i + 1 < len(expr) else expr[i]
            for i in range(0, len(expr), 2)
        ]
    return expr[0]


def variant(src, mode):
    if mode == "original":
        return src
    lines = src.splitlines()
    ix = [i for i, l in enumerate(lines) if l.strip().startswith("tri=fmax(")]
    if len(ix) != sum(49 - 2 * d for d in bank.SEPARATIONS):
        raise ValueError("Wrong set of triplets")
    # Distribute min over max. Reuse the center sample of all triplets at a time.
    terms = []
    for mid in range(2, 47):
        pairs = [
            f"fmin(y[{mid - d}],y[{mid + d}])"
            for d in bank.SEPARATIONS
            if mid - d >= 0 and mid + d < 49
        ]
        terms.append(f"fmin(y[{mid}],{balanced(pairs)})")
    lines[ix[0] : ix[-1] + 1] = ["tri=" + balanced(terms) + ";"]
    if mode == "balanced":
        for name in ["g", "pulse"]:
            start = f"{name}=fmax({name},"
            ix = [i for i, l in enumerate(lines) if l.strip().startswith(start)]
            terms = [l.strip()[len(start) : -2] for l in (lines[i] for i in ix)]
            lines[ix[0] : ix[-1] + 1] = [name + "=" + balanced(terms) + ";"]
    return "\n".join(lines) + "\n"


def main(a):
    t = time.perf_counter()
    meta = json.loads(a.manifest.read_bytes())
    p = bank.Plan("dense")
    original = bank.source()
    bank.source = lambda: variant(original, a.mode)
    p.open(a.out / a.mode)
    setup = time.perf_counter() - t
    times = []
    for group in tasks(meta, a.blocks):
        b = group[0][1]
        t = time.perf_counter()
        values = np.stack(
            [p.search(bank.normalize(verified_strip(a.cache, task))) for task in group]
        )
        elapsed = time.perf_counter() - t
        expected = np.load(a.reference / f"block-{b}.npy", allow_pickle=False)
        ok = (
            expected.shape == values.shape
            and expected.dtype == values.dtype
            and expected.tobytes() == values.tobytes()
        )
        stat = {
            "mode": a.mode,
            "block": b,
            "elapsed": elapsed,
            "identical": ok,
            "setup": setup,
        }
        with (a.out / "ledger.jsonl").open("a") as f:
            f.write(json.dumps(stat) + "\n")
        if not ok:
            raise ValueError("Reordered reduction changed an output")
        times.append(elapsed)
    print(a.mode, len(times), sum(times), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("manifest", "cache", "reference", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("mode", choices=["original", "centered", "balanced"])
    p.add_argument("--blocks", type=int, nargs="+", required=True)
    main(p.parse_args())
