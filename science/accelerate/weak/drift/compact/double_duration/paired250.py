"""Paired localization and control counts for a supplemental longer fit."""

import math

import numpy as np
from extension import BINS, RATIO, WIDTH, ensure
from score_half import flag_masks
from scoring import bootstrap, cutoff, match

DURATION = 2 * RATIO
L = 2 * WIDTH
FAMILY = 2 * BINS * 321
ALPHA = 0.01


def bound(t):
    b = 2 * (L - 1)
    return FAMILY * math.exp(-b * math.log1p(t / L)) * (1 + b * t / (L + t))


def threshold():
    lo, hi = 0.0, 64.0
    for _ in range(60):
        m = (lo + hi) / 2
        if bound(m) > ALPHA:
            lo = m
        else:
            hi = m
    return math.ceil(hi * 1e8) / 1e8


def compare(short, long, half, extra, cuts, plan=None):
    ensure(
        extra.shape == half.shape and np.isfinite(extra).all(),
        "Invalid supplemental tracks",
    )
    initial, _, _, prior = flag_masks(short, long, half, cuts)
    strict = extra[0] > threshold()
    final = prior | strict
    result = {
        "before": int(prior.sum()),
        "crossings": int(strict.sum()),
        "after": int(final.sum()),
        "added": int((final & ~prior).sum()),
        "lost": int((prior & ~final).sum()),
    }
    if plan is None:
        return result
    targets = plan["target"].ravel()
    weak = plan["amp"].ravel() == 0.0003
    ensure(
        len(np.unique(targets)) == len(targets) == 4096 and weak.sum() == 1024,
        "Injection design",
    )
    result.update(
        outside_before=int(prior.sum() - prior[targets].sum()),
        outside_after=int(final.sum() - final[targets].sum()),
        weak_flags_before=int(prior[targets][weak].sum()),
        weak_flags_after=int(final[targets][weak].sum()),
    )
    for name, end in [("prefix", 1.0), ("extended", RATIO), ("full", DURATION)]:

        def local(v, limit, span=RATIO, end=end):
            return match(v[:, None], np.array([limit]), plan, span, end)

        first = initial[targets]
        old = match(short, cuts, plan, 1.0, end)
        for v in [long[:, 1], half]:
            old |= local(v, cutoff()) | (first & local(v, 0))
        crossing = local(extra, threshold(), DURATION)
        aug = old | crossing
        combined = aug | (first & local(extra, 0, DURATION))
        row = {}
        for key, hits, flags in [
            ("before", old, prior),
            ("strict", aug, final),
            ("with_refit", combined, final),
        ]:
            ensure(
                (hits <= flags[targets]).all() and (old <= hits).all(),
                "Coverage violation",
            )
            record = {"all": int(hits.sum()), "weak": int(hits[weak].sum())}
            if key != "before":
                added = hits & ~old
                record.update(
                    gain=int(added.sum()),
                    weak_gain=int(added[weak].sum()),
                    lost=int((old & ~hits).sum()),
                    gain_pp_95=bootstrap(added, slice(None)),
                    weak_gain_pp_95=bootstrap(added, weak),
                )
            row[key] = record
        result[name] = row
    return result


def verify_previous(key, row, previous):
    if key == "data":
        ensure(row["before"] == previous["observed"]["with_refit"], "Old sky flags")
        return
    name, side = key.split("-")
    source = previous[name]
    if side == "neg":
        ensure(
            row["before"] == source["noise"]["with_refit"]
            and row["prefix"]["before"]["all"] == source["null_matches"]["with_refit"],
            "Old noise",
        )
        return
    ref = source["trial"]["with_refit"]
    ensure(
        row["before"] == ref["flags"]
        and row["outside_before"] == ref["outside"]
        and row["weak_flags_before"] == ref["weak_flags"],
        "Old flags",
    )
    for label in ("prefix", "extended"):
        for stat in ("all", "weak"):
            ensure(row[label]["before"][stat] == ref[label][stat], "Old recovery")
