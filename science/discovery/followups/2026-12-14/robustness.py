"""Sensitivity of the ATA pair rank to removing the strongest scan and changing drift."""

from observe import OUT, ROOT, read, write, table
from ata_low import analyze
from ata_holdout import aggregate
from search import file_digest, MID
import numpy as np

base = OUT / "pair"
spectra = read(base / "ata-samples.json")
key, scans = next(iter(spectra.items()))
profile = read(OUT / "pair-doppler.json")
frequency = profile["measurements"][1]["fit_hz"] / 1e6
cache = ROOT / "ata"
medians = []
for s, beams in scans.items():
    for beam, h in beams.items():
        power = np.load(cache / f"{s}-{beam}-{key}.npy")
        assert file_digest(power) == h["sha256"]
        j = round(MID + (frequency - h["center_mhz"]) / h["foff"])
        indices = j + np.arange(-480, 481, 12)[:, None] + np.arange(-2, 3)
        peaks = np.median(power, axis=0)[indices].max(axis=1)
        medians.append(
            dict(
                scan=s,
                beam=beam,
                rank=int((peaks >= peaks[40]).sum()),
                power=float(peaks[40]),
            )
        )
table(base / "median.csv", medians)
records = {}
for rate in (-0.7, -0.75, 0, 0.7):
    rows = analyze(spectra, {key: (frequency, rate, 48.676296021333286)}, cache)
    summary, by_scan = aggregate(rows)
    best = summary[0]["best_at_lead"]["scan"]
    without, _ = aggregate([r for r in rows if r["scan"] != best])
    records[str(rate)] = dict(
        target_rank=summary[0]["rank_of_81"],
        comparison_rank=summary[1]["rank_of_81"],
        top4=summary[0]["scans_top4"],
        top4_count_rank=summary[0]["top4_count_rank_of_81"],
        removed=best,
        rank_without_best=without[0]["rank_of_81"],
    )
write(base / "robustness.json", records)
