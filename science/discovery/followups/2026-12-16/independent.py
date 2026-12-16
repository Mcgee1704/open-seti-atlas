"""Simultaneous ATA beams at the highest-priority GBT anchor."""

import sys
from concurrent.futures import ProcessPoolExecutor
from urllib.request import urlopen
from observe import OUT as HERE, ROOT, read, write, table
from ata import Links, INDEX
from ata_low import capture, analyze
from ata_holdout import aggregate

if __name__ == "__main__":
    if "--previous" in sys.argv:
        HERE = HERE / "previous"
    if "--holdout" in sys.argv:
        HERE = HERE / "holdout"
    lead = read(HERE / "selection.json")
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
    if "--holdout" in sys.argv:
        pilot = read(HERE.parent.parent / "2026-12-15/fourth/ata-samples.json")[key]
        assert set(pilot) == set(scans[::8])
        scans = [s for s in scans if s not in pilot]
    if "--pilot" in sys.argv:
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
