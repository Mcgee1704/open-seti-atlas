"""Check individual simulation totals before accepting any pooled headline."""

import json
import sys
from pathlib import Path


def require(ok, why):
    if not ok:
        raise ValueError(why)


def read(path):
    return json.loads(path.read_bytes())


def check_small(data, ref):
    rows = data["seeds"]
    require(
        [r["seed"] for r in rows] == list(range(17125300, 17125308)),
        "Expected eight paired tests",
    )
    for kind in ["exact", "approx"]:
        for rule, target in ref[kind].items():
            require(target == data[kind][rule], "Reference mismatch")
            values = [r[kind] for r in rows]
            for metric in ["noise", "null"]:
                parts = [v[metric][rule] for v in values]
                require(
                    all(type(x) is int and 0 <= x <= 64 for x in parts)
                    and sum(parts) == target[metric],
                    "Invalid control counts",
                )
            for end in ["prefix", "extended"]:
                records = [v["trial"][rule] for v in values]
                for r in records:
                    a, b = r[end]["all"], r[end]["weak"]
                    require(
                        type(a) is type(b) is int
                        and 0 <= b <= min(a, 16)
                        and a <= r["flags"] <= 64
                        and a - b <= 48
                        and b <= r["weak_flags"] <= 16,
                        "Invalid per-band count",
                    )
                sums = [sum(r[end][k] for r in records) for k in ["all", "weak"]]
                require(sums == target[end], "Per-band counts disagree with total")


def check_blind(data):
    rows = data["bands"]
    require(
        [r["seed"] for r in rows] == list(range(18120400, 18120408)), "Band coverage"
    )
    for tag in ["control", "injected"]:
        summary = data["summary"][tag]
        for metric in ["flags", "prefix", "extended", "full"]:
            for key in ["short", "previous", "projected", "exhaustive", "combined"]:
                parts = [r[tag][metric][key] for r in rows]
                require(
                    all(type(x) is int and 0 <= x <= 64 for x in parts), "Band size"
                )
                require(sum(parts) == summary[metric][key], "Wrong totals")
            for r in rows:
                v = r[tag][metric]
                require(
                    0
                    <= v["short"]
                    <= v["previous"]
                    <= min(v["projected"], v["exhaustive"])
                    and max(v["projected"], v["exhaustive"]) <= v["combined"] <= 64,
                    "Dropped result",
                )
                if metric != "flags":
                    require(
                        v["projected"] + v["missed_by_projection"]
                        == v["combined"]
                        == v["exhaustive"] + v["unique_to_projection"],
                        "Wrong differences",
                    )
                    require(
                        all(v[k] <= r[tag]["flags"][k] for k in r[tag]["flags"]),
                        "Unflagged localization",
                    )
            if metric != "flags":
                for key in ("missed_by_projection", "unique_to_projection"):
                    require(
                        sum(r[tag][metric][key] for r in rows) == summary[metric][key],
                        "Difference total",
                    )
        for k in [
            "full_only",
            "projected_only",
            "both",
            "different_winner",
            "disagreements",
            "empty",
        ]:
            require(
                sum(r[tag][k] for r in rows) == summary[k], "Missing numerical checks"
            )


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    if len(sys.argv) > 1:
        check_small(
            read(Path(sys.argv[1])),
            read(here.parent / "2026-12-17/halfstep/fresh.json"),
        )
        print("Earlier replay agrees at both horizons")
    else:
        check_blind(read(here / "blind.json"))
        print("All eight bands agree")
