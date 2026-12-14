"""Resample paired differences across recorder blocks, including the reference comparison."""

from pathlib import Path
import csv
import json
from collections import defaultdict
import numpy as np

base = Path(__file__).resolve().parent


def read_rows(path):
    with path.open() as fp:
        return list(csv.DictReader(fp))


def estimate(directory):
    stats = json.loads((directory / "short-summary.json").read_text())
    values = defaultdict(lambda: defaultdict(dict))
    for r in read_rows(directory / "short-injections.csv"):
        key = r["window_id"]
        values[r["length"] + "x" + r["amplitude"]][key][r["method"]] = int(
            r["recovered"] == "True"
        )
    keys = set(values["1x8"])
    for method, filename in (("matched", "events.csv"), ("short", "short-events.csv")):
        gate = stats[method]["threshold"]
        for r in read_rows(directory / filename):
            if r["window_id"] in keys and r["scan"] in ("0048", "0050"):
                values["background"][r["window_id"] + "-" + r["scan"]][method] = int(
                    float(r["score"]) > gate
                )
    rng = np.random.default_rng(20261214)
    out = {}
    for name, pairs in values.items():
        byblock = defaultdict(list)
        for key, pair in pairs.items():
            byblock[key.split("-")[1]].append(pair["short"] - pair["matched"])
        blockmeans = np.array([np.mean(byblock[b]) for b in sorted(byblock)])
        replicates = rng.choice(blockmeans, size=(10000, len(blockmeans))).mean(axis=1)
        out[name] = dict(
            blocks=len(blockmeans),
            pairs=len(pairs),
            gain=float(blockmeans.mean()),
            interval95=np.quantile(replicates, [0.025, 0.975]).tolist(),
        )
    (directory / "uncertainty.json").write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    for directory in (base, base / "next"):
        if (directory / "short-summary.json").exists():
            estimate(directory)
