"""Summarize fresh reduced-bandwidth controls against the direct shifted reference."""

import json
import sys
from pathlib import Path

import numpy as np
from blind import inputs
from extension import read
from neighbours import combine
from score_half import RULES, flags, results


def summarize(field, folder):
    cuts = np.array(read(field / "measurements.json")["replication"]["cuts"][0])
    records = []
    audits = []
    for seed in range(17125300, 17125308):
        _, _, plan = inputs(seed)
        item = {"seed": seed}
        for tag in ("neg", "pos"):
            name = f"{seed}-{tag}"
            audits.append(read(folder / (name + ".json")))
            with np.load(folder / (name + ".npz"), allow_pickle=False) as data:
                for mode, half in (
                    ("exact", data["exact"]),
                    ("approx", combine(data["r128"], data["r512"])),
                ):
                    args = (data["short"], data["long"], half, cuts)
                    counts = results(*args, plan, False)
                    entry = item.setdefault(mode, {})
                    if tag == "neg":
                        entry["noise"] = flags(*args)
                        entry["null"] = {
                            k: v["prefix"]["all"] for k, v in counts.items()
                        }
                    else:
                        entry["trial"] = counts
        records.append(item)
    out = {
        "seeds": records,
        "audit": {"positions": sum(t["positions"] for t in audits)},
    }
    for r in ("128", "512"):
        out["audit"][r] = {
            "max_score_difference": max(t[r]["max"] for t in audits),
            "threshold_differences": sum(
                t[r]["threshold_disagreements"] for t in audits
            ),
            "winner_changes": sum(t[r]["fit_changes"] for t in audits),
        }
    for mode in ("exact", "approx"):
        out[mode] = {}
        for k in RULES:
            totals = {
                term: [
                    sum(i[mode]["trial"][k][term][v] for i in records)
                    for v in ("all", "weak")
                ]
                for term in ("prefix", "extended")
            }
            totals.update(
                {v: sum(i[mode][v][k] for i in records) for v in ("noise", "null")}
            )
            out[mode][k] = totals
    return out


if __name__ == "__main__":
    field, folder, dest = map(Path, sys.argv[1:])
    stats = summarize(field, folder)
    with dest.open("x") as f:
        print(json.dumps(stats, indent=2, allow_nan=False), file=f)
    print(stats["audit"], stats["exact"], stats["approx"])
