"""Sensitivity of the ATA test to the exact longitudinal relativistic Doppler factor."""

import argparse
from pathlib import Path
import numpy as np
from search import OLD, read, write
from ata import TARGET
from ata_comet import compare
from ata_prediction import C_KM_S, velocity
from summarize import table


def shift(t, ts, vs, bg):
    b = np.interp(t, ts, vs) / C_KM_S
    return TARGET * np.sqrt(((1 - b) / (1 + b)) / ((1 - bg) / (1 + bg)))


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--cache", type=Path, required=True)
    a.add_argument("--dir", type=Path, required=True)
    o = a.parse_args()
    d = o.dir
    scans = read(d / "ata-comet-samples.json")
    ts, vs = np.array(read(d / "ata-ephemeris.json")["mjd_utc_and_range_rate_km_s"]).T
    h = read(d / "samples-ci.json")["0045"]["header"]
    epoch = h["tstart"] + 10 * h["tsamp"] / 86400
    bg = velocity(read(OLD / "ephemeris.json"), "2025-12-18", epoch) / C_KM_S
    for beams in scans.values():
        for h in beams.values():
            dates = h["tstart"] + (np.arange(h["shape"][0]) + 0.5) * h["tsamp"] / 86400
            h["predicted_mhz"] = shift(dates, ts, vs, bg).tolist()
            h["predicted_hz_s"] = (
                (
                    shift(dates + 1 / 86400, ts, vs, bg)
                    - shift(dates - 1 / 86400, ts, vs, bg)
                )
                * 5e5
            ).tolist()
    rows = compare(scans, o.cache)
    table(d / "ata-radial-events.csv", rows)
    summary = {}
    for i in (0, 1):
        best = {
            off: max(
                (
                    r
                    for r in rows
                    if r["target_beam"] == i and r["anchor_offset_bins"] == off
                ),
                key=lambda r: r["margin"],
            )
            for off in range(-480, 481, 12)
        }
        chosen = best[0]
        summary[i] = dict(
            best_at_lead=chosen,
            rank_of_81=sum(
                bool(x["margin"] >= chosen["margin"]) for x in best.values()
            ),
            scans=len(scans),
        )
    write(d / "ata-radial-summary.json", summary)
