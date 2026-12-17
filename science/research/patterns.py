"""Stage 4. Additional measurements, retaining the primary flag on every row."""

import csv

import numpy as np
from sky import LINE, SCANS, counts, paired, prepare, require, score

FIXED = (
    ("curve", -16, 0),
    ("curve", 16, 0),
    ("step", -16, 24),
    ("step", 16, 24),
    *(("burst", 10, p) for p in (6, 16, 26, 35)),
    *(("pulsed", 8, p) for p in (0, 2, 4, 6)),
    ("energy", 0, 0),
)


def interval(delta, truth):
    # Resample whole recorder blocks, not individual correlated windows.
    b = np.array([t[0] for t in truth])
    blocks = np.unique(b)
    if len(blocks) < 2:
        return None
    acc = np.array([(delta[b == x].sum(), (b == x).sum()) for x in blocks])
    draws = np.random.default_rng(20261217).integers(
        len(blocks), size=(1000, len(blocks))
    )
    sample = acc[draws].sum(axis=1)
    return np.quantile(sample[:, 0] / sample[:, 1], [0.025, 0.975]).tolist()


def evaluate(sets, bank, previous):
    threshold, extra, control = paired(sets, bank)
    _, old, noise = previous
    truth = sets["evaluation"][2]
    all_hits = old | extra
    all_flags = noise | control
    gain = extra & ~old
    return {
        "threshold": threshold,
        "alone": counts(extra, control, truth),
        "union": counts(all_hits, all_flags, truth),
        "gain": int(gain.sum()),
        "gain_ci": interval(gain, truth),
        "more_controls": int((control & ~noise).sum()),
    }, (None, all_hits, all_flags)


def sweep(
    section, groups, dest, guard, bank, threshold, filename, shape_threshold=None
):
    totals = {
        "windows": 0,
        "primary_kept": 0,
        "extra_windows": 0,
        "additional_only": 0,
        "new_on": 0,
        "new_off": 0,
    }
    expected = {
        (s, k): r
        for g in groups.values()
        for s, r in g.items()
        if (k := r["key"]) in section.meta[s]["windows"]
        and r["url"] == section.meta[s]["header"]["url"]
    }
    require(len(expected) == len(SCANS) * len(section.keys), "Missing primary rows")
    with (dest / filename).open("x", newline="") as f:
        out = csv.writer(f)
        out.writerow(
            [
                "id",
                "primary",
                "auxiliary",
                *(
                    f"{name}_{a}_{b}_{metric}"
                    for name, a, b in bank
                    for metric in ("score", "bin")
                ),
            ]
        )
        for b, keys in section.blocks.items():
            for s in SCANS:
                guard()
                z = prepare(section.data(s, b))
                results = [score(z, m) for m in bank]
                for i, k in enumerate(keys):
                    r = expected.pop((s, k))
                    require(
                        r["sha256"] == section.meta[s]["windows"][k]["sha256"],
                        "Wrong measurement",
                    )
                    values = [(float(v[i]), int(j[i]) - 512) for v, j in results]
                    require(all(np.isfinite(v) for v, j in values), "Nonfinite score")
                    flag = (
                        None
                        if threshold is None
                        else int(
                            max(v for v, j in values) > threshold
                            or (
                                shape_threshold is not None
                                and max(v for v, j in values[:-1]) > shape_threshold
                            )
                        )
                    )
                    out.writerow(
                        [
                            r["uid"],
                            r["marked"],
                            flag,
                            *(x for pair in values for x in pair),
                        ]
                    )
                    totals["windows"] += 1
                    totals["primary_kept"] += r["marked"]
                    if flag:
                        totals["extra_windows"] += 1
                        if not r["marked"]:
                            totals["additional_only"] += 1
                            totals["new_" + r["role"].lower()] += 1
    require(not expected, "Unprocessed rows")
    section.unchanged()
    return totals


def explore(section, groups, dest, sets, base, guard):
    result = {"status": base["status"]}
    combined = None
    if base["status"] == "checked":
        comparison, combined = evaluate(sets, FIXED, paired(sets, LINE))
        result["pooled"] = comparison
        shapes, combined = evaluate(sets, FIXED[:-1], combined)
        result.update(shapes)
    result["measured"] = sweep(
        section,
        groups,
        dest,
        guard,
        FIXED,
        result.get("pooled", {}).get("threshold"),
        "patterns.csv",
        result.get("threshold"),
    )
    return result, combined
