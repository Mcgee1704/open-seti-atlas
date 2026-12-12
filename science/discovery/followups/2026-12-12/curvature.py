"""Look for a small, constant change in drift rate over the observing cadence."""

import numpy as np
from lines import normalize, search

CURVATURES = np.r_[np.arange(-24, 0), np.arange(1, 25)] * 0.000005
RATES = np.arange(-50, 51) * 0.005


def scan_curves(power, seconds, df):
    z = normalize(power)
    counts = [0, 0]
    best = [None, None]
    for curvature in CURVATURES:
        trial = search(z, seconds, df, RATES, curvature=curvature)
        for i, r in enumerate(trial):
            counts[i] += r["passing_templates"]
            template = r["best_template"]
            key = (bool(r["passing_templates"]), template["margin"])
            if best[i] is None or key > best[i][0]:
                best[i] = (key, dict(**template, curvature_hz_s2=float(curvature)))
    return {
        role: dict(passing_templates=counts[i], best_template=best[i][1])
        for i, role in enumerate(("target", "swapped"))
    }


def challenge_curves(power, seconds, df, dt, channel):
    from injections import inject

    rng = np.random.default_rng(20261214 + channel)
    rate = float(rng.uniform(-0.15, 0.15))
    curvature = float(rng.choice([-1, 1]) * rng.uniform(0.000065, 0.00011))
    offset = float(rng.integers(-300, 301)) + 0.37
    injected = inject(power, seconds, df, dt, rate, offset, 4.0, curvature=curvature)
    curves = scan_curves(injected, seconds, df)["target"]
    lines = search(normalize(injected), seconds, df)[0]
    result = {}
    for name, r in [("curve", curves), ("line", lines)]:
        fit = r["best_template"]
        error = (
            fit["offset_bin"]
            - offset
            + (
                (fit["rate_hz_s"] - rate) * seconds
                + 0.5 * (fit.get("curvature_hz_s2", 0.0) - curvature) * seconds**2
            )
            / df
        )
        result[name] = bool(r["passing_templates"] and abs(error).max() <= 2)
    return dict(
        rate_hz_s=rate,
        curvature_hz_s2=curvature,
        offset_bin=offset,
        amplitude=4.0,
        recovered=result,
    )
