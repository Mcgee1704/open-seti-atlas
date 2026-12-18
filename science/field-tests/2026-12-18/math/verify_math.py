"""Recompute the aggregate audit using Python, NumPy and published tables."""

import csv
import json
import math
import sys
from collections import Counter
from itertools import combinations, product
from pathlib import Path
from statistics import median

import numpy as np

HERE = Path(__file__).resolve().parent
SCANS = [f"{k:04d}" for k in range(45, 51)]


def read(path):
    return json.loads(path.read_bytes())


def rows(path):
    with path.open(newline="", encoding="utf-8") as src:
        yield from csv.DictReader(src)


def require(ok, label):
    if not ok:
        raise ValueError(label)


def close(x, y, label):
    require(np.allclose(x, y, rtol=1e-10, atol=1e-12), label)


def durations(m, controls, dense):
    require(m["blocks"] == [80, 125] and m["rates"] == [33, 81], "Unexpected trial")
    for count, templates in zip(m["blocks"], m["rates"], strict=True):
        n = count * 524288
        duration = n / m["samples_per_second"]
        step = 1 / duration**2
        print(
            f"{count} blocks, {duration:.9f} s, {1 / duration:.9f} Hz, "
            f"{step:.10f} Hz/s per step, max |drift| {templates // 2 * step:.9f} Hz/s"
        )
    width = n // m["windows"]
    trials = n * templates
    require(width == 6400 and controls["tests"] == trials == 5308416000, "Long grid")
    require(controls["cutoff"] == dense["cutoff"], "Threshold mismatch")
    b = 2 * (width - 1)

    def risk(q):
        return trials * math.exp(-b * math.log1p(q / width)) * (1 + b * q / (width + q))

    t = controls["cutoff"]
    close(risk(t), controls["bound"], "Single-grid bound")
    require(risk(t) <= controls["alpha"] < risk(t - 1e-8), "Upward rounding")
    print(
        f"Half step {0.5 / duration:.9f} Hz, strict bound per long grid {risk(t):.13f}"
    )


def injections(old, measurements, controls, dense):
    totals = [
        measurements["trials_per_background"],
        measurements["weak_per_background"],
    ]
    require(totals == [4096, 1024], "Injection denominators")
    groups = read(HERE / "groups.json")
    rng = np.random.default_rng(17124232)
    samples = rng.integers(16, size=(5000, 16))
    require(set(groups) == {"confirm", "new"}, "Background labels")
    for name in ["confirm", "new"]:
        a = controls[name]
        b = dense[name]
        require(
            a["noise"]["short"] == a["noise"]["both"] == b["noise"]["with_refit"],
            "Noise counts",
        )
        require(
            a["windows"]["short"]["outside"]
            == a["windows"]["both"]["outside"]
            == b["trial"]["with_refit"]["outside"],
            "Uninjected windows",
        )
        for horizon in ("prefix", "extended"):
            block = groups[name][horizon]
            both = a[horizon]["both"]
            updated = b["trial"]["with_refit"][horizon]
            require(both["lost"] == updated["lost"] == 0, "Reported loss")
            for category, denom in zip(["all", "weak"], totals, strict=True):
                x = np.array(
                    [block[k][category] for k in ["short", "native", "shifted"]]
                )
                require(
                    x.shape == (3, 16)
                    and x.dtype.kind in "iu"
                    and (x >= 0).all()
                    and (x <= denom // 16).all()
                    and (np.diff(x, axis=0) >= 0).all(),
                    "Group size or monotonicity",
                )
                values = x.sum(axis=1).tolist()
                require(
                    values
                    == [
                        a[horizon]["short"][category],
                        both[category],
                        updated[category],
                    ],
                    "Recount differs from full band",
                )
                require(
                    values[:2]
                    == [
                        b["trial"][mode][horizon][category]
                        for mode in ("short", "previous")
                    ],
                    "Different baselines",
                )
                g = np.stack([x[1] - x[0], x[2] - x[1], x[2] - x[0]])
                delta = g.sum(axis=1) * 100 / denom
                boot = g[:, samples].sum(axis=2) * 100 / denom
                ci = np.quantile(boot, [0.025, 0.975], axis=1).T
                key = "total_gain_pp_95" if category == "all" else "weak_gain_pp_95"
                close(ci[0], both[key], "Long resampling")
                close(ci[1], updated[key.removeprefix("total_")], "Shifted resampling")
                if category == "all":
                    require(g[0].sum() == both["gain"], "Long increment")
                require(
                    g[1].sum() == updated["gain" if category == "all" else "weak_gain"],
                    "Shifted increment",
                )
                print(
                    name,
                    horizon,
                    category,
                    values,
                    "native, shifted, cumulative pp",
                    " ".join(
                        f"{v:.3f} [{lo:.3f}, {hi:.3f}]"
                        for v, (lo, hi) in zip(delta, ci, strict=True)
                    ),
                )
    require(
        controls["third_noise"]["both"] == dense["third"]["earlier_count"] == 142
        and dense["third"]["strict_half_crossings"] == 0,
        "Third control",
    )
    require(
        controls["observed"]["short"]
        == controls["observed"]["both"]
        == dense["observed"]["with_refit"]
        == 234,
        "Observed windows",
    )
    sim = read(old / "controls/simulation.json")
    require(len(sim) == 8, "Simulated bands")
    for rule in ["short", "both"]:
        print(
            "Separate 64-window trials",
            rule,
            [sum(b["prefix"][rule][k] for b in sim) for k in ["all", "weak"]],
        )
    for key in ["short", "previous", "with_refit"]:
        print(
            "Fresh neighbour trials",
            key,
            read(old / "halfstep/fresh.json")["exact"][key]["prefix"],
        )


def timing(old, m):
    speed = read(old / "halfstep/speed.json")
    reference = m["timing_33"][0]
    require(
        reference["backend"] == "cpu" and reference["seconds"] == speed["reference_s"],
        "Timing reference",
    )
    seq = speed["runs"]
    require([r["mode"] for r in seq] == [-1, 7, 7, -1, -1, 7], "Timing order")
    for row in seq:
        close(
            sum(row[k] for k in ("read_s", "compute_s", "write_s")),
            row["seconds"],
            "Timing sum",
        )
        require(
            [
                row[k]
                for k in (
                    "events",
                    "combined",
                    "priority",
                    "lost",
                    "added",
                    "marked_window_fit_changes",
                    "different_maxima",
                )
            ]
            == [3499, 234, 138, 0, 0, 0, 1],
            "Timing outcome records",
        )
    before, after = [
        [r["seconds"] for r in seq if r["mode"] == mode] for mode in (-1, 7)
    ]
    close([before, after], speed["times"], "Run labels")
    a, b = median(before), median(after)
    cpu = reference["seconds"]
    ratios = [x / y for x, y in zip(before, after, strict=True)]
    close(
        [a, b, a / b, cpu / b],
        [
            speed[k]
            for k in (
                "previous_s",
                "candidate_s",
                "relative_to_previous",
                "relative_to_cpu",
            )
        ],
        "GPU medians",
    )
    print(
        "GPU medians, ratio of medians, median of ratios, reduction %",
        a,
        b,
        a / b,
        median(ratios),
        100 * (1 - b / a),
    )
    io = read(old / "controls/io.json")
    old_read, new_read = map(
        median, zip(*io["original_candidate_seconds"], strict=True)
    )
    close(
        [old_read, new_read],
        [io["original_median_s"], io["candidate_median_s"]],
        "Read medians",
    )
    print("Read only", old_read, new_read, old_read / new_read)
    print(
        "One CPU / merged GPU median, target s, ideal read s, remaining factor",
        cpu / b,
        cpu / 1000,
        io["input_bytes"] / 600000000,
        b / (cpu / 1000),
    )


def block_test(folder):
    expected = read(folder / "comparison.json")["followup"]
    cross = np.zeros((26, 6), int)
    coverage = set()
    moving = Counter()
    for r in rows(folder / "events.csv"):
        slot = SCANS.index(r["scan"])
        block = int(r["window_id"].split("-b")[1].split("-")[0])
        key = (slot, r["window_id"])
        require(key not in coverage and 0 <= block < 26, "Event identity")
        coverage.add(key)
        if float(r["score"]) > float(r["threshold"]):
            cross[block, slot] += 1
            if float(r["rate_hz_s"]) != 0:
                moving[r["role"]] += 1
    require(len(coverage) == 26 * 32 * 6, "Follow-up coverage")
    counts = np.array([[int(r[s]) for s in SCANS] for r in rows(folder / "counts.csv")])
    require(np.array_equal(cross, counts), "Per-block crossings")
    total = cross.sum(axis=0)
    require(total.tolist() == [expected["counts"][s] for s in SCANS], "Per-scan totals")
    n = len(coverage) // 2
    on, off = int(total[::2].sum()), int(total[1::2].sum())
    require(
        (n, on, off) == (expected["n_per_role"], expected["on"], expected["off"]),
        "Roles",
    )
    signed = cross[:, ::2] - cross[:, 1::2]
    rng = np.random.default_rng(20261217)
    draws = rng.choice(signed.sum(axis=1), size=(20000, 26), replace=True)
    bounds = np.quantile(draws.sum(axis=1) / n, [0.025, 0.975])
    close(bounds, expected["delta_block_interval_95"], "Block interval")
    close((on - off) / n, expected["delta"], "Target minus reference")
    paired = sum(
        sum(maxima[k] for maxima, k in zip(total.reshape(3, 2), choices, strict=True))
        >= on
        for choices in product(range(2), repeat=3)
    )
    unrestricted = sum(sum(v) >= on for v in combinations(total, 3))
    require(
        (paired, unrestricted)
        == (expected["at_least_of_8"], expected["at_least_of_20"]),
        "Scan exchange counts",
    )
    print(
        "GBT",
        on,
        off,
        "per role",
        n,
        "nonzero slopes",
        dict(moving),
        "difference pp",
        100 * (on - off) / n,
        "95% by block",
        bounds * 100,
        "at least observed",
        int(paired),
        "/ 8 and",
        int(unrestricted),
        "/ 20",
    )


def catalogue(folder):
    """Enumerate scan pairs directly in frequency and time from the public peak tables."""
    study = read(folder / "interpretation.json")
    summary = read(folder / "global-pairs.json")
    slots = [[] for _ in SCANS]
    keys = set()
    for section in study["execution"]["pair_sections"]:
        path = folder.parent / section
        meta = read(path / "samples.json")
        for r in rows(path / "events.csv"):
            scan = r["scan"]
            i = SCANS.index(scan)
            window = r["window_id"]
            require((scan, window) not in keys, "Duplicate catalogue entry")
            keys.add((scan, window))
            hit = float(r["score"]) > float(r["threshold"])
            require(
                hit == (r["exceeds"] == "True")
                and float(r["threshold"]) == 5.359151704977687,
                "Classification",
            )
            if not hit:
                continue
            h = meta[scan]["header"]
            dt = float(h["tsamp"])
            offset = float(r["offset_bin_at_scan_midpoint"])
            rate = float(r["rate_hz_s"])
            mid = (int(r["start_row"]) + int(r["duration_rows"]) / 2) * dt
            time = (h["tstart"] - 61027) * 86400 + mid
            frequency = (float(r["center_mhz"]) - 7100) * 1e6 + offset * float(
                r["df_hz"]
            )
            frequency += rate * (mid - h["shape"][0] * dt / 2)
            slots[i].append((time, frequency, rate, section == folder.name, window))
    require(
        len(keys) == 6 * summary["windows"] == 6 * len({k[1] for k in keys}),
        "Incomplete windows",
    )
    require(sum(map(len, slots)) == study["catalogue"]["crossings"], "Total marks")
    records = [np.array([entry[:4] for entry in v]).T for v in slots]
    totals = Counter()
    matches = []
    modes = ["midpoint", "linear"]
    for i, j in combinations(range(6), 2):
        t, f, v, current = records[i][:, :, None]
        u, g, w, other = records[j]
        recent = (current + other) > 0
        roles = "".join(sorted("ON" if k % 2 == 0 else "OFF" for k in (i, j)))
        totals[roles + "-new"] += int(recent.sum())
        totals[roles + "-prior"] += int(recent.size - recent.sum())
        keep = np.abs(v - w) <= 0.1000001
        for mode in modes:
            residual = g - f
            if mode == "linear":
                residual -= (u - t) * v
            for p, q in zip(
                *np.nonzero(keep & (np.abs(residual) <= summary["threshold_hz"])),
                strict=True,
            ):
                matches.append(
                    (
                        mode,
                        SCANS[i],
                        slots[i][p][-1],
                        SCANS[j],
                        slots[j][q][-1],
                        bool(recent[p, q]),
                    )
                )
    require(totals == summary["comparisons_per_mode"], "Pair denominators")
    reported = [
        (
            m["mode"],
            m["first"]["scan"],
            m["first"]["window"],
            m["second"]["scan"],
            m["second"]["window"],
            m["involves_new"],
        )
        for m in summary["matches"]
    ]
    require(Counter(matches) == Counter(reported), "Match identities")
    print(
        "All scan windows",
        len(keys),
        "comparisons per hypothesis",
        sum(totals.values()),
        "including new",
        sum(n for key, n in totals.items() if key.endswith("-new")),
        "match records",
        len(matches),
        "distinct pairs",
        len({x[1:5] for x in matches}),
        "new",
        sum(x[-1] for x in matches),
    )


def beams(folder):
    reference = read(folder / "beam-check.json")["held_out"]
    scans = {}
    for item in rows(folder / "holdout/ata-events.csv"):
        a = scans.setdefault(item["scan"], np.full((2, 81), -np.inf))
        pos = int(item["anchor_offset_bins"])
        require(pos % 12 == 0 and abs(pos) <= 480, "Control offsets")
        key = int(item["target_beam"]), pos // 12 + 40
        a[key] = max(a[key], float(item["margin"]))
    series = np.stack([scans[k] for k in sorted(scans)])
    require(series.shape == (35, 2, 81) and np.isfinite(series).all(), "ATA coverage")
    cutoff = np.partition(series, -4, axis=2)[:, :, -4]
    marked = (series >= cutoff[:, :, None]).astype(int)
    require(np.all(marked.sum(axis=2) == 4), "Top-four ambiguity")
    groups = (marked[:, 0] - marked[:, 1]).reshape(7, 5, 81).sum(axis=1)
    delta = groups[:, 40].sum()
    swaps = np.asarray(list(product([1, -1], repeat=7))) @ groups
    anchor = int((swaps[:, 40] >= delta).sum())
    anywhere = int((swaps.max(axis=1) >= delta).sum())
    require(
        (marked[:, :, 40].sum(axis=0).tolist(), anchor, anywhere)
        == (
            reference["top_counts"],
            reference["at_least_at_anchor"],
            reference["at_least_any_position"],
        ),
        "ATA group swaps",
    )
    print(
        "ATA top four",
        marked[:, :, 40].sum(axis=0),
        "anchor",
        anchor,
        "anywhere",
        anywhere,
        "assignments",
        len(swaps),
    )


def main(science):
    old = science / "field-tests/2026-12-17"
    discovery = science / "discovery/followups/2026-12-17"
    measurements = read(old / "measurements.json")
    controls = read(old / "controls/full.json")
    dense = read(old / "halfstep/complete.json")
    durations(measurements, controls, dense)
    injections(old, measurements, controls, dense)
    timing(old, measurements)
    block_test(discovery)
    catalogue(discovery)
    beams(discovery)
    print("Aggregate arithmetic checks passed.")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[2])
