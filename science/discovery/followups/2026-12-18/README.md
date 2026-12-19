# Completing the fifth frequency strip · December 18, 2026

**No new repeating pair.** A 36.51 s track at 7181.737666 MHz appeared in one target scan. The two 97.35 s tracks selected on December 17 did not repeat convincingly at the second telescope. This report covers measurements processed on December 18, verified and released on December 19. The wider slope check was added during verification.

[Measurements](events.csv) · [Leads](leads.csv) · [Interpretation](interpretation.json) · [Workflow and reproduction](METHODS.md) · [Checksums](SHA256SUMS) · [Wiki](https://github.com/Mcgee1704/open-seti-atlas/wiki/Short-drift-search-2026-12-18)

## Green Bank coverage and comparison

All 38 remaining blocks (26–63) were completed in six scans of 3I/ATLAS on December 18, 2025. We reused 90 previously unscored scan blocks and acquired 138 missing ones. The 1,216 new windows span centers from 7128.933907 to 7237.421036 MHz with gaps. Their tested inner channels cover 3.479004 MHz. Together with [blocks 0–25](../2026-12-17/README.md), this completes all 64 blocks of strip five. [Inventory](inventory.json) · [Slice hashes](samples.json)

![Block availability and threshold rates in the six visits](coverage.png)

There were **312 target and 286 reference crossings** in 3,648 fits per role. The difference of +0.71 percentage points has a 95% block bootstrap interval of −0.33 to +1.78 points. One of eight paired label assignments and two of 20 unrestricted assignments reached the observed target count or higher. These observations do not establish an excess at the target. [Counts](counts.csv) · [Comparison](comparison.json)

Across 10,240 windows and 5,142 crossings the [catalogue](global-pairs.json) retains 15 prior matches. None of the 2,412,775 comparisons per hypothesis involving a new crossing matched within one channel and 0.10 Hz/s. The exploratory tolerance grid gave 8–17 total matches. The [single-row search](pulses.json) recorded 143 target and 131 reference crossings with no close pair within two bins.

## Is the strongest eligible track limited by the slope grid?

**GBT-61027-blc26-0049-C26-b45-f140288** begins one integration into scan 0049. Its original slope was −1.95 Hz/s and its score was 6.124. All six integrations contributed positively. Removing the strongest one reduced the score to 5.229, below the original cutoff of 5.359. This diagnostic has no separate calibration. The best slopes in the two parts were −2.00 and −1.45 Hz/s. The waveform does not establish a stable carrier or modulation.

![Selected fit and the same frequencies in the other five visits](waterfall.png)

The [fixed profile](recurrence.csv) peaked at 2.910 in the other target visits and 2.955 in the references. A different track in reference 0048 in the same window lasted 97.35 s at −1.05 Hz/s. [Neighbouring slices](adjacent.csv) restored both truncated propagation checks for this lead. Across all leads 58 of 61 truncated checks became complete, two remained partial and one had no valid trial. None crossed threshold. No copy appeared in [222 other recorder positions and visits](instrument.json).

![Slope fits in the original range](stability.png)

The selected interval preferred the edge of the original slope grid at a fixed event midpoint. Extending the test to ±4 Hz/s left the maximum at −2.00 Hz/s, score 6.171. The highest other target and reference maxima were 4.286 and 3.751. A different midpoint convention and more trials prevent treating the refit as a second detection.

![Extended slopes in the three target and three reference visits](boundary.png)

[Extended fits](boundary.csv) · [Slope fits](stability.csv) · [Time profile](profile.csv) · [Contributions](contributions.csv) · [Other long fits](secondary-stability.json) · [Receiver copies](replicas.json)

## Independent telescope check of the previous two long tracks

The 41 simultaneous ATA pairs from July 8, 2025 were used at both frequencies. Rank 1 means the anchor had the strongest contrast among 81 positions. These are fixed received-frequency comparisons months apart. They can miss a transmitter shifted by relative motion.

| Frequency | Target rank | Reversed rank | Top-four counts, target / reversed | Target rank without strongest visit |
|---|---:|---:|---:|---:|
| [7266.649247 MHz](previous/ata-scans.csv) | 32 | 1 | 3 / 3 | 56 |
| [7249.103055 MHz](second/ata-scans.csv) | 67 | 33 | 1 / 2 | 75 |

![Paired ranks and contrast counts at both frequencies](ata.png)

At 7266.649247 MHz the strongest contrast favoured the offset beam. It did not persist across visits. At both frequencies the top-four count difference was no larger than zero. All 256 grouped beam swaps matched or exceeded each observed difference somewhere on the two grids. Median simultaneous correlations were 0.059 at both anchors, close to the neighbouring medians of 0.058 and 0.057. Neither check identifies a source.

[First input hashes](previous/ata-samples.json) · [Second input hashes](second/ata-samples.json) · [Group swaps](exchange.json) · [First sensitivity](previous/robustness.json) · [Second sensitivity](second/robustness.json) · [First background](previous/background.json) · [Second background](second/background.json)

[Sheikh et al., Tables 1 and 4](https://arxiv.org/pdf/2512.18142) describe the observing dates and interference exclusions. The two frequencies are outside the 7300–7307 MHz exclusion. This does not imply a clean band. The [Green Bank survey](https://seti.berkeley.edu/atlas/) also found no artificial emission localized to the target, using different coverage and selection. The [Nebula interface](https://setiathome.berkeley.edu/nebula/) reported that it was offline on December 18. No SETI@home observations entered this section.

## Supplemental results

The OpenCL batches took 30.967 s in total, excluding acquisition. All 228 reference checks passed without fallback. The full pair comparison took 2.202 s. Both rankings retained all 1,216 windows.

* The four-family search through ±50 Hz/s took 185.792 s for 437,760 fits. It evaluated 24,329,939,280 track trials with 476,635,824 edge trials unavailable.
* The weak-repeat pass took 29.133 s. Two windows were marked. Neither met the fixed interference rule in all three reference scans. The 0.010 s diagnostic removed nothing.
* [Voltage channel 1](https://bldata.berkeley.edu/ATLAS/GB_ATLAS_raw/blc23_guppi_61027_17226_DIAG_3I_ATLAS_0013.0000.raw) completed with 40 cached and 40 new pieces. Channel 0 remains a control. The 17-rate pass took 186.289 s including input and marked 236 of 10,240 windows. Sixteen intermediate rates added 23 windows, retaining all 236 in 13.387 s. Two DC proximity warnings warrant a receiver check. These exploratory marks are separate from the primary catalogue.
* In the 61 s [supplementary experiment](../../../research/DAILY.md), the straight, pooled, separate-shape and generated methods recovered 34, 35, 57 and 58 of 112 inserted signals. They marked 4, 11, 14 and 15 controls. The interference model scored 0.16129 on 2,080 held-out groups versus 0.16095 for a constant predictor. Lower is better. The archive reached 469 paired ATA checks and 61,440 Green Bank measurements. Pattern tests added 530 scan windows and the selected experimental method added 84, with eight in common. All 598 primary marks survived. None of the 32 variants was adopted.

## Next tests

Seek a new epoch for [7255.237403 MHz](../2026-12-14/next/leads.csv). Test 7181.737666 MHz and the strongest long fit surviving peak deletion, 7128.971978 MHz, against both ATA beams. A simultaneous second station, changed receiver tuning and a motion-corrected comparison would better distinguish a sky signal from local interference. Continue with strip six at offset 165888 and voltage channel 2.
