"""Publish measured coverage and a deterministic continuation without counting unfinished pointings."""

import argparse
from pathlib import Path
from search import OLD, read, write
from recurrence import csv_events
from survey import BLOCKS, CENTERS


def union_width(centers, df):
    width = abs(df) * 1024
    pts = sorted((f * 1e6 - width / 2, f * 1e6 + width / 2) for f in centers)
    runs = []
    for a, b in pts:
        if runs and a <= runs[-1][1] + 1e-4:
            runs[-1][1] = max(runs[-1][1], b)
        else:
            runs.append([a, b])
    return sum(b - a for a, b in runs)


def summarize(root, d):
    events = (
        csv_events(d / "events.csv")
        + csv_events(d / "repeat-events.csv")
        + csv_events(d / "survey-events.csv")
    )
    data = {}
    for b in sorted({r["band"] for r in events}):
        rows = [r for r in events if r["band"] == b]
        scans = sorted({r["scan"] for r in rows})
        scan_data = {}
        for sc in scans:
            pts = [r for r in rows if r["scan"] == sc and r["method"] == "shape"]
            centers = [r["center_mhz"] for r in pts]
            df = pts[0]["df_hz"]
            scan_data[sc] = dict(
                windows=len(pts),
                first_center_mhz=min(centers),
                last_center_mhz=max(centers),
                union_origin_bandwidth_hz=union_width(centers, df),
            )
        data[b] = dict(
            scans=scan_data,
            spacing_hz=rows[0]["df_hz"],
            time_step_s=rows[0]["dt_s"],
            durations_rows=[2, 3, 4, 6, 8, 12, 16],
            slope_bounds_hz_s=[-2, 2],
            slope_step_hz_s=0.05,
            origins_per_window=1024,
        )
    cov = read(d / "repeat-coverage.json")
    registered = set(read(OLD / "lines.json")["candidates"])
    pending = []
    for b, rec in cov.items():
        expected = (
            ["0029", "0030", "0031", "0032", "0033", "0034"]
            if b == "S"
            else list("123456")
        )
        for k in sorted(registered):
            absent = [s for s in expected if s not in rec["coverage"].get(k, [])]
            if absent:
                pending.append(
                    dict(hypothesis=b, candidate_id=k, missing_pointings=absent)
                )
    hold = (
        read(d / "ata-holdout-summary.json")
        if (d / "ata-holdout-summary.json").exists()
        else None
    )
    if hold and hold["missing_scans"]:
        pending.append(
            dict(
                hypothesis="ATA_C_extension_fixed",
                scan_names=hold["missing_scans"],
                both_beams_required=True,
            )
        )
    next_step = dict(
        target="3I/ATLAS",
        archive="https://bldata.berkeley.edu/ATLAS/GB_ATLAS/",
        receiver="GBT C, blc26",
        scans=["0045", "0046", "0047", "0048", "0049", "0050"],
        date="2025-12-18",
        sequence="Resume missing paired observations, then this new bank in published archive order.",
        block_indices=list(BLOCKS),
        fine_offsets=list(CENTERS),
        origin_bins_per_window=1024,
        local_slope_hz_s=[-2, 2, 0.05],
        priorities=[
            "Freeze the C threshold from blc25 before opening blc26 powers.",
            "Check direct and time-median reference carriers for any repeat.",
            "Condition the next independent follow-up on the 7354.906588 MHz pilot and untouched-scan results.",
        ],
    )
    return dict(
        schema_version=1,
        analysis_date="2026-12-13",
        science_target="3I/ATLAS",
        observatories={
            "GBT": "Green Bank, 2025-12-18",
            "Murriyang": "Parkes, 2025-10-05",
            "ATA": "Hat Creek, 2025-07-03/08/09",
        },
        datasets=data,
        scope={
            "L": "historical candidate selection, receiver edge partly outside nominal L",
            "S": "same-target GBT receiver overlap, registered frequencies",
            "C": "blc21 out-of-band instrument control",
            "X": "blc21 out-of-band instrument control",
            "Ci": "blc25 inside nominal C",
            "Xi": "blc25 inside nominal X",
            "Cs": "blc25 blind C extension",
            "Xs": "blc25 blind X extension",
            "Pf": "October Murriyang fixed received frequency",
            "Pc": "October Murriyang first-order comet frame",
        },
        reference_hypotheses="Entries of different frames/receivers can overlap in frequency and are not additive sky coverage.",
        historical_seti_at_home=dict(
            interface="https://setiathome.berkeley.edu/nebula/",
            checked="2026-12-13",
            observed_status="Nebula is offline",
            ingested_arecibo_spectra=0,
            paper="https://doi.org/10.3847/1538-3881/ade5ab",
        ),
        holdout=hold and dict(planned=hold["planned"], completed=hold["completed"]),
        incomplete=pending,
        next_search=next_step,
        methods="METHODS.md",
        candidate_decisions="decisions.json",
        public_sources=[
            "https://seti.berkeley.edu/atlas/",
            "https://arxiv.org/abs/2512.18142",
            "https://seti.berkeley.edu/atlas/Breakthrough_Listen_Observations_of_3I_Atlas_with_the_GBT.pdf",
        ],
    )


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--dir", type=Path, required=True)
    o = a.parse_args()
    write(o.dir / "inventory.json", summarize(None, o.dir))
