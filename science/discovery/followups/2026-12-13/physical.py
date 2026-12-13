"""Attach comet Doppler predictions and empirical localization errors to measured C/X leads."""

import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np
from search import OLD, read
from summarize import table
from murriyang import C_KM_S


def ranges(values):
    if not values:
        return dict(n=0, median=None, q90=None)
    return dict(
        n=len(values),
        median=float(np.median(values)),
        q90=float(np.quantile(values, 0.9)),
    )


def main(d):
    from ledger import records

    ep = read(OLD / "ephemeris.json")["2025-12-18"]
    times, speeds = np.array(ep["mjd_utc_and_range_rate_km_s"]).T
    output = []
    for e in records(d / "new-leads.csv"):
        band = e["band"]
        scan = e["scan"]
        base = "ci" if band.startswith("C") else "xi"
        h = read(d / f"samples-{base}.json")[scan]["header"]
        f = float(e["anchor_mhz"])
        dt = float(e["dt_s"])
        length = int(e["duration_rows"])
        t = h["tstart"] + (int(e["start_row"]) + length / 2) * dt / 86400
        # The input range-rate table has a five-minute cadence. A centered
        # difference over ten minutes reduces sensitivity to rounded neighboring values.
        if t - 5 / 1440 < times[0] or t + 5 / 1440 > times[-1]:
            raise ValueError(t)
        v = np.interp(t, times, speeds)
        accel = (
            np.interp(t + 5 / 1440, times, speeds)
            - np.interp(t - 5 / 1440, times, speeds)
        ) / 600
        predicted = -f * 1e6 * accel / (C_KM_S - v)
        fit = float(e["rate_hz_s"])
        resolution = abs(float(e["df_hz"])) / (dt * max(1, length - 1))
        output.append(
            dict(
                event_id=e["event_id"],
                scan=scan,
                midpoint_mjd_utc=t,
                anchor_mhz=f,
                duration_s=dt * length,
                fitted_hz_s=fit,
                expected_translation_hz_s=predicted,
                residual_hz_s=fit - predicted,
                one_bin_over_center_span_hz_s=resolution,
                within_one_bin_over_span=abs(fit - predicted) <= resolution,
                scope="first-order topocentric range rate; source rotation and intrinsic modulation absent",
            )
        )
    table(d / "doppler-comparison.csv", output)
    groups = defaultdict(list)
    for r in records(d / "injections.csv"):
        if r["band"] in ("Ci", "Xi") and r["method"] == "shape":
            groups[
                r["band"], int(r["injected_duration"]), int(r["injected_amplitude"])
            ].append(r)
    detail = []
    for (band, dur, amp), rows in sorted(groups.items()):
        recovered = [r for r in rows if r["recovered"] == "True"]
        errors = [
            abs(float(r["rate_hz_s"]) - float(r["injected_rate"])) for r in recovered
        ]
        offsets = [
            abs(int(r["start_row"]) - int(r["injected_start"])) * 6.084537002666661
            for r in recovered
        ]
        detail.append(
            dict(
                band=band,
                duration_rows=dur,
                amplitude=amp,
                total=len(rows),
                recovered=len(recovered),
                median_abs_rate_error_hz_s=ranges(errors)["median"],
                q90_abs_rate_error_hz_s=ranges(errors)["q90"],
                median_abs_onset_error_s=ranges(offsets)["median"],
                q90_abs_onset_error_s=ranges(offsets)["q90"],
            )
        )
    table(d / "fit-errors.csv", detail)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--dir", type=Path, required=True)
    o = a.parse_args()
    main(o.dir)
