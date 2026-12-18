# Observing fields and the daily research pipeline

[Research guide](../../science/README.md) · [Data and skill credits](../../RESEARCH-CREDITS.md#observations-and-reference-data)

[Open the interactive sky atlas](https://mcgee1704.github.io/open-seti-atlas/) or [download the HTML file](https://raw.githubusercontent.com/Mcgee1704/open-seti-atlas/main/science/research/public/index.html) for offline use in a browser. Choose a telescope for a close view, then select a row to inspect the observing date, pointing and counts. Sky positions describe telescope directions. The moving target was observed at different epochs.

![Equatorial map of the two observing fields with cumulative counts](public/preview.svg)

[Aggregate data](public/summary.json) · [Experimental protocol](PROTOCOL.md) · [Daily operation and verification](DAILY.md) · [GBT header references](pointings.json)

## Initial experiment on the 16 December 2026 reduction

**The original search retained all 876 marks across 9,792 windows.** The extra searches found more injected signals and marked more unaltered controls. We cannot infer a gain in sensitivity at a fixed false-alarm rate. No new mark establishes an astronomical origin.

The historical ledger covers the blc26 reductions from [14 December](https://github.com/Mcgee1704/open-seti-atlas/tree/999bd7485f878ec3ef7ba44ecb5f7f0deed65706/science/discovery/followups/2026-12-14/), [15 December](https://github.com/Mcgee1704/open-seti-atlas/tree/999bd7485f878ec3ef7ba44ecb5f7f0deed65706/science/discovery/followups/2026-12-15/) and [16 December](https://github.com/Mcgee1704/open-seti-atlas/tree/999bd7485f878ec3ef7ba44ecb5f7f0deed65706/science/discovery/followups/2026-12-16/). It contains 49,152 GBT measurements in 8,192 groups of six, including 4,122 primary marks. The injection trial and the new pattern measurements use only the last section. Later daily releases may move the interactive view to a newer section.

### 1 · Blind injection trial

We used one copy of each selected off-target window for an injection and retained an unchanged twin. Recorder block numbers modulo five assign blocks to evaluation (0), calibration (1) or development (2–4). The three partitions each contain 144 cases from 10, 10 and 31 blocks respectively. Controls include real interference. They do not measure a pure noise distribution.

Each line has a Gaussian frequency response with a width of 0.72 bins (standard deviation). Its peak is 0.6, 1, 1.5 or 2.25 times the local robust noise scale in linear power. The generator randomizes the sub-bin position and relevant timing or displacement parameters. Detector thresholds come from untouched calibration controls. Each bank must beat its own 95th percentile, and its peak must lie within two bins of the injected anchor. Every stage retains the earlier recoveries.

| Cumulative search | Recovered / 144 | Control marks / 144 | Additional recovery, percentage points (95% interval) |
| --- | ---: | ---: | ---: |
| Experimental straight templates | 44 | 5 | — |
| Add pooled patterns and energy | 45 | 12 | 0.7 (0.0–2.1) |
| Also test patterns separately | 76 | 14 | 21.5 (14.0–28.8) |
| Add selected experimental template | 81 | 25 | 3.5 (1.4–5.6) |

Intervals describe **incremental** changes using 1,000 paired resamples of the ten evaluation blocks. They exclude selection uncertainty. The straight templates provide an experimental comparator. The production search uses different methods. The first pooled trial informed the decision to split out the shapes. The last two comparisons are exploratory and need a new observing epoch.

At the weakest level the count rose from 2 to 3 of 36. At 1, 1.5 and 2.25 noise units it rose from 11 to 17, 13 to 28 and 18 to 33 respectively. These units do not measure flux density. This test begins with recorded powers and cannot assess losses before channelization.

### 2 · Local interference model

Regularized logistic regression estimates the probability of at least one off-target mark from three on-target measurements. The target label is a proxy for interference. The model learned from 6,528 groups and evaluated 1,664 held-out groups, including 331 with a control crossing. The Brier score was **0.160826** against **0.160490** for the training prevalence. Lower is better. The model showed no advantage. Predictions stay local and never change selection or priority.

### 3 · Repeated observations

GBT recorded the six scans on 18 December 2025 UTC. Eleven pairs of primary marks in separate scans lay within 10 Hz of each other at the measured event midpoints. Five were target–control pairs. The comparison uses topocentric frequencies. It does not account for motion between epochs.

The Allen Telescope Array (ATA) archive covers 8 July 2025 UTC. We linked eleven selected GBT candidates to 346 candidate–scan pairs over 41 scans, removing 78 duplicate beam evaluations. For each beam we compared the anchor against 80 offset frequencies, maximizing the simultaneous control-subtracted score over two durations at each offset. The nominal beam reached the top four 21 times and the reverse beam 10 times. Selection, correlated offsets and the different observing epochs preclude a confirmation claim.

### 4 · Additional patterns

The extra bank tests parabolas, frequency steps, bursts, pulse trains and concentration of excess power in a frequency column. The latter allows arbitrary timing within the window but can miss a moving or broadband signal. It dominated the pooled threshold. Keeping both the pooled and separate shape tests added 405 target and 367 control windows to the review set. Each original flag and every template maximum remains available locally.

### 5 · Generated templates

A deterministic two-generation search evaluated 27 parameter variants on development cases. Its objective counts new recoveries minus new control marks. The selected eight-row burst starting at zero-based row 23 added five burst recoveries and eleven control marks on evaluation. The model cannot install new code or promote itself. The two auxiliary searches together marked 1,412 distinct additional measured windows, including 134 in common. None of these counts is a count of confirmed sources.

### 6 · Public atlas and limits

The atlas shows separate GBT scans and daily mean ATA directions by beam. Coordinates use archive header right ascension in hours converted to degrees and declination in degrees. The close views scale each axis independently. Unmarked sky outside the observed fields remains untested. The historical ledger compares scans within this archive and can grow as compatible reductions arrive.

Two local CPU executions of stages 1–5 took 43.5 and 59.1 seconds with the measured inputs already on disk. They produced byte-identical aggregate measurements. This excludes acquisition, the primary search, final rendering and publishing. The experiment adds work. It provides no evidence of a raw-data speedup or a guarantee for future signals.
