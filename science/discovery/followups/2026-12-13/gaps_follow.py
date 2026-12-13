"""Refit every broadened/interrupted target crossing at the same frequency in the six pointings."""

import argparse, csv
from pathlib import Path
import numpy as np
from search import MID
from recurrence import load, series
from summarize import table


def forced(z, origin, dt, df, rate, mode):
    dur = 8
    rows = np.arange(len(z) - dur + 1)[:, None, None] + np.arange(dur)[None, None, :]
    x = (
        origin
        + np.arange(-2, 3)[None, :, None]
        + rate * (np.arange(dur)[None, None, :] - (dur - 1) / 2) * dt / df
    )
    near = np.rint(x).astype(int)
    bins = near[:, :, :, None] + np.arange(-7, 8)
    if bins.min() < 0 or bins.max() >= z.shape[-1]:
        raise ValueError("incomplete fixed-anchor trial")
    sub = (np.arange(9) + 0.5) / 9 - 0.5
    delta = bins[:, :, :, :, None] - x[:, :, :, None, None] - rate * dt / df * sub
    weights = np.mean(np.exp(-0.5 * (delta / 1.25) ** 2), axis=-1)
    weights /= np.linalg.norm(weights, axis=-1, keepdims=True)
    values = np.sum(z[rows[:, :, :, None], bins] * weights, axis=-1)
    if mode == "best6of8":
        values = np.partition(values, 2, axis=-1)[:, :, 2:]
    scores = values.sum(axis=-1) / np.sqrt(values.shape[-1])
    t, c = np.unravel_index(scores.argmax(), scores.shape)
    return dict(score=float(scores[t, c]), row=int(t), adjust_bin=int(c) - 2)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--root", type=Path, required=True)
    a.add_argument("--dir", type=Path, required=True)
    o = a.parse_args()
    d = o.dir
    out = []
    classifications = []
    with (d / "gaps-events.csv").open() as fp:
        records = list(csv.DictReader(fp))
    for e in records:
        if e["role"] != "ON" or e["exceeds"] != "True" or e["method"] == "shape":
            continue
        obs = load(e["band"], e["window_id"], o.root, None)
        src = e["scan"]
        rate = float(e["rate_hz_s"])
        threshold = float(e["threshold"])
        ar, fc, h = obs[src]
        offset = (
            float(e["offset_bin_at_scan_midpoint"]) * h["foff"] * 1e6
            + rate * (float(e["start_row"]) + 4 - len(ar) / 2) * h["tsamp"]
        )
        anchor = fc + offset / 1e6
        k = e["window_id"].split("-", 1)[1]
        tag = f"OSA-GBT-61027-blc25-{src}-{k}-{e['method']}"
        scores = {}
        for sc, (ar, c, hd) in obs.items():
            origin = MID + (anchor - c) * 1e6 / (hd["foff"] * 1e6)
            fit = forced(
                series(ar), origin, hd["tsamp"], hd["foff"] * 1e6, rate, e["method"]
            )
            scores[sc] = fit["score"]
            out.append(
                dict(
                    event_id=tag,
                    band=e["band"],
                    window_id=e["window_id"],
                    method=e["method"],
                    source_scan=src,
                    source_score=e["score"],
                    anchor_mhz=anchor,
                    rate_hz_s=rate,
                    test_scan=sc,
                    role="ON" if int(sc) % 2 else "OFF",
                    threshold=threshold,
                    **fit,
                )
            )
        other = max(v for s, v in scores.items() if int(s) % 2 and s != src)
        ref = max(v for s, v in scores.items() if not int(s) % 2)
        status = (
            "reference_counterpart"
            if ref > threshold
            else (
                "repeat_lead_requires_independent_observation"
                if other > threshold
                else "single_pointing_unconfirmed"
            )
        )
        classifications.append(
            dict(
                event_id=tag,
                band=e["band"],
                method=e["method"],
                window_id=e["window_id"],
                source_scan=src,
                score=float(e["score"]),
                anchor_mhz=anchor,
                rate_hz_s=rate,
                duration_s=8 * h["tsamp"],
                other_target_max=other,
                reference_max=ref,
                threshold=threshold,
                assessment=status,
            )
        )
    table(d / "gaps-followup.csv", out)
    table(d / "gaps-leads.csv", classifications)
