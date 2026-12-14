"""Simultaneous ATA beams at the highest-priority GBT anchor."""

import sys
from concurrent.futures import ProcessPoolExecutor
from urllib.request import urlopen
from observe import OUT as HERE, EXTRA, ROOT, read, write, table
from ata import Links, INDEX
from ata_low import capture, analyze
from ata_holdout import aggregate

if __name__ == "__main__":
    lead = read(HERE / "selection.json")
    if "--pair" in sys.argv:
        import csv

        with (HERE / "leads.csv").open() as fp:
            row = next(
                r
                for r in csv.DictReader(fp)
                if r["candidate_id"] == "GBT-61027-blc26-0049-C26-b20-f48128"
            )
        lead = dict(
            candidate_id=row["candidate_id"],
            eligible=row["eligible"] == "True",
            anchor_mhz=float(row["anchor_mhz"]),
            rate_hz_s=float(row["rate_hz_s"]),
            duration_s=float(row["duration_s"]),
        )
        HERE = HERE / "pair"
        HERE.mkdir(exist_ok=True)
    assert lead["eligible"]
    key = lead["candidate_id"]
    f = lead["anchor_mhz"]
    band = 928 + 192 * int((f - 7335.75) // 96)
    day = "2025-07-08-04:52:40"
    cache = ROOT / "ata"
    cache.mkdir(exist_ok=True)
    links = Links()
    with urlopen(INDEX, timeout=25) as fp:
        links.feed(fp.read().decode())
    scans = sorted(set(links.scans))
    assert len(scans) == 41
    if EXTRA or "--pilot" in sys.argv:
        scans = scans[::8]
    jobs = [
        (day, s, i, key, f, f"LoB.C{band:04d}", cache) for s in scans for i in [0, 1]
    ]
    data = {}
    with ProcessPoolExecutor(6) as pool:
        for k, s, i, h in pool.map(capture, jobs):
            data.setdefault(s, {})[str(i)] = h
    spectra = {key: data}
    write(HERE / "ata-samples.json", spectra)
    rows = analyze(spectra, {key: (f, lead["rate_hz_s"], lead["duration_s"])}, cache)
    summary, byscan = aggregate(rows)
    table(HERE / "ata-events.csv", rows)
    table(HERE / "ata-scans.csv", byscan)
    write(HERE / "ata-summary.json", summary)
