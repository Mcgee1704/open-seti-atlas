"""Fit each track with the first two pairs and predict the final pair's frequency."""

import numpy as np
from lines import OFFSETS, RATES, normalize, template_scores


def neighbor_peak(reference):
    return np.maximum.reduce((reference[:-2], reference[1:-1], reference[2:]))


def predict(power, times, df):
    z = normalize(power)
    fits = [None, None]
    for rate in RATES:
        shifts = np.rint(rate * times[:4] / df).astype(int)
        score = template_scores(z[:4], shifts)
        for role in (0, 1):
            weak = score[role::2, 1:-1].min(axis=0)
            ref = neighbor_peak(score[1 - role :: 2].max(axis=0))
            merit = weak - np.maximum(0, ref)
            k = int(np.argmax(merit))
            if fits[role] is None or merit[k] > fits[role]["train_margin"]:
                fits[role] = dict(
                    rate_hz_s=float(rate),
                    offset_bin=int(OFFSETS[k]),
                    train_margin=float(merit[k]),
                    weakest_train_target=float(weak[k]),
                    strongest_train_reference=float(ref[k]),
                )
    output = {}
    curves = {}
    for role, name in enumerate(("target", "swapped")):
        fit = fits[role]
        shifts = np.rint(fit["rate_hz_s"] * times[4:] / df).astype(int)
        test = template_scores(z[4:], shifts)
        val = test[role, 1:-1]
        ref = neighbor_peak(test[1 - role])
        contrast = val - np.maximum(0, ref)
        k = fit["offset_bin"] - int(OFFSETS[0])
        curve = np.roll(contrast, -k)
        curves[name] = curve
        output[name] = dict(
            **fit,
            validation_target=float(val[k]),
            validation_reference=float(ref[k]),
            validation_margin=float(contrast[k]),
            validation_rank=int(np.sum(contrast >= contrast[k])),
            passes=bool(
                fit["weakest_train_target"] >= 4
                and fit["strongest_train_reference"] <= 3
                and val[k] >= 4
                and ref[k] <= 3
            ),
        )
    return output, curves


def family_summary(curves):
    maxima = np.max(np.stack(curves), axis=0)
    return dict(
        observed_max=float(maxima[0]),
        rank=int(np.sum(maxima >= maxima[0])),
        offsets=len(maxima),
        maximum_by_cyclic_shift=maxima.tolist(),
    )
