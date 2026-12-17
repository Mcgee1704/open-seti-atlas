"""Fit additional half-bin neighbours without changing earlier flags or fits."""

import numpy as np
from extension import RATIO
from neighbours import require
from scoring import bootstrap, cutoff, match, selected

RULES = ("short", "previous", "strict_half", "with_refit")


def flag_masks(short, long, half, cuts):
    require(
        short.shape == (3, 3, half.shape[1])
        and long.shape == (3, 2, half.shape[1])
        and half.shape[0] == 3,
        "Fit geometry",
    )
    require(
        all(np.isfinite(v).all() for v in (short, long, half, cuts)), "Invalid scores"
    )
    base = selected(short, cuts)
    previous = base | (long[0, 1] > cutoff())
    shifted = previous | (half[0] > cutoff())
    return base, previous, shifted, shifted


def flags(short, long, half, cuts):
    return {
        k: int(v.sum())
        for k, v in zip(RULES, flag_masks(short, long, half, cuts), strict=True)
    }


def results(short, long, half, cuts, plan, full):
    targets = plan["target"].ravel()
    require(
        len(np.unique(targets)) == len(targets)
        and targets.min() >= 0
        and targets.max() < half.shape[1],
        "Target assignment",
    )
    weak = plan["amp"].ravel() == 0.0003
    masks = flag_masks(short, long, half, cuts)
    first = masks[0][targets]
    rows = {}
    for i, rule in enumerate(RULES):
        mask = masks[i]
        rows[rule] = {
            "flags": int(mask.sum()),
            "outside": int(mask.sum() - mask[targets].sum()),
            "weak_flags": int(mask[targets][weak].sum()),
        }
    for horizon, end in (("prefix", 1), ("extended", RATIO)):

        def localized(fit, cut, end=end):
            return match(fit, np.array([cut]), plan, RATIO, end)

        old = match(short, cuts, plan, 1, end)
        # A long estimate below threshold is permitted only on old flags.
        previous = (
            old | localized(long[:, 1:], cutoff()) | (first & localized(long[:, 1:], 0))
        )
        strict = previous | localized(half[:, None, :], cutoff())
        refit = strict | (first & localized(half[:, None, :], 0))
        for i, hits in enumerate((old, previous, strict, refit)):
            require(
                (hits <= masks[i][targets]).all() and (old <= hits).all(),
                "Coverage violation",
            )
            rec = {"all": int(hits.sum()), "weak": int(hits[weak].sum())}
            if i >= 2:
                extra = hits & ~previous
                rec.update(
                    gain=int(extra.sum()),
                    weak_gain=int(extra[weak].sum()),
                    lost=int((previous & ~hits).sum()),
                )
                if full:
                    rec["gain_pp_95"] = bootstrap(extra, slice(None))
                    rec["weak_gain_pp_95"] = bootstrap(extra, weak)
            rows[RULES[i]][horizon] = rec
    return rows
