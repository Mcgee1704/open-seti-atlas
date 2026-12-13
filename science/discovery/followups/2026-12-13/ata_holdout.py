"""Follow the 2/81 pilot rank using only separately reserved ATA beam pairs."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from urllib.request import urlopen
from ata import Links, INDEX
from ata_low import capture, analyze
from search import read, write
from summarize import table


def aggregate(rows):
    out = {}
    scores_by_scan = []
    for i in (0, 1):
        sel = [r for r in rows if r["target_beam"] == i]
        scans = sorted({r["scan"] for r in sel})
        by = {}
        top = {k: 0 for k in range(-480, 481, 12)}
        for s in scans:
            current = [r for r in sel if r["scan"] == s]
            peaks = {
                k: max(
                    (r for r in current if r["anchor_offset_bins"] == k),
                    key=lambda r: r["margin"],
                )
                for k in top
            }
            for k, rec in peaks.items():
                top[k] += (
                    sum(bool(x["margin"] >= rec["margin"]) for x in peaks.values()) <= 4
                )
            best = peaks[0]
            scores_by_scan.append(
                dict(
                    target_beam=i,
                    scan=s,
                    rank_of_81=sum(
                        bool(x["margin"] >= best["margin"]) for x in peaks.values()
                    ),
                    margin=best["margin"],
                    on_score=best["on_score"],
                    off_score=best["simultaneous_off_score"],
                    start_row=best["start_row"],
                    duration_rows=best["duration_rows"],
                )
            )
            for k, r in peaks.items():
                if k not in by or r["margin"] > by[k]["margin"]:
                    by[k] = r
        best = by[0]
        out[i] = dict(
            best_at_lead=best,
            rank_of_81=sum(bool(x["margin"] >= best["margin"]) for x in by.values()),
            scans=len(scans),
            scans_top4=top[0],
            top4_count_rank_of_81=sum(n >= top[0] for n in top.values()),
        )
    return out, scores_by_scan


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--cache", type=Path, required=True)
    a.add_argument("--dir", type=Path, required=True)
    a.add_argument("--workers", type=int, default=10)
    a.add_argument("--completed-only", action="store_true")
    o = a.parse_args()
    d = o.dir
    o.cache.mkdir(exist_ok=True, parents=True)
    survey = read(d / "survey-ata-summary.json")["0"]["best_at_lead"]
    key = survey["candidate_id"]
    f = survey["anchor_mhz"]
    rate = survey["rate_hz_s"]
    dur = 6 * 6.084537002666661
    with urlopen(INDEX, timeout=25) as fp:
        links = Links()
        links.feed(fp.read().decode())
    names = sorted(set(links.scans))
    if len(names) != 41:
        raise ValueError("Archive changed")
    selected = [s for j, s in enumerate(names) if j % 8]
    jobs = [
        ("2025-07-08-04:52:40", s, i, key, f, "LoB.C0928", o.cache)
        for s in selected
        for i in (0, 1)
    ]
    if not o.completed_only:
        with ProcessPoolExecutor(o.workers) as pool:
            list(pool.map(capture, jobs))
    data = {}
    for s in selected:
        files = [o.cache / f"{s}-{i}-{key}.json" for i in (0, 1)]
        if all(x.exists() for x in files):
            data[s] = {str(i): read(x) for i, x in enumerate(files)}
    spectra = {key: data}
    rows = analyze(spectra, {key: (f, rate, dur)}, o.cache)
    summary, scanrows = aggregate(rows)
    write(
        d / "ata-holdout-summary.json",
        dict(
            planned=len(selected),
            completed=len(data),
            missing_scans=[s for s in selected if s not in data],
            beam_results=summary,
        ),
    )
    table(d / "ata-holdout-events.csv", rows)
    table(d / "ata-holdout-by-scan.csv", scanrows)
    write(d / "ata-holdout-samples.json", spectra)
