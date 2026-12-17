"""Cross-check published counts and medians using only the aggregated files."""

import json
import math
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / name).read_bytes())


def require(condition):
    if not condition:
        raise ValueError("Inconsistent aggregate result")


def inspect(data):
    for limit in ("prefix", "extended"):
        old = data[limit]["short"]
        for name, row in data[limit].items():
            require(row["lost"] == 0 and row["all"] == old["all"] + row["gain"])
            require(old["weak"] <= row["weak"] <= row["all"])
            w = data["windows"][name]
            require(w["total"] == w["targets"] + w["outside"])
            require(row["all"] <= w["targets"] and row["weak"] <= w["weak_targets"])
    require(data["noise"]["short"] == data["noise"]["both"])
    require(max(data["null_matches"].values()) == 0)


def verify():
    ref = read("../measurements.json")["replication"]
    full = read("full.json")
    require(full["tests"] == 65536000 * 81)
    require(full["observed"]["short"] == full["observed"]["both"] == ref["observed"][0])
    require(full["observed"]["union"] == ref["observed"][2])
    require(
        full["third_noise"]["both"]
        == full["third_noise"]["short"]
        == ref["fresh_noise"][0]
    )
    require(full["third_noise"]["union"] == ref["fresh_noise"][2])
    for key in ("confirm", "new"):
        trial = full[key]
        inspect(trial)
        require(
            trial["windows"]["short"]["outside"] == trial["windows"]["both"]["outside"]
        )
        for method, ix in (("short", 0), ("union", 2)):
            require(trial["noise"][method] == ref[key]["noise"][ix])
            for term in ("prefix", "extended"):
                row = trial[term][method]
                require([row["all"], row["weak"]] == ref[key][term][method])
    tail = read("tail-check.json")
    require(
        tail["accepted_cut"] == full["cutoff"] and tail["sf_bound"] <= full["alpha"]
    )
    require(abs(tail["sf_bound"] - full["bound"]) < 1e-12)
    sim = read("simulation.json")
    require([r["seed"] for r in sim] == list(range(17124300, 17124308)))
    if len(sys.argv) > 1:
        require(json.loads(Path(sys.argv[1]).read_bytes()) == sim)
    for r in sim:
        inspect(r)
    for name in full["observed"]:
        counts = [
            sum(r[term][name][metric] for r in sim)
            for term in ("prefix", "extended")
            for metric in ("all", "weak")
        ]
        print(name, *counts, sum(r["noise"][name] for r in sim))
    io = read("io.json")
    pairs = io["original_candidate_seconds"]
    a, b = map(statistics.median, zip(*pairs, strict=True))
    require(len(pairs) == 6 and all(0 < y < x for x, y in pairs))
    require(a == io["original_median_s"] and b == io["candidate_median_s"])
    require(math.isclose(a / b, io["ratio_of_medians"]))
    require(
        math.isclose(
            statistics.median(x / y for x, y in pairs), io["median_paired_ratio"]
        )
    )
    print("Aggregate checks passed")


if __name__ == "__main__":
    verify()
