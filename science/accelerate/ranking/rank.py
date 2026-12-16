"""Order all six-scan groups for follow-up. No window is discarded."""

import argparse
import csv
import json
import math
import time
from itertools import combinations, product
from pathlib import Path

import numpy as np

SCANS = tuple(f"{i:04d}" for i in range(45, 51))
FIELDS = ("score", "rate_hz_s", "offset_bin_at_scan_midpoint")
FEATURES = [
    "on_max",
    "on_second",
    "on_min",
    "off_max",
    "off_second",
    "on_alignment",
    "on_off_alignment",
    "off_count",
]
CUT = 5.359151704977687
ON = (0, 2, 4)
OFF = (1, 3, 5)


def read_events(path):
    data = {}
    with path.open(newline="") as fp:
        for r in csv.DictReader(fp):
            key, s = r["window_id"], r["scan"]
            i = SCANS.index(s)
            if (
                r["method"] != "shape"
                or r["band"] != "C26"
                or r["role"] != ("ON" if i in ON else "OFF")
                or float(r["threshold"]) != CUT
                or not all(math.isfinite(float(r[f])) for f in FIELDS)
            ):
                raise ValueError(f"Unexpected input in {key}, {s}")
            group = data.setdefault(key, [None] * 6)
            if group[i] is not None:
                raise ValueError(f"Duplicate {key} {s}")
            group[i] = {k: float(r[k]) for k in FIELDS}
    if not data or any(None in group for group in data.values()):
        raise ValueError("Incomplete six-scan groups")
    return data


def geometry(manifest, keys):
    if set(manifest) != set(SCANS):
        raise ValueError("Wrong scan sequence")
    headers = [manifest[s]["header"] for s in SCANS]
    if any(set(manifest[s]["windows"]) != set(keys) for s in SCANS):
        raise ValueError("Incomplete event coverage")
    if len({h["foff"] for h in headers}) != 1:
        raise ValueError("Inconsistent spacing")
    df = headers[0]["foff"] * 1e6
    if not df < 0:
        raise ValueError("Expected negative spacing")
    return [(h["tstart"] - headers[0]["tstart"]) * 86400 for h in headers], df


def features(group, seconds, df):
    scores = [r["score"] for r in group]
    level = [int(np.clip(round(4 * (s - 4)), 0, 32)) for s in scores]

    def support(pair):
        i, j = pair
        p, q = group[i], group[j]
        dt = seconds[j] - seconds[i]
        drift = p["rate_hz_s"] - q["rate_hz_s"]
        error = (
            q["offset_bin_at_scan_midpoint"]
            - p["offset_bin_at_scan_midpoint"]
            - 0.5 * (p["rate_hz_s"] + q["rate_hz_s"]) * dt / df
        )
        dist = abs(error) / (2.5 + 0.12 * abs(dt / df)) + abs(drift) / 0.2
        return round(min(level[i], level[j]) / (1 + dist))

    on = sorted((level[i] for i in ON), reverse=True)
    off = sorted((level[i] for i in OFF), reverse=True)
    return [
        *on,
        *off[:2],
        max(map(support, combinations(ON, 2))),
        max(map(support, product(ON, OFF))),
        4 * sum(scores[i] > CUT for i in OFF),
    ]


def order(groups, manifest, model):
    seconds, df = geometry(manifest, groups)
    coeff = model["weights"]
    if (
        model.get("version") != 1
        or model["features"] != FEATURES
        or len(coeff) != len(FEATURES)
        or not any(coeff)
        or not all(type(v) is int and -2 <= v <= 2 for v in coeff)
    ):
        raise ValueError("Incompatible model")
    rows = []
    for key, group in groups.items():
        x = features(group, seconds, df)
        score = sum(w * a for w, a in zip(coeff, x, strict=True))
        rows.append((key, score, *x))
    return sorted(rows, key=lambda row: (-row[1], row[0]))


def main(args):
    t = time.perf_counter()
    groups = read_events(args.events)
    meta = json.loads(args.manifest.read_bytes())
    model = json.loads(args.model.read_bytes())
    ranked = order(groups, meta, model)
    if {r[0] for r in ranked} != set(groups) or len(ranked) != len(groups):
        raise ValueError("Lost windows")
    with args.output.open("x", newline="") as fp:
        writer = csv.writer(fp, lineterminator="\n")
        writer.writerow(["window_id", "priority", *FEATURES])
        writer.writerows(ranked)
    print(
        json.dumps(
            {
                "windows": len(groups),
                "retained": len(ranked),
                "scans_per_window": 6,
                "wall_s": time.perf_counter() - t,
            }
        )
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("model", type=Path)
    p.add_argument("manifest", type=Path)
    p.add_argument("events", type=Path)
    p.add_argument("output", type=Path)
    main(p.parse_args())
