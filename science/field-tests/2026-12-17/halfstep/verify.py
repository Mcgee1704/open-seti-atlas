"""Check the published counters, reference denominators, and timing arithmetic."""

import json
import math
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / name).read_bytes())


def require(ok, why):
    if not ok:
        raise ValueError(why)


def verify():
    speed = read("speed.json")
    cpu = read("../measurements.json")["timing_33"][0]
    require(
        speed["reference_s"] == cpu["seconds"] and cpu["backend"] == "cpu",
        "Timing baseline",
    )
    require(
        speed["screen"]["compared_powers"] == 41943040 * 33
        and speed["screen"]["control_pairs"] == 2,
        "Screen size",
    )
    require(
        speed["screen"]["chosen"] == 7
        and speed["probe"]["mismatches"]["7"] == [0, 0, 0],
        "Device selection",
    )
    require([r["mode"] for r in speed["runs"]] == [-1, 7, 7, -1, -1, 7], "Order")
    for r in speed["runs"]:
        require(
            [
                r[k]
                for k in (
                    "combined",
                    "priority",
                    "events",
                    "lost",
                    "added",
                    "marked_window_fit_changes",
                    "different_maxima",
                )
            ]
            == [234, 138, 3499, 0, 0, 0, 1],
            "Decisions",
        )
        require(
            math.isclose(
                sum(r[k] for k in ("read_s", "compute_s", "write_s")), r["seconds"]
            ),
            "Time components",
        )
    times = [[v["seconds"] for v in speed["runs"] if v["mode"] == m] for m in (-1, 7)]
    old, new = map(statistics.median, times)
    require(
        times == speed["times"]
        and old == speed["previous_s"]
        and new == speed["candidate_s"],
        "Timing medians",
    )
    require(
        old / new == speed["relative_to_previous"]
        and cpu["seconds"] / new == speed["relative_to_cpu"],
        "Ratios",
    )
    writer = read("write.json")
    a, b = [statistics.median(writer[k]) for k in ("original_s", "grouped_s")]
    require(
        [a, b] == writer["medians_s"] and a / b == writer["ratio"], "Write comparison"
    )
    print("First pass in seconds", old, new, "CPU ratio", cpu["seconds"] / new)
    control = read("../controls/full.json")
    for source in ("complete.json", "selected.json"):
        data = read(source)
        require(
            data["cutoff"] == control["cutoff"]
            and data["spot_check"]["threshold_disagreements"] == 0,
            "Threshold",
        )
        require(set(data["observed"].values()) == {234}, "Observation changed")
        require(
            data["third"] == {"earlier_count": 142, "strict_half_crossings": 0},
            "Third control",
        )
        for key in ("confirm", "new"):
            trial = data[key]["trial"]
            check = control[key]
            require(
                set(data[key]["noise"].values()) == {check["noise"]["both"]}
                and max(data[key]["null_matches"].values()) == 0,
                "Control",
            )
            for end in ("prefix", "extended"):
                for name, base in (("short", "short"), ("previous", "both")):
                    for k in ("all", "weak"):
                        require(
                            trial[name][end][k] == check[end][base][k],
                            "Recovery baseline",
                        )
                for name in ("strict_half", "with_refit"):
                    v = trial[name][end]
                    prev = trial["previous"][end]
                    require(
                        v["all"] == prev["all"] + v["gain"]
                        and v["weak"] == prev["weak"] + v["weak_gain"]
                        and v["lost"] == 0,
                        "Recovery totals",
                    )
                    require(
                        v["weak"] <= trial[name]["weak_flags"]
                        and v["all"] <= trial[name]["flags"] - trial[name]["outside"],
                        "More recoveries than flags",
                    )
            print(
                source,
                key,
                trial["with_refit"]["prefix"]["all"],
                trial["with_refit"]["prefix"]["weak"],
            )
    require(
        read("complete.json")["numerics"]["data"]["seconds"]["compared"] == 81 * 10240,
        "Long outputs",
    )
    fresh = read("fresh.json")
    require(
        fresh["approx"] == fresh["exact"]
        and fresh["exact"]["with_refit"]["noise"] == 9,
        "Small control",
    )
    if len(sys.argv) > 1:
        replay = json.loads(Path(sys.argv[1]).read_bytes())
        seeds = replay.pop("seeds")
        require([r["seed"] for r in seeds] == list(range(17125300, 17125308)), "Seeds")
        # SIMD instructions may round the worst-case error differently.
        # All counts and decisions still require exact agreement.
        for r in ("128", "512"):
            delta = replay["audit"][r].pop("max_score_difference")
            ref = fresh["audit"][r].pop("max_score_difference")
            require(math.isclose(delta, ref, abs_tol=0.00005), "Numerical error")
        require(replay == fresh, "Independent small replay")
    print("Aggregate checks passed")


if __name__ == "__main__":
    verify()
