"""Keep prior localizations and test supplemental long fits and flags."""

import math

import numpy as np
from extension import BINS, RATIO, WIDTH, ensure
from replicate import SHORT, localize

TESTS = BINS * 81
ALPHA = 0.01
METHODS = ("short", "refit", "strict", "both", "union")


def match(x, cut, plan, length, end):
    return localize(x, cut[:, None], SHORT * length, plan, SHORT * end).ravel()


def bound(score):
    b = 2 * (WIDTH - 1)
    r = score / WIDTH
    return TESTS * math.exp(-b * math.log1p(r)) * (1 + b * r / (1 + r))


def cutoff():
    lo, hi = 0.0, 64.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if bound(mid) > ALPHA:
            lo = mid
        else:
            hi = mid
    return math.ceil(hi * 1e8) / 1e8


def selected(x, cut):
    return (x[0] > np.asarray(cut)[:, None]).any(axis=0)


def masks(short, extended, a, b):
    ensure(
        short.shape[:2] == (3, 3) and extended.shape == (3, 2, short.shape[-1]),
        "Unexpected fits",
    )
    ensure(np.isfinite(short).all() and np.isfinite(extended).all(), "Nonfinite fits")
    ensure(
        np.shape(a) == (3,)
        and np.shape(b) == (2,)
        and np.isfinite(a).all()
        and np.isfinite(b).all(),
        "Invalid cuts",
    )
    s = selected(short, a)
    strict = extended[0, 1] > cutoff()
    union = s | selected(extended, b)
    ensure((strict <= union).all(), "Strict selection outside union")
    return dict(zip(METHODS, (s, s, s | strict, s | strict, union), strict=True))


def flags(short, extended, a, b):
    return {k: int(v.sum()) for k, v in masks(short, extended, a, b).items()}


def bootstrap(extra, weak):
    groups = extra[weak].reshape(16, -1).mean(axis=1)
    sample = np.random.default_rng(17124232).integers(0, 16, (5000, 16))
    return np.quantile(groups[sample].mean(axis=1) * 100, [0.025, 0.975]).tolist()


def trial(pos, long, a, b, plan, interval=True):
    weak = plan["amp"].ravel() == 0.0003
    flag = selected(pos, a)[plan["target"].ravel()]
    results = {"flagged": int(flag.sum()), "weak_flagged": int(flag[weak].sum())}
    counts = {}
    for key, mask in masks(pos, long, a, b).items():
        target = mask[plan["target"].ravel()]
        counts[key] = {
            "total": int(mask.sum()),
            "targets": int(target.sum()),
            "weak_targets": int(target[weak].sum()),
            "outside": int(mask.sum() - target.sum()),
        }
    results["windows"] = counts
    for horizon, end in (("prefix", 1.0), ("extended", RATIO)):
        old = match(pos, a, plan, 1.0, end)
        accepted = match(long, b, plan, RATIO, end)
        # One estimate, the winner of the complete long drift grid.
        fit = match(long[:, 1:], np.array([0.0]), plan, RATIO, end) & flag
        strict = match(long[:, 1:], np.array([cutoff()]), plan, RATIO, end)
        hits = [old, old | fit, old | strict, old | strict | fit, old | accepted]
        counts = {}
        for label, h in zip(METHODS, hits, strict=True):
            ensure((old <= h).all(), "Lost old fit")
            extra = h & ~old
            rec = {
                "all": int(h.sum()),
                "weak": int(h[weak].sum()),
                "gain": int(extra.sum()),
                "lost": int((old & ~h).sum()),
            }
            if interval:
                rec["weak_gain_pp_95"] = bootstrap(extra, weak)
                rec["total_gain_pp_95"] = bootstrap(extra, slice(None))
            counts[label] = rec
        results[horizon] = counts
    return results
