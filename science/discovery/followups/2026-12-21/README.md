# Short drift search · December 21, 2026

**No independent confirmation.** The selected rising track appeared in one of three target scans. Neither of the two older profiles showed a directional excess in the reserved ATA comparisons. We completed the pilot and released this section on December 22. The remaining six blocks are tracked separately.

[All measurements](events.csv) · [Leads](leads.csv) · [Machine-readable interpretation](interpretation.json) · [Workflow and reproduction](METHODS.md) · [Checksums](SHA256SUMS) · [Wiki](https://github.com/Mcgee1704/open-seti-atlas/wiki/Short-drift-search-2026-12-21)

## Green Bank · Eighth strip

We measured **58 of 64 blocks** of strip eight in scans 0045–0050 of 3I/ATLAS on December 18, 2025. The 1,856 windows added 11,136 measurements. Their centers range from 7140.377998 to 7313.318253 MHz. The inner channels cover 5.310059 MHz with gaps. Of the remaining scan blocks, 24 are cached but unscored and 12 are missing. Unscored data contribute no null results.

![Availability and crossing rates in six scans](coverage.png)

The target produced **490** threshold crossings and the reference **504** out of 5,568 fits each. The difference was -0.25 percentage points. The central 95% block bootstrap interval was -1.31 to +0.75 points. At least the observed target count occurred in 6 of eight paired and 16 of 20 unrestricted label assignments. These estimates describe one epoch.

The [catalogue](global-pairs.json) now contains 16,192 windows, 8,243 crossings and 51 match records across the two hypotheses. Of the matches, 25 involve this section. We evaluated 6,416,188 comparisons per hypothesis involving at least one new event. The 81 exploratory tolerance settings gave 22–61 matches. The [single-row search](pulses.json) recorded 237 target and 218 reference crossings. There were 30 pairs within two bins.

[Coverage](coverage.json) · [Input slices and hashes](samples.json) · [Counts per block](counts.csv) · [Comparison](comparison.json) · [Label controls](labels.json)

## Selected Green Bank fit

**GBT-61027-blc26-0047-C26-b16-f250880** · 7266.387850 MHz · 73.01 s · +0.20 Hz/s · score 6.381

The strongest continuous-drift comparison reached 3.143 in the two other target scans and 2.538 in the three reference scans, below 5.359. Eleven of twelve rows contributed positively. Omitting the strongest row without refitting leaves 5.638 on the original normalization. The first and second parts favor +0.15 and +0.20 Hz/s. A stationary fit scores 3.334. None of the 342 corresponding tests at other recorder offsets crossed threshold. These checks describe the selected maximum. Noise and intermittent interference remain possible. We cannot infer modulation or a source from this single scan.

The [six pilot pairs](ata-scans.csv) completed on December 22 gave one top-four target rank and zero reversed. Among 81 positions, 15 matched or exceeded this count difference. The target peak ranked 15th and fell to 21st when its strongest visit was removed. The [reserved test](pilot-control.json) fixes 35 other visits for a separate comparison. [Pilot inputs](ata-samples.json)

The 25 new catalogue records include 24 near 7272.244 and 7272.298 MHz. Both frequencies also occur in comparisons involving the reference scans. The other record links a target and reference near 7240.006 MHz. None provides an independently confirmed repeat.

![Selected interval in its scan and comparison frequencies in the other five visits](waterfall.png)

![Slope sensitivity within the selected fit](stability.png)

[Visit comparisons](recurrence.csv) · [Median lines](median-lines.csv) · [Contributions](contributions.csv) · [Time profile](profile.csv) · [Receiver checks](instrument.json) · [Slope fits](stability.csv) · [Additional fits](secondary-stability.json)

## Recovering incomplete comparisons

The comparison includes 17 tests completed in the preceding report. These provide a regression check only. We verified all 777 shared channels in each row before shifting the slice. Scores from the two slices must not be added together.

The [cross-strip table](bridge.csv) recovered 17 of 17 comparisons. 0 passed threshold. Repeated historical checks are counted only as validation. Missing comparisons do not constitute null results.

![Available trials before and after extending the coverage](bridge.png)

## Two independent telescope checks on the reserved visits

**Neither Green Bank fit showed an excess of strong visits in the target beam.** We excluded the six pilot visits at each frequency and used the [35 reserved visits](../2026-12-20/pilot-control.json) from July 8, 2025. All 70 frequency checks share 35 observing times. The ATA measurements precede the Green Bank observations of December 18, 2025.

| Fixed profile | Top-four visits, target / reversed | Positions matching or beating the difference | Target / reversed peak rank | Target peak rank after removing the strongest visit |
|---|---:|---:|---:|---:|
| [7134.655483 MHz, −0.65 Hz/s](previous/ata-scans.csv) | 1 / 2 | 68 of 81 | 6 / 41 | 81 |
| [7246.003161 MHz, +0.10 Hz/s](second/ata-scans.csv) | 1 / 2 | 63 of 81 | 49 / 29 | 57 |

The first profile was a [97.35 s Green Bank fit](previous/selection.json). Its best ATA contrast ranked sixth, but this depended on one visit, as in the [pilot](../2026-12-20/second/ata-scans.csv). Without the best visit the anchor ranked last. The [18.25 s fit](second/selection.json) already admitted a stationary explanation at Green Bank. Neither result warrants a claim of recurrence. In both tests, 112 of 128 grouped beam assignments gave a count difference at least as large as observed at the anchor.

![Reserved ATA visits at both frequencies and differences across comparison positions](ata.png)

The target beat the reversed contrast in 16 and 18 of 35 visits respectively. Target minus reversed median scores were −0.120 and −0.043, at ranks 59 and 45 of 81. Median power correlations between simultaneous beams were 0.048 and 0.024 compared with 0.049 and 0.056 at nearby positions. Allowing all 81 slopes produced a rank-one maximum in the reversed direction at 7134.655483 MHz. A high isolated rank after varying the drift is therefore insufficient to identify a source.

[Count and median controls](exchange.json) · [First power check](previous/background.json) · [Second power check](second/background.json) · [First slope check](previous/robustness.json) · [Second slope check](second/robustness.json) · [First inputs](previous/ata-samples.json) · [Second inputs](second/ata-samples.json)

## Could another observing date resolve this?

The [July 30 ATA archive](https://bldata.berkeley.edu/ATLAS/ATA_ATLAS/2025-07-30-05:06:40/) contains nine target visits in UVH5 format. All nine list the same 28 band directories and matching tuning lists in the sampled status files. We checked all 28 center frequencies and widths in the first visit. The gap between nominal bands spans approximately 5336–7664 MHz, including both tested anchors and the earlier [7181.664372 MHz candidate](../2026-12-20/median-check.json). These visits contribute **no coverage at those frequencies**. No UVH5 visibility data were interpreted as beam spectra.

![July 30 nominal sub-band coverage and the three frequencies in the gap](session.png)

[Metadata, direct links and hashes](session-check.json) · [Session inventory code](session_check.py)

[Sheikh et al., Table 1](https://arxiv.org/pdf/2512.18142) list the July 8 session covering this band in their campaign. The tested frequencies lie outside the 7300–7307 MHz interference interval in Table 4. Other interference remains possible. The [Green Bank survey](https://seti.berkeley.edu/atlas/) reported no artificial emission localized to the target using different selection criteria. Our work does not change that conclusion. The [SETI@home Nebula interface](https://setiathome.berkeley.edu/nebula/) was offline. No historical records were added from that interface.

## Validation and additional searches

The 58 OpenCL batches took 21.672 s summed across blocks, excluding acquisition and setup. There were 348 reference comparisons and 0 fallbacks. Each ranking preserved all 1,856 windows. The full pair comparison took 2.211 s.

* **Four families.** The search for spikes, Gaussian profiles, triplets and pulse trains up to ±50 Hz/s evaluated 668,160 fits and 37,135,170,480 track trials in 221.269 s. Another 727,496,784 edge trials were unavailable.
* **Weak repeats.** The separate search marked 15 of 1,856 windows in 25.658 s. The fixed control identified 0 with scores of at least three in every reference scan. It took 0.021 s and removed none.
* **Voltage channel 3.** The acquisition timed out with 42 of 80 fragments cached. No new voltage channel or intermediate drift coverage is counted here. Channel zero remains a control.

## Additional controls on the December 21 snapshot

* **Injected signals.** Out of 144 evaluation cases, the straight and pooled fits each recovered 46, with 10 and 12 control marks respectively.
* **Interference model.** The Brier score was 0.16845 versus 0.16819 for the constant predictor. Lower is better, so there is no demonstrated gain.
* **Repeat archive.** The snapshot spans 97,152 measurements and 674 ATA comparisons at 41 observing times, before the six new pilot pairs. It includes 60 same-frequency pairs, 34 involving both directions.
* **Patterns.** Separate shapes recovered 79 of 144 with 22 control marks. The search retained all 994 original crossings and flagged 1,068 additional rows.
* **Experimental variants.** The generated method recovered 81 of 144 with 25 control marks. Its 486 additional rows overlapped 186 pattern additions. No variant was adopted.
* **Atlas.** The six steps took about 52 seconds. The [live atlas](https://mcgee1704.github.io/open-seti-atlas/) and [aggregate data](../../../research/public/summary.json) track the latest verified section.

[Exact resume inventory](inventory.json) · [Original archive](https://bldata.berkeley.edu/ATLAS/) · [Direct inputs](sources.json)
