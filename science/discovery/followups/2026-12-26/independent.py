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
    if "--second" in sys.argv:
        HERE = HERE / "second"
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
    if "--previous" in sys.argv:
        reserved = read(HERE.parent.parent / "2026-12-23/pilot-control.json")
        assert key in [v["candidate_id"] for v in reserved["pilots"]] and reserved["held_out_scans"] == [s for s in scans if s not in scans[::8]]
        scans = reserved["held_out_scans"]
    if "--second" in sys.argv:
        reserved = read(HERE.parent / "pilot-control.json")
        assert key == reserved["pilots"][0]["candidate_id"]
        assert reserved["held_out_scans"] == [s for s in scans if s not in scans[::8]]
        scans = reserved["held_out_scans"]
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
