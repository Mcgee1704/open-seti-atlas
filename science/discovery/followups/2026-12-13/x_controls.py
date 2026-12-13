"""Look for persistent reference carriers hidden by temporal-median subtraction."""

import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np
from search import MID, normalize, write
from recurrence import load
from ledger import records
from summarize import table


def check(root, d):
    leads = records(d / "new-leads.csv")
    groups = defaultdict(list)
    for r in leads:
        if r["assessment"] == "repeat_lead_requires_independent_observation":
            groups[r["window_id"]].append(r)
    details = []
    out = {}
    all_profiles = {}
    for key, entries in groups.items():
        anchor = max(entries, key=lambda r: float(r["score"]))
        f = float(anchor["anchor_mhz"])
        band = anchor["band"]
        obs = load(band, key, root, None)
        group = []
        all_profiles[key] = {}
        for s, (arr, c, h) in obs.items():
            df = h["foff"] * 1e6
            j0 = MID + round((f - c) * 1e6 / df)
            spec = np.median(normalize(arr), axis=0)
            # Spatial, robust standardization uses the 1024 central frequencies,
            # with no temporal-background subtraction.
            base = spec[MID - 512 : MID + 512]
            center = np.median(base)
            scale = max(1e-6, 1.4826 * np.median(np.abs(base - center)))
            z = (spec - center) / scale
            controls = (MID + np.arange(-480, 481, 12)).tolist()
            controls.remove(min(controls, key=lambda j: abs(j - j0)))

            def local_peak(j):
                return float(
                    max(np.convolve(z[j - 3 : j + 4], [0.25, 0.5, 0.25], mode="valid"))
                )

            own = local_peak(j0)
            scores = [own] + [local_peak(j) for j in controls]
            rank = sum(v >= own for v in scores)
            row = dict(
                window_id=key,
                anchor_event_id=anchor["event_id"],
                anchor_mhz=f,
                scan=s,
                role="ON" if int(s) % 2 else "OFF",
                relative_carrier_score=own,
                rank_of_81=rank,
                peak_offset_bins=int(
                    np.argmax(
                        np.convolve(z[j0 - 3 : j0 + 4], [0.25, 0.5, 0.25], "valid")
                    )
                    - 2
                ),
            )
            details.append(row)
            group.append(row)
            channels = np.arange(j0 - 32, j0 + 33)
            all_profiles[key][s] = dict(
                delta_hz=((c - f) * 1e6 + (channels - MID) * df).tolist(),
                time_median_spectrum=list(map(float, z[channels])),
            )
        refs = [r for r in group if r["role"] == "OFF"]
        ons = [r for r in group if r["role"] == "ON"]
        out[key] = dict(
            event_ids=[r["event_id"] for r in entries],
            anchor_mhz=f,
            reference_ranks=[r["rank_of_81"] for r in refs],
            target_ranks=[r["rank_of_81"] for r in ons],
            reference_score=[r["relative_carrier_score"] for r in refs],
            target_score=[r["relative_carrier_score"] for r in ons],
            status="persistent_feature_in_all_three_references"
            if all(r["rank_of_81"] <= 4 for r in refs)
            else (
                "persistent_feature_in_two_references"
                if sum(r["rank_of_81"] <= 4 for r in refs) >= 2
                else "inspect_reference_and_geometry"
            ),
        )
    return out, details, all_profiles


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--root", type=Path, required=True)
    a.add_argument("--dir", type=Path, required=True)
    o = a.parse_args()
    out, rows, p = check(o.root, o.dir)
    write(o.dir / "x-controls.json", out)
    table(o.dir / "x-controls.csv", rows)
    write(o.dir / "x-control-profiles.json", p)
