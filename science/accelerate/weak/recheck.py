"""Audit each exploratory flag against fixed channels in the three OFF scans."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from stack import PHASE, RATES, SCANS, geometry, kernels, normalize, read


def audit(a):
    with a.list.open() as f:
        rows = [r for r in csv.DictReader(f) if r["flag"] == "True"]
    targets = {r["window_id"]: r for r in rows}
    meta = json.loads(a.manifest.read_bytes())
    geom = geometry(meta)
    start, weight = kernels(geom)
    out = []
    blocks = sorted({int(r["block"]) for r in rows})
    for b, key, x in read(meta, a.cache, blocks) if blocks else []:
        if key not in targets:
            continue
        r = targets[key]
        rate, center = float(r["slope_hz_s"]), float(r["offset_bins"])
        (h,) = np.flatnonzero((RATES == rate) & (PHASE == center % 1))
        z = normalize(x).astype(float)
        idx = start[h, :, None] + int(np.floor(center)) + 512 + np.arange(3)
        v = (z[np.arange(294)[:, None], idx] * weight[h, :, :3]).sum(axis=1).reshape(
            6, 49
        ).sum(axis=1) / 7
        check = min(v[::2]) - max(0, max(v[1::2]) - 1.5)
        if abs(check - float(r["repeat_score"])) > 1e-6:
            raise ValueError("Flag does not reproduce")
        # A nearby zero-drift carrier can leak into an apparent ON/OFF track.
        lo, hi = int(idx.min()), int(idx.max())
        fixed = z[:, lo : hi + 1].reshape(6, 49, -1).sum(axis=1) / 7
        ref = fixed[1::2]
        common = ref.min(axis=0).argmax()
        out.append(
            {
                "window_id": key,
                "block": b,
                "candidate_mhz": float(r["fit_frequency_mhz"]),
                "drift_hz_s": rate,
                "grid_score": check,
                "track_by_scan": dict(zip(SCANS, v.tolist(), strict=True)),
                "stationary_channels_checked": hi - lo + 1,
                "fixed_bin_from_window_center": int(lo + common - 900),
                "fixed_off": ref[:, common].tolist(),
                "min_fixed_off": float(ref[:, common].min()),
            }
        )
    if len(out) != len(rows):
        raise ValueError("Missing flags")
    with a.output.open("x") as f:
        json.dump(out, f, indent=2, allow_nan=False)
    print(
        "Fixed OFF diagnostics",
        [(r["block"], round(r["min_fixed_off"], 2)) for r in out],
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("manifest", "cache", "list", "output"):
        p.add_argument(name, type=Path)
    audit(p.parse_args())
