# Short drift search · December 20, 2026

**No independent confirmation.** The 35 reserved ATA visits did not confirm the previous rising track under the planned test. A higher median target contrast at 7181.664372 MHz warrants a fresh observation. The eleven new Green Bank matches trace to one persistent line that is also strong in the reference directions.

[All measurements](events.csv) · [Leads](leads.csv) · [Machine-readable interpretation](interpretation.json) · [Workflow and reproduction](METHODS.md) · [Checksums](SHA256SUMS) · [Wiki](https://github.com/Mcgee1704/open-seti-atlas/wiki/Short-drift-search-2026-12-20)

## Green Bank · Seventh strip

We measured **64 of 64 blocks** of strip seven in scans 0045–0050 of 3I/ATLAS on December 18, 2025. The 2,048 windows added 12,288 measurements. Their centers range from 7128.750801 to 7313.409805 MHz. The inner channels cover 5.859375 MHz with gaps. All six scans were available for each block.

![Availability and crossing rates in six scans](coverage.png)

The target produced **543** threshold crossings and the reference **510** out of 6,144 fits each. The difference was +0.54 percentage points. The central 95% block bootstrap interval was -0.49 to +1.55 points. At least the observed target count occurred in 3 of eight paired and 5 of 20 unrestricted label assignments. These estimates describe one epoch.

The [catalogue](global-pairs.json) now contains 14,336 windows, 7,249 crossings and 26 match records across the two hypotheses. Of the matches, 11 involve this section. We evaluated 5,898,720 comparisons per hypothesis involving at least one new event. The 81 exploratory tolerance settings gave 10–34 matches. The [single-row search](pulses.json) recorded 233 target and 262 reference crossings. There were 15 pairs within two bins.

[Coverage](coverage.json) · [Input slices and hashes](samples.json) · [Counts per block](counts.csv) · [Comparison](comparison.json) · [Label controls](labels.json)

## Selected Green Bank fit

**GBT-61027-blc26-0047-C26-b23-f206848** · 7246.003161 MHz · 18.25 s · +0.10 Hz/s · score 6.422

The strongest eligible short fit spans three integrations. At +0.10 Hz/s it moves only about 1.83 Hz over the interval, less than one 2.794 Hz channel. A stationary fit already scores 5.903. Removing the strongest integration reduces the original score to 4.860. The first segment contains only one integration, so it cannot establish a drift direction. The highest other fixed target and reference scores were 2.233 and 3.327. No corresponding fit passed the threshold at the same recorder offset in 378 other tests. This is weak evidence for drift.

### Why eleven matches do not imply eleven sources

The [six distinct pairs](line-summary.json) involve just four scans at 7272.352359 MHz. Five pairs matched under both comparison rules. Two scans are on target (0045, 0047) and two are references (0048, 0050). Before subtraction the line ranked first by median power in all six pointings. It was among the four strongest positions in 49, 49 and 47 of 49 rows in the three reference visits. A fixed stationary 12-row fit crossed threshold in two target and two reference visits. Persistent interference is the most plausible explanation.

![Line persistence and stationary scores for all six pointings](persistence.png)

[Fixed line measurements](line-control.csv) · [Receiver replicas](replicas.json)

### An additional long fit

The [selected long fit](second/selection.json), GBT-61027-blc26-0049-C26-b61-f214016 at 7134.655483 MHz, lasted 97.35 s. Both halves preferred −0.65 Hz/s. All 16 contributions were positive and removing the strongest left 5.497 versus 6.038 originally. The other fixed target visits reached 2.907 and the references reached 3.446. This is one of three eligible long fits that met this additional selection. Its internal agreement is promising but does not demonstrate recurrence.

### Six-visit ATA pilots for both new fits

The [long fit](second/ata-scans.csv) reached rank 5 of 81 by maximum target contrast, versus 15 in reverse. Only one visit reached the top four, versus zero reversed. Without the strongest visit the maximum fell to rank 63. The [short fit](ata-scans.csv) reached rank 39 versus 3 reversed, with zero versus one top-four visit. Neither result establishes recurrence. The two pilots share six observing times. The next comparison prioritizes the long fit and uses [35 reserved visits](pilot-control.json) per frequency, excluding the pilots.

[Long-fit inputs](second/ata-samples.json) · [Short-fit inputs](ata-samples.json) · [All checks](ata-checks.json)

![Ranks in the two new six-visit ATA pilots](pilots.png)

### Short fit at 7246.003161 MHz

![Selected interval in its scan and comparison frequencies in the other five visits](waterfall.png)

![Slope sensitivity within the selected fit](stability.png)

[Visit comparisons](recurrence.csv) · [Median lines](median-lines.csv) · [Contributions](contributions.csv) · [Time profile](profile.csv) · [Receiver checks](instrument.json) · [Slope fits](stability.csv) · [Additional fits](secondary-stability.json)

## Recovering incomplete comparisons

The comparison includes 14 tests completed in the preceding report. These provide a regression check only. We verified all 777 shared channels in each row before shifting the slice. Scores from the two slices must not be added together.

The [cross-strip table](bridge.csv) recovered 15 of 17 comparisons including the historical checks. We then obtained the two missing slices at offset 231424 for scans 0045 and 0046. The [two edge tests](edge.csv) reached 2.069 and 2.006 over 210 trials each. All 17 comparisons are now complete, with zero crossings. The plot shows coverage before the two targeted downloads. These downloads are separate from the next full strip.

![Available trials before and after extending the coverage](bridge.png)

## Did the rising 7181.664372 MHz track recur?

**The planned comparison did not confirm the track.** A separate exploratory check found a contrast worth testing on another date. [GBT-61027-blc26-0049-C26-b45-f165888](../2026-12-19/selection.json) rose at +0.50 Hz/s over 48.68 s in the December 18, 2025 Green Bank observation. The Allen Telescope Array (ATA) observed this band on July 8, 2025. All 35 reserved beam pairs come from that one earlier date. The [six pilot pairs](../2026-12-19/ata-scans.csv) were excluded.

| Fixed-profile statistic | Pilot, 6 pairs | Reserved, 35 pairs |
|---|---:|---:|
| Target / reversed top-four visits | 2 / 0 | 4 / 2 |
| Positions at least as strong by count difference, out of 81 | 1 | 19 |
| Maximum contrast rank, target / reversed | 14 / 40 | 61 / 46 |

At the anchor, 32 of 128 grouped beam assignments gave at least the observed count difference of two. All 128 did so somewhere in the grid. Removing the strongest visit left the target maximum at rank 63. All four top-four target visits occurred among the first 17. Allowing 81 slopes changed the maximum to rank 68. These tests give little support for recurrence of an exceptional peak.

![Target and reversed beam ranks in the reserved set and count differences by frequency](ata.png)

[Visit ranks](previous/ata-scans.csv) · [Fits](previous/ata-events.csv) · [Beam assignments](exchange.json) · [Removal check](previous/deletion.csv) · [Hashes and archive locations](previous/ata-samples.json)

### A weaker, more frequent contrast

After seeing the ranks, we examined the median of the best contrast in each visit. This changes the question from how often a fit ranks near the top to how consistently one beam scores higher. The target won 26 of 35 paired comparisons. Its median was 2.353 versus 1.871 reversed. The difference of 0.482 ranked first among 81 positions. The median of paired differences ranked second. Omitting each five-visit group in turn gave ranks 1–4. The difference decreased from 0.536 in the first 17 visits to 0.235 in the last 18.

Two of 128 beam assignments reached this median difference at the anchor and three did so somewhere in the grid. Independent row shuffles within visits reached it once in 255 trials at the anchor and eight times anywhere. Shuffling two-row blocks gave four and eleven respectively. Both shuffles kept simultaneous beams paired. The [time-order tests](time-control.json) and [block checks](pairs-control.json) used the same observations. These counts do not account for choosing this statistic after inspection.

![Contrast per visit, rank versus slope and two time-shuffle distributions](time-order.png)

The target median also ranked first at −0.30 and +0.55 Hz/s. Allowing each fit to choose any tested slope reduced the median rank to 53. Even without fitting drift the median peak power in the five central bins ranked first in the target beam. Median simultaneous correlation was 0.061 versus 0.051 at nearby positions. Changes in local spectral power, beam response or interference could therefore affect the result. A trajectory across multiple visits has not been measured. No modulation is established.

[Median checks](median-check.json) · [Slope ranks](previous/drift.csv) · [Power controls](previous/background.json) · [Single rows](time-control.csv) · [Two-row blocks](pairs-control.csv)

**Recommendation.** Keep this candidate for a new epoch. Freeze the median difference at +0.50 Hz/s, the 81 positions, durations and beam reversal before opening new data. Repeat with a retuned receiver, simultaneous reference directions and an independent observatory. Test a motion-corrected prediction separately. A fixed received frequency months apart is a limited hypothesis.

[Sheikh et al., Tables 1 and 4](https://arxiv.org/pdf/2512.18142) list only one ATA session covering this frequency. It is outside the 7300–7307 MHz exclusion interval. That does not rule out interference. The [Green Bank survey](https://seti.berkeley.edu/atlas/) reported no artificial emission localized to the target using different selection criteria. The [SETI@home Nebula interface](https://setiathome.berkeley.edu/nebula/) was offline. No historical measurements were added from that interface.

## Validation and additional searches

The 64 OpenCL batches took 31.407 s summed across blocks, excluding acquisition and setup. There were 384 reference comparisons and 0 fallbacks. Each ranking preserved all 2,048 windows. The full pair comparison took 1.580 s.

* **Four families.** The search for spikes, Gaussian profiles, triplets and pulse trains up to ±50 Hz/s evaluated 737,280 fits and 40,976,739,840 track trials in 255.956 s. Another 802,755,072 edge trials were unavailable.
* **Weak repeats.** The separate search marked 13 of 2,048 windows in 29.320 s. The fixed control identified 0 with scores of at least three in every reference scan. It took 0.047 s and removed none.
* **Voltage channel 2.** We verified all 80 blocks of [blc23 scan 0013](https://bldata.berkeley.edu/ATLAS/GB_ATLAS_raw/blc23_guppi_61027_17226_DIAG_3I_ATLAS_0013.0000.raw), reusing 75 cached inputs and fetching five. One new channel was completed in 78.031 s including 57.035 s for input. No fallback occurred. Channel 0 serves only as a control. Channel 1 was counted previously. The original 17 rates marked 177 of 10,240 windows. The 16 intermediate rates checked 163,840 additional maxima in 23.860 s. The separate 33-rate rule marked 112 windows, 103 shared with the original list. Retaining all original marks and nine additional ones gives 186 for review. Two original windows are within one bin of baseband DC. Check them with a different tuning. None of the nine additions is a DC flag. A denser grid adds no observing time and does not by itself establish increased sensitivity at equal false-alarm rate.

## Additional tests and atlas

The six steps took about 62 seconds. These comparisons do not change the main catalogue.

1. **Injected signals.** The straight reference recovered 57 of 144 held-out examples (39.6%) with 10 control marks. Pooling recovered 57 with 18 controls. Separate shapes recovered 83 (57.6%) with 25 controls.
2. **Interference model.** Across 2,912 held-out examples the Brier score was 0.16355 versus 0.16338 for a constant prediction. Lower is better. The fitted model showed no improvement.
3. **Repeat and comparison archive.** We retained 86,016 Green Bank measurements and 604 paired ATA checks across 41 visits. Across all frequencies the nominal and reversed beams gave 42 and 28 top-four ranks. Reuse of scans prevents treating these checks as independent observations. The same-frequency archive and the two-hypothesis catalogue count matches differently.
4. **Patterns.** All 1,053 primary crossings were retained. This pass added 664 target and 598 reference marks outside the primary set. These are exploratory selections.
5. **Experimental variants.** Across 30 variants, the selected method recovered 85 of 144 (59.0%) with 30 control marks. Two extra recoveries cost five extra control marks relative to separate shapes. This method added 1,043 marks outside the primary set, 244 shared with the pattern pass. No variant was adopted.
6. **Atlas.** The two exploratory passes added 2,061 distinct review entries. The [aggregate data](../../../research/public/summary.json) and [interactive sky atlas](https://mcgee1704.github.io/open-seti-atlas/) show pointing directions. They do not establish source positions.

Next, prioritize the reserved visits for the 97.35 s fit, start strip eight at offset 231424 in scans 0045–0050, and continue the voltage survey with channel 3. A new observing date remains the most informative test for 7181.664372 MHz.

[Exact resume inventory](inventory.json) · [Original archive](https://bldata.berkeley.edu/ATLAS/) · [Direct inputs](sources.json)
