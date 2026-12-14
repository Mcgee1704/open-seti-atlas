"""Re-optimize over the drift grid equally at every ATA comparison frequency."""

from observe import OUT, ROOT, read, write, table
from search import MID, file_digest
from recurrence import series
from ata import score
import numpy as np

base = OUT / "pair"
key, scans = next(iter(read(base / "ata-samples.json").items()))
event = read(base / "ata-summary.json")["0"]["best_at_lead"]
rows = []
for scan, beams in scans.items():
    h = beams["0"]
    df = h["foff"] * 1e6
    origin = MID + (event["anchor_mhz"] - h["center_mhz"]) * 1e6 / df
    arrays = []
    for b in (0, 1):
        a = np.load(ROOT / "ata" / f"{scan}-{b}-{key}.npy")
        assert file_digest(a) == beams[str(b)]["sha256"]
        arrays.append(series(a))
    for slope in np.arange(-40, 41) / 20:
        maxima = np.full((2, 81), -np.inf)
        for length in (2, 3):
            values = [score(a, origin, h["tsamp"], df, length, slope) for a in arrays]
            for beam in (0, 1):
                diff = values[beam] - np.maximum(0, values[1 - beam])
                maxima[beam] = np.maximum(maxima[beam], diff.max(axis=(1, 2)))
        for beam in (0, 1):
            rows.append(
                dict(
                    scan=scan,
                    beam=beam,
                    slope=slope,
                    **{str(k): x for k, x in zip(range(-480, 481, 12), maxima[beam])},
                )
            )
report = {}
for beam in (0, 1):
    sub = [r for r in rows if r["beam"] == beam]
    peaks = np.array([[r[str(k)] for k in range(-480, 481, 12)] for r in sub])
    fixed = peaks[[r["slope"] == -0.7 for r in sub]].max(axis=0)
    assert (
        int((fixed >= fixed[40]).sum())
        == read(base / "ata-summary.json")[str(beam)]["rank_of_81"]
    )
    best = sub[peaks[:, 40].argmax()]
    high = peaks.max(axis=0)
    report[beam] = dict(
        peak_scan=best["scan"],
        slope=best["slope"],
        margin=best["0"],
        rank=int((high >= high[40]).sum()),
    )
table(base / "all-slopes.csv", rows)
write(base / "all-slopes.json", report)
