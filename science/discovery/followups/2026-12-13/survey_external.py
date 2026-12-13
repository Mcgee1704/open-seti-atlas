"""Reobserve the expanded C survey maximum in six simultaneous ATA beam pairs."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from urllib.request import urlopen
from ata import Links, INDEX
from ata_holdout import aggregate
from ata_low import capture, analyze
from recurrence import csv_events, load
from search import write
from summarize import table


def write_pilot_tables(directory, rows):
    summary, by_scan = aggregate(rows)
    write(directory / "survey-ata-pilot.json", summary)
    table(directory / "survey-ata-by-scan.csv", by_scan)
    fields = ("best_at_lead", "rank_of_81", "scans")
    write(
        directory / "survey-ata-summary.json",
        {
            beam: {key: values[key] for key in fields}
            for beam, values in summary.items()
        },
    )


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--root", type=Path, required=True)
    a.add_argument("--cache", type=Path, required=True)
    a.add_argument("--dir", type=Path, required=True)
    a.add_argument("--workers", type=int, default=3)
    o = a.parse_args()
    o.cache.mkdir(exist_ok=True, parents=True)
    e = max(
        (
            r
            for r in csv_events(o.dir / "survey-events.csv")
            if r["band"] == "Cs" and r["role"] == "ON"
        ),
        key=lambda r: r["score"],
    )
    key = e["window_id"]
    z, fc, h = load("Cs", key, o.root, None)[e["scan"]]
    rate = e["rate_hz_s"]
    dur = e["duration_rows"] * e["dt_s"]
    anchor = (
        fc
        + (
            e["offset_bin_at_scan_midpoint"] * e["df_hz"]
            + rate * (e["start_row"] + e["duration_rows"] / 2 - len(z) / 2) * e["dt_s"]
        )
        / 1e6
    )
    if key != "Cs-b50-f26624" or abs(anchor - 7354.906588) > 1e-6:
        raise ValueError("Published selection differs")
    with urlopen(INDEX, timeout=25) as fp:
        links = Links()
        links.feed(fp.read().decode())
    names = sorted(set(links.scans))
    if len(names) != 41:
        raise ValueError("Archive scan list changed")
    jobs = [
        ("2025-07-08-04:52:40", s, i, key, anchor, "LoB.C0928", o.cache)
        for s in names[::8]
        for i in (0, 1)
    ]
    spectra = {key: {}}
    with ProcessPoolExecutor(o.workers) as pool:
        for k, s, i, h in pool.map(capture, jobs):
            spectra[k].setdefault(s, {})[str(i)] = h
    rows = analyze(spectra, {key: (anchor, rate, dur)}, o.cache)
    table(o.dir / "survey-ata-events.csv", rows)
    write_pilot_tables(o.dir, rows)
    write(o.dir / "survey-ata-samples.json", spectra)
