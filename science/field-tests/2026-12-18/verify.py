"""Recalculate the reported measurements from the public aggregates."""

import json
import math
import statistics
from pathlib import Path

import numpy as np
from check_groups import check_blind, require

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / name).read_bytes())


def check_storage():
    base = read("../2026-12-17/halfstep/speed.json")
    cpu = read("../2026-12-17/measurements.json")["timing_33"][0]
    require(
        base["reference_s"] == cpu["seconds"] and cpu["backend"] == "cpu",
        "Wrong CPU comparison",
    )
    gpu = statistics.median(base["times"][1])
    require(math.isclose(cpu["seconds"] / gpu, base["relative_to_cpu"]), "Speed ratio")
    maximum = math.floor(600e6 * cpu["seconds"] / 1000)
    files = read("storage.json")
    prep = files["prepare"]
    data = files["measurements"]
    checks = files["integrity"]
    require(
        checks["restored_archives"] == 3
        and checks["verified_reads"] == 21
        and set(checks["rejected_cases"])
        == {"reordered", "changed_sample", "unfinished", "extra_frame"},
        "Verification counts",
    )
    med = {
        m: statistics.median(row[m] for row in data["screen_s"])
        for m in ["verbatim", "zstd", "prediction"]
    }
    require(
        len(data["screen_s"]) == 3
        and med == data["median_s"]
        and min(med, key=med.get) == data["winner"] == "zstd",
        "Screen",
    )
    pairs = data["pairs_s"]
    require(
        len(pairs) == 6 and sum(v["extent"] > v["zstd"] for v in pairs) == 5, "Pairs"
    )
    a, b = [statistics.median(row[k] for row in pairs) for k in ["extent", "zstd"]]
    require(
        (a, b, a / b) == (data["original_s"], data["packed_s"], data["ratio"]),
        "Read times",
    )
    sizes = prep["sizes"]
    require(
        sizes["prediction"]["total_bytes"] - sizes["zstd"]["total_bytes"] == 42717
        and sizes["prediction"]["held_out_bytes"] - sizes["zstd"]["held_out_bytes"]
        == 37718,
        "Prediction delta",
    )
    require(min(t["total_bytes"] for t in sizes.values()) > maximum, "Link test")
    run = files["cpu"]
    require(
        math.isclose(
            run["seconds"], sum(run[k] for k in ["read_s", "compute_s", "write_s"])
        ),
        "CPU time",
    )
    audit = run["audit"]
    require(
        (run["events"], run["flags"], audit["priorities"], audit["lost"])
        == (3499, 234, 138, 0),
        "Selections",
    )
    require(
        audit["identical_crossings"]
        and audit["crossing_indices_and_global_peaks_equal"]
        and audit["index_changed"]
        == audit["locations_changed"]
        == audit["changed_flagged_bins"]
        == 0
        and audit["ledger.csv"]["rank_by_score"] == 0
        and all(not any(audit[k].values()) for k in ["windows.csv", "ledger.csv"]),
        "CPU audit",
    )
    print(
        "Earlier GPU factor, byte budget, read time saved (%)",
        cpu["seconds"] / gpu,
        maximum,
        100 * (1 - b / a),
    )


def check_gpu():
    results = read("gpu.json")
    for test, flag, medians in [
        ("writers", "grouped", [5.750, 4.660]),
        ("storage", "packed", [4.417, 4.257]),
    ]:
        rows = results[test]
        require(
            [r[flag] for r in rows] == [False, True, True, False, False, True],
            "Run order",
        )
        for r in rows:
            stages = [r[k] for k in ("read_s", "compute_s", "write_s")]
            require(
                min(stages) > 0
                and math.isclose(sum(stages), r["seconds"], abs_tol=1e-6),
                "Stage times",
            )
        times = [[r["seconds"] for r in rows if r[flag] is b] for b in (False, True)]
        require(
            [round(statistics.median(t), 3) for t in times] == medians, "GPU medians"
        )
        require(sum(b < a for a, b in zip(*times)) == 2, "Faster GPU pairs")
    for case, expected in [("confirm", (3, 6, 3, 0)), ("new", (1, 1, 0, 1))]:
        audit = read(case + "-pos-direct.json")
        require(
            tuple(
                audit[k]
                for k in (
                    "windows",
                    "direct_sums",
                    "windows_above",
                    "decision_differences_in_two_estimates",
                )
            )
            == expected,
            "Direct audit",
        )


def check_resolution():
    pair = read("pair-sweep.json")
    require(pair["checks"] == 16 and pair["cases_per_duration"] == 512, "Direct checks")
    for blocks, expected in [(125, [0, 3, 3]), (250, [308, 307, 497])]:
        grid = pair["results"][str(blocks)]
        table = np.asarray(grid["offsets"])
        require(
            table.shape == (32, 3)
            and np.array_equal(table.sum(axis=0), expected)
            and expected == grid["sums"]
            and np.array_equal(table.min(axis=0), grid["minimum"]),
            "Tone totals",
        )
        require(
            all(0 <= max(a, b) <= u <= min(a + b, 16) for a, b, u in table), "Overlap"
        )
    for name in ["on_grid", "off_grid"]:
        cases = read(name + ".json")
        require(
            len(cases["trials"]) == 8
            and cases["separation_hz"] == 2929687.5 / 65536000,
            "Tone design",
        )
        for row in cases["trials"]:
            ok = row["depth_db"] is not None and row["depth_db"] >= 6
            require(
                ok == row["resolved"] == (row["blocks"] == 250 and name == "on_grid"),
                "Valley",
            )


def check_bands():
    data = read("blind.json")
    check_blind(data)
    for tag in ("control", "injected"):
        for clock in ("projection_s", "full_grid_s"):
            values = [band[tag][clock] for band in data["bands"]]
            require(
                min(values) > 0
                and statistics.median(values)
                == data["summary"][tag][clock + "_median"],
                "Band timings",
            )
    samples = np.random.default_rng(18120409).integers(0, 8, (5000, 8))
    for end in ("prefix", "extended", "full"):
        rows = [band["injected"][end] for band in data["bands"]]
        for method in ("projected", "exhaustive", "combined"):
            increase = np.array([r[method] - r["previous"] for r in rows])
            interval = np.percentile(
                increase[samples].sum(axis=1) * 100 / 512, [2.5, 97.5]
            )
            require(
                np.allclose(
                    interval,
                    data["summary"]["injected"][end][method + "_gain_pp_95"],
                    rtol=0,
                    atol=1e-10,
                ),
                "Band interval",
            )


def check_counts():
    data = read("counts.json")
    cases = data["cases"]
    old = read("../2026-12-17/halfstep/complete.json")
    groups = read("groups250.json")
    t = 131072000 / 2929687.5
    require(
        math.isclose(t, data["duration_s"])
        and math.isclose(1 / t, data["bin_hz"])
        and math.isclose(1 / t**2, data["step_hz_s"]),
        "Time and spacing",
    )
    check = read("tail-check.json")
    q = data["threshold"]
    b = 2 * (12800 - 1)

    def risk(v):
        return (
            321
            * 131072000
            * math.exp(-b * math.log1p(v / 12800))
            * (1 + b * v / (12800 + v))
        )

    require(
        data["trials"] == 321 * 131072000
        and q == check["cut"]
        and risk(q) <= 0.01 < risk(q - 1e-8)
        and math.isclose(check["forward"], risk(q), rel_tol=1e-12),
        "Trial count or threshold",
    )
    for k, n in [("confirm-neg", 159), ("new-neg", 143), ("third", 142), ("data", 234)]:
        row = cases[k]
        require(
            row["before"] == row["after"] == n and row["added"] == row["lost"] == 0,
            "Control count",
        )
        require(row["crossings"] == (18 if k == "data" else 0), "Strict events")
    require(cases["data"]["original_priorities"] == 138, "Priorities")
    draws = np.random.default_rng(17124232).integers(0, 16, (5000, 16))
    for k in ["confirm", "new"]:
        name = k + "-pos"
        row = cases[name]
        ref = old[k]["trial"]["with_refit"]
        require(
            row["before"] == ref["flags"]
            and row["before"] + row["added"] == row["after"]
            and row["outside_before"] == row["outside_after"] == ref["outside"]
            and row["lost"] == 0,
            "Selection",
        )
        for end in ["prefix", "extended", "full"]:
            for key, denom in [("all", 4096), ("weak", 1024)]:
                old_count = row[end]["before"][key]
                if end != "full":
                    require(old_count == ref[end][key], "Replayed baseline")
                g = groups[name][end][key]
                a, before = np.array(g["after"]), np.array(g["before"])
                require(
                    len(a) == len(before) == 16
                    and before.sum() == old_count
                    and np.all(a >= before)
                    and np.all((0 <= before) & (a <= denom // 16)),
                    "Group size",
                )
                prefix = "weak_" if key == "weak" else ""
                final = row[end]["with_refit"]
                require(
                    old_count <= row[end]["strict"][key] <= final[key] == a.sum()
                    and final["lost"] == 0
                    and final[prefix + "gain"] == a.sum() - old_count,
                    "Paired retention",
                )
                require(
                    g["strict_alone"] + g["replacement_lost"]
                    == row[end]["strict"][key],
                    "Replacement",
                )
                bounds = np.quantile(
                    ((a - before) * 16 / denom)[draws].mean(axis=1) * 100,
                    [0.025, 0.975],
                )
                require(
                    np.allclose(
                        bounds, final[prefix + "gain_pp_95"], atol=1e-10, rtol=0
                    ),
                    "Paired interval",
                )
                print(k, end, key, old_count, int(a.sum()), bounds)
        require(cases[k + "-neg"]["prefix"]["with_refit"]["all"] == 0, "Null matches")
    spot = read("spot.json")
    require(
        spot["checked"] == 6 and spot["threshold_disagreements"] == 0, "Direct sums"
    )


if __name__ == "__main__":
    check_storage()
    check_gpu()
    check_resolution()
    check_counts()
    check_bands()
    print("Aggregate checks passed")
