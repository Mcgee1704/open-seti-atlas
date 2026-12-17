"""Write the original tables with vectorized arithmetic and native CSV scalars."""

import csv

import numpy as np
from detection import overlap
from neighbours import require
from reference import GROUPS, UNITS, WINDOW, ZERO, N, T
from review import products
from signals import design
from tiles import ODD


def save(path, names, *columns):
    with path.open("x", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(names.split())
        writer.writerows(
            zip(
                *(
                    x.astype(int).tolist() if x.dtype == bool else x.tolist()
                    for x in columns
                ),
                strict=True,
            )
        )


def export(folder, base, odd):
    scores, locations, steps, masks, priority = products(base)
    review = {"all": overlap(masks), "priority": overlap(priority)}
    ids = np.arange(GROUPS)
    bins = ids * WINDOW + locations.astype(int)
    original = masks.any(axis=0)
    urgent = priority.any(axis=0)
    save(
        folder / "windows.csv",
        "window zero_bin zero_score zero_flag bank_bin bank_drift_hz_s bank_score bank_flag bank_strict union priority_union",
        ids,
        bins[0],
        scores[0],
        masks[0],
        bins[1],
        steps[1] / T**2,
        scores[1],
        masks[1],
        priority[1],
        original,
        urgent,
    )
    order = [ZERO, *[i for i in range(len(UNITS)) if i != ZERO]]
    hits = [base[f"above{i}"] for i in order]
    pos = np.concatenate(hits).astype(np.int64)
    drift = np.repeat(UNITS[order], [len(x) for x in hits])
    save(
        folder / "crossings.csv",
        "drift_step baseband_drift_hz_s bin signed_baseband_hz",
        drift,
        drift / T**2,
        pos,
        np.where(pos < N // 2, pos, pos - N) / T,
    )
    i = odd["peak"].argmax(axis=0)
    add = odd["peak"][i, ids] / base["mean"]
    better = add > scores[1]
    all_scores = np.vstack([scores, np.maximum(scores[1], add)])
    all_bins = np.vstack(
        [bins, np.where(better, ids * WINDOW + odd["at"][i, ids], bins[1])]
    )
    rates = np.where(better, ODD[i], steps[1])
    cal = design()["cal"]
    limits = np.sort(all_scores[:, cal], axis=1)[:, [-21]]
    require(np.isfinite(all_scores).all() and (limits > 0).all(), "Invalid score")
    mask = all_scores > limits
    require(
        np.array_equal(mask[:2], masks) and np.all(urgent <= original),
        "Classification changed",
    )
    combined = mask.any(axis=0)
    dc = (mask & (np.minimum(all_bins, N - all_bins) <= 1)).any(axis=0)
    ratio = (all_scores / limits).max(axis=0)
    chosen = ids[ratio > 1]
    queue = chosen[np.lexsort((chosen, -ratio[chosen]))]
    rank = np.zeros(GROUPS, int)
    rank[queue] = np.arange(1, len(queue) + 1)
    save(
        folder / "ledger.csv",
        "window original original_priority bin_33 rate_33_hz_s score_33 marked_33 combined additional rank_by_score check_dc",
        ids,
        original,
        urgent,
        all_bins[2],
        rates / T**2,
        all_scores[2],
        mask[2],
        combined,
        combined & ~original,
        rank,
        dc,
    )
    np.savez(folder / "maxima.npz", **base, extra=odd["peak"], locations=odd["at"])
    return review, len(pos), len(queue)
