# Short drift search · December 19, 2026

**No independently confirmed signal.** All 64 blocks of the sixth strip are complete. No new pair met the original repeat criteria. A short rising track at 7181.664372 MHz warrants a held-out check. A stronger, almost stationary feature appears prominently in all three reference scans.

[All measurements](events.csv) · [Leads](leads.csv) · [Machine-readable interpretation](interpretation.json) · [Workflow and reproduction](METHODS.md) · [Checksums](SHA256SUMS) · [Wiki](https://github.com/Mcgee1704/open-seti-atlas/wiki/Short-drift-search-2026-12-19)

## Green Bank · Sixth strip

We measured **64 of 64 blocks** of strip six in scans 0045–0050 of 3I/ATLAS on December 18, 2025. The 2,048 windows added 12,288 measurements. Their centers range from 7128.842354 to 7313.501358 MHz. The inner channels cover 5.859375 MHz with gaps. All six scans were available for each block.

![Availability and crossing rates in six scans](coverage.png)

The target produced **525** threshold crossings and the reference **529** out of 6,144 fits each. The difference was -0.07 percentage points. The central 95% block bootstrap interval was -1.11 to +0.98 points. At least the observed target count occurred in 6 of eight paired and 13 of 20 unrestricted label assignments. These estimates describe one epoch.

The [catalogue](global-pairs.json) now contains 12,288 windows, 6,196 crossings and 15 matching pairs across the two hypotheses. Of the matches, 0 involve this section. We evaluated 4,978,990 comparisons per hypothesis involving at least one new event. The 81 exploratory tolerance settings gave 8–17 matches. The [single-row search](pulses.json) recorded 248 target and 251 reference crossings. There were 31 pairs within two bins.

[Coverage](coverage.json) · [Input slices and hashes](samples.json) · [Counts per block](counts.csv) · [Comparison](comparison.json) · [Label controls](labels.json)

## Selected Green Bank fit

**GBT-61027-blc26-0049-C26-b45-f165888** · 7181.664372 MHz · 48.68 s · +0.50 Hz/s · score 6.461

The fitted slope was +0.50 Hz/s in both halves. All eight rows contributed positively. Dropping the strongest row left a score of 5.701, above the original 5.359 cutoff. The other target visits reached at most 3.428 at fixed frequency and 2.056 with drift propagation. The corresponding reference maxima were 2.630 and 2.742. These are selected scores without a calibrated false-alarm probability. The feature lies away from the nominal recorder center. A transient interferer or a selected fluctuation remains plausible. No modulation is established.

The previous 7181.737666 MHz fit used the same recorder block and visit, about 73.294 kHz higher and with opposite drift. These two features are distinct.

### First independent observation

In [six ATA beam pairs](ata-scans.csv) from July 8, 2025, the anchor ranked 14th of 81 by maximum target contrast and 40th with beams reversed. It reached the top four in two visits versus zero reversed. The anchor alone reached this count difference among the 81 positions. In [64 beam assignments](pilot-control.json), 16 gave at least this difference at the anchor and 56 did so somewhere in the grid. This small pilot sampled every eighth visit starting with the first. The remaining 35 visits at this frequency were withheld. For that follow-up, keep the same anchor, +0.50 Hz/s slope, offsets and window grid. Compare target minus reversed top-four counts across all 81 positions on those 35 visits alone. Report the maximum contrast rank and sensitivity to removing the strongest visit separately. The holdout shares the pilot epoch and cannot establish celestial origin.

[Input hashes](ata-samples.json) · [Ranks](ata-summary.json) · [Independent checks](ata-checks.json)

### Could a weaker second visit have been missed?

Of 184,320 within-window scan pairs, 28,346 had exactly one crossing. Eight met the proximity cuts, including six mixed target and reference pairs. The new target pair at 7272.406612 MHz had scores of 6.886 and 5.081 at slopes of 0 and −0.05 Hz/s. Before median subtraction the line ranked first among 81 positions in every scan. It was among the four strongest positions in 49, 44 and 37 of 49 rows in the three reference visits. Persistent interference is a better explanation than a repeating directional source. The other target pair was already in the earlier strip at 7266.683824 MHz.

[Weaker companions](near-repeats.csv) · [Counts](near-repeats.json) · [Persistent line](visit-pair.csv)

![Reference persistence before subtraction and short fits after subtraction](persistence.png)

### Shape of the selected rising track

![Selected interval in its scan and comparison frequencies in the other five visits](waterfall.png)

![Slope sensitivity within the selected fit](stability.png)

[Visit comparisons](recurrence.csv) · [Median lines](median-lines.csv) · [Contributions](contributions.csv) · [Time profile](profile.csv) · [Receiver checks](instrument.json) · [Slope fits](stability.csv) · [Additional fits](secondary-stability.json)

## Recovering incomplete comparisons

Eight propagation tests from December 15 and 18 had only 634 of 1,740 possible start and frequency combinations. We verified all 777 shared channels in every time row before shifting the analysis slice. All eight tests now cover all 1,740 combinations. The largest score was 3.729, below the original threshold of 5.359. This excludes a repeat meeting that specific test within the sampled intervals. It cannot rule out a signal with changed drift or duration.

Including newly truncated comparisons, 14 of 14 tests were fully covered using the neighbouring strip and 0 crossed threshold. The [table](bridge.csv) identifies any remaining gaps. The original measurements remain unchanged.

![Available trials before and after extending the coverage](bridge.png)

## Did the two December 18 tracks recur at the Allen Telescope Array?

We checked the [earlier Green Bank selections](../2026-12-18/README.md) at the same received frequencies and slopes in 41 simultaneous ATA beam pairs on July 8, 2025. The 82 checks share one set of visits. Rank 1 means the anchor has the strongest contrast among 81 positions. Reversing the beams tests the opposite direction.

| Frequency and GBT slope | Target rank | Reversed rank | Target / reversed top-four counts | Target rank after removing the strongest visit |
|---|---:|---:|---:|---:|
| [7181.737666 MHz](previous/ata-scans.csv), −1.95 Hz/s | 8 | 20 | 4 / 5 | 20 |
| [7128.971978 MHz](second/ata-scans.csv), +0.50 Hz/s | 25 | 60 | 1 / 4 | 79 |

![Beam ranks over time and top-four count differences at all 81 positions](ata.png)

Neither anchor produced more top-four visits in the target beam. In 188 and 224 of 256 [grouped beam swaps](exchange.json) respectively, the fixed-position count difference was at least as large as observed. The median simultaneous power correlations were 0.035 and 0.048, versus 0.046 and 0.052 at neighbouring positions. Neither result identifies a source.

[First input hashes](previous/ata-samples.json) · [Second input hashes](second/ata-samples.json) · [First power comparison](previous/background.json) · [Second power comparison](second/background.json)

### Why the best free fit is insufficient

Allowing all 81 slopes raised 7181.737666 MHz to rank 3 among the 81 positions, even after removing its strongest visit. But the maximum used +0.50 Hz/s, opposite in sign to the original −1.95 Hz/s. This searches many more profiles. To see whether a preferred slope persisted, we chose the strongest slope separately for each position in visits 1–20 and carried it into visits 21–41. This exploratory split was designed after inspecting the full data.

![Early and late ranks compared with fixed slopes and slopes selected on early visits](transfer.png)

| Frequency | Early choice | Late rank at early choice | Late rank at GBT slope | Late target wins at early choice |
|---|---:|---:|---:|---:|
| [7181.737666 MHz](previous/transfer.csv) | +0.35 Hz/s | 12 | 5 | 9 / 21 |
| [7128.971978 MHz](second/transfer.csv) | +0.20 Hz/s | 38 | 9 | 5 / 21 |

At the original GBT slopes the target contrast exceeded the reversed contrast in 10 of 21 late visits at each frequency. The free fit merits retention for a new epoch. It does not show a consistent target advantage. Equal received frequency months apart can miss a source shifted by relative motion.

[First drift sensitivity](previous/robustness.json) · [Second drift sensitivity](second/robustness.json) · [First chronological test](previous/transfer.json) · [Second chronological test](second/transfer.json)

[Sheikh et al., Tables 1 and 4](https://arxiv.org/pdf/2512.18142) document the ATA observing dates and interference exclusions. The two anchors fall outside the excluded 7300–7307 MHz interval. Interference at other frequencies remains possible. The [Green Bank survey](https://seti.berkeley.edu/atlas/) reported no artificial emission localized to the target using different selection criteria. The [SETI@home Nebula interface](https://setiathome.berkeley.edu/nebula/) reported that it was offline after an initial timeout. No historical SETI@home measurements were added.

### A second visit near the Green Bank slope

[Individual free fits](previous/visit-profiles.csv) separate the two largest contrasts at 7181.737666 MHz. The strongest used +0.50 Hz/s over three integrations. The next used **−1.85 Hz/s** over two integrations (33.55 s) in scan `fil_60864_32822_65298645_JPLH_ATLAS_0001`. Its target score was 4.778 and the simultaneous reference scored −0.439. Both target rows contributed positively. The midpoint adjustment was −2 bins, at the edge of the allowed adjustment. At the original −1.95 Hz/s the same visit scored 3.715 and ranked first among the 81 positions within that visit.

![Fitted slopes by ATA visit and the narrower post-selection grid compared with nearby positions](visits.png)

After seeing the slopes we examined the four available rates within 0.10 Hz/s of the GBT value. The anchor ranked 1st for the largest target contrast over visits and 2nd for the second-largest. The corresponding reversed ranks were 42 and 14. With all slopes available, three target positions and one reversed position reached at least 4.778. With the exact GBT slope the second-largest contrast ranks 3rd in **both** directions. The outcome depends on the slope choice. Two samples do not demonstrate a continuous line between integrations. This is a follow-up candidate with a substantial selection effect, not independent confirmation.

[Control positions](previous/slope-controls.csv) · [Rank summary](previous/slope-controls.json) · [Visit-level scores at the GBT slope](previous/ata-events.csv)

For an independent test, fix the time span, midpoint convention, slope range and reference rule before examining another epoch. Include receiver retuning, independent interference monitors, simultaneous offset beams and a second observatory. Test a physically specified motion correction separately from the fixed received-frequency hypothesis. Keep the two earlier [7255.237403 MHz visits](../2026-12-14/next/leads.csv) on the same observing list.

## Validation and additional searches

The 64 OpenCL batches took 40.408 s summed across blocks, excluding acquisition and setup. There were 384 reference comparisons and 0 fallbacks. Each ranking preserved all 2,048 windows. The full pair comparison took 1.719 s.

* **Four families.** The search for spikes, Gaussian profiles, triplets and pulse trains up to ±50 Hz/s evaluated 737,280 fits and 40,976,739,840 track trials in 265.409 s. Another 802,755,072 edge trials were unavailable.
* **Weak repeats.** The separate search marked 22 of 2,048 windows in 29.629 s. The fixed control identified 2 with scores of at least three in every reference scan. It took 0.013 s and removed none.
* **Voltage channel 2.** The 300 s acquisition limit expired after 75 of 80 blocks from the [blc23 archive](https://bldata.berkeley.edu/ATLAS/GB_ATLAS_raw/blc23_guppi_61027_17226_DIAG_3I_ATLAS_0013.0000.raw). We verified the cached checksums for blocks 1–75. Resume at block 76. No channel was newly scored or rescored. Channel 0 remains a control only and channel 1 was counted earlier. The 17-rate search, 16 intermediate rates and channel-center check on channel 2 are pending. This gap is separate from the complete blc26 strip.

## Additional tests and atlas

The six steps took about 56 seconds in total. These tests use separate controls and do not change the main catalogue.

1. **Injected signals.** On the same 144 held-out examples the straight filter recovered 51 (35.4%) with 16 control marks. Pooling recovered 52 with 17 controls. Separate shapes recovered 81 (56.3%) with 23 controls. The gain comes with more false alarms on controls.
2. **Interference model.** Across 2,496 held-out examples the Brier score was 0.16415 versus 0.16380 for a constant prediction. Lower is better. The fitted model showed no improvement.
3. **Repeat and comparison archive.** We retained 73,728 Green Bank measurements and 557 paired ATA checks across 41 visits. Across all frequencies the nominal and reversed beams gave 37 and 25 top-four ranks. Reuse of scans prevents treating these checks as independent observations. This archive uses its own same-frequency count and does not replace the two-hypothesis catalogue.
4. **Patterns.** All 1,054 primary crossings were retained. This pass added 686 target and 592 reference marks outside the primary set. These are exploratory selections.
5. **Experimental variants.** Across 31 variants, the selected method recovered 81 of 144 with 27 control marks. It matched the separate-shape recovery with more control marks. It added 971 marks outside the primary set, 337 shared with the pattern pass. No variant was adopted.
6. **Atlas.** The two exploratory passes added 1,912 distinct review entries. The [aggregate data](../../../research/public/summary.json) and [interactive sky atlas](https://mcgee1704.github.io/open-seti-atlas/) distinguish pointing directions from inferred source positions.

Next, test the 35 reserved ATA visits and start strip seven at offset 198656 in scans 0045–0050. Resume the separate voltage acquisition at block 76.

[Exact resume inventory](inventory.json) · [Original archive](https://bldata.berkeley.edu/ATLAS/) · [Direct inputs](sources.json)
