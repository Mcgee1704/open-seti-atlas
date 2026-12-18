"""Exploratory direct check of disagreements that affect strict thresholds."""

import numpy as np
from extension import WIDTH
from paired250 import threshold
from physical250 import direct


def resolve(raw, pair, mean):
    score = pair[:, 0]
    disagreement = (pair[0, 1:] != pair[1, 1:]).any(axis=0)
    selected = np.flatnonzero(
        (score > threshold()).any(axis=0)
        & (disagreement | ((score > threshold()).sum(axis=0) == 1))
    )
    checks = passing = changes = 0
    worst = 0.0
    for j in selected:
        points = {}
        for fit in pair:
            k = int(2 * WIDTH * j + fit[1, j])
            step = int(fit[2, j])
            if (k, step) not in points:
                points[k, step] = direct(raw, k, step) / mean[j]
                checks += 1
            exact = points[k, step]
            changes += int((fit[0, j] > threshold()) != (exact > threshold()))
            worst = max(worst, abs(exact - fit[0, j]))
        passing += int(max(points.values()) > threshold())
    return {
        "windows": len(selected),
        "direct_sums": checks,
        "windows_above": passing,
        "decision_differences_in_two_estimates": changes,
        "max_abs_error": worst,
    }
