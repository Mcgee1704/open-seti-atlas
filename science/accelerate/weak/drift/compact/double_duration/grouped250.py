"""Paired group counts on both trajectories, including the cost of replacement."""

import numpy as np
from extension import RATIO, ensure
from paired250 import DURATION, threshold
from scoring import cutoff, match, selected


def paired(short, long, half, extra, cuts, plan, result):
    ids = plan["target"].ravel()
    weak = plan["amp"].ravel() == 0.0003
    first = selected(short, cuts)
    previous_quality = np.maximum.reduce(
        [
            (short[0] / cuts[:, None]).max(axis=0),
            long[0, 1] / cutoff(),
            half[0] / cutoff(),
        ]
    )
    quality = np.maximum(previous_quality, extra[0] / threshold())

    def preview(scores):
        order = np.lexsort((ids, -scores[ids]))[:100]
        ensure((scores[ids[order]] > 1).all(), "Insufficient flags")
        chosen = np.zeros(len(ids), dtype=bool)
        chosen[order] = True
        return chosen

    old_budget = preview(previous_quality)
    new_budget = preview(quality)
    summary = {}
    for label, end in [("prefix", 1.0), ("extended", RATIO), ("full", DURATION)]:

        def fit(v, q, span, end=end):
            data = v.copy()
            data[0, (data[0] <= q) & ~first] = 0.0
            return match(data[:, None], np.array([0.0]), plan, span, end)

        earlier = (
            match(short, cuts, plan, 1.0, end)
            | fit(long[:, 1], cutoff(), RATIO)
            | fit(half, cutoff(), RATIO)
        )
        alone = match(extra[:, None], np.array([threshold()]), plan, DURATION, end)
        now = earlier | fit(extra, threshold(), DURATION)
        ensure((earlier <= now).all(), "Lost earlier fit")
        horizon = {}
        for name, keep in [("all", np.ones_like(weak)), ("weak", weak)]:

            def group(mask, keep=keep):
                return (keep & mask).reshape(16, -1).sum(axis=1).tolist()

            a = group(earlier)
            b = group(now)
            ensure(
                sum(a) == result[label]["before"][name]
                and sum(b) == result[label]["with_refit"][name],
                "Independent count disagreement",
            )
            horizon[name] = {
                "before": a,
                "after": b,
                "replacement_lost": int((keep & earlier & ~alone).sum()),
                "strict_alone": int((keep & alone).sum()),
                "review_previous": int((keep & old_budget & earlier).sum()),
                "review_updated": int((keep & new_budget & now).sum()),
                "review_lost": int(
                    (keep & old_budget & earlier & ~(now & new_budget)).sum()
                ),
            }
        summary[label] = horizon
    return summary
