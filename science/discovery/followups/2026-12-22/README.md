# Short drift search · December 22, 2026

**All 64 blocks of strip eight are complete.** The most informative result is a pattern of regularly spaced lines that also appear in reference directions. Four predictions in previously unmeasured frequency slices ranked first in all 24 Green Bank comparisons. This favors interference. No extraterrestrial signal has been confirmed.

[All measurements](events.csv) · [Leads](leads.csv) · [Machine-readable interpretation](interpretation.json) · [Workflow and reproduction](METHODS.md) · [Checksums](SHA256SUMS) · [Wiki](https://github.com/Mcgee1704/open-seti-atlas/wiki/Short-drift-search-2026-12-22)

## Green Bank · Eighth strip

We measured the **last 6 blocks** of strip eight in scans 0045–0050 of 3I/ATLAS on December 18, 2025. The 192 windows added 1,152 measurements. Their centers range from 7128.659248 to 7178.552628 MHz. The inner channels cover 0.549316 MHz with gaps. We recovered 12 missing scan slices and verified 24 cached ones. The [first 58 blocks](../2026-12-21/README.md) and this section together contain **2,048 windows and 12,288 measurements**. There were 539 target and 560 reference crossings out of 6,144 fits in each direction. [Combined counts and provenance](reconciliation.json)

![Availability and crossing rates in six scans](coverage.png)

The target produced **49** threshold crossings and the reference **56** out of 576 fits each. The difference was -1.22 percentage points. The central 95% block bootstrap interval was -3.30 to +1.04 points. At least the observed target count occurred in 8 of eight paired and 16 of 20 unrestricted label assignments. These estimates describe one epoch.

The [catalogue](global-pairs.json) now contains 16,384 windows, 8,348 crossings and 51 match records across the two hypotheses. Of the matches, 0 involve this section. We evaluated 725,945 comparisons per hypothesis involving at least one new event. The 81 exploratory tolerance settings gave 22–61 matches. The [single-row search](pulses.json) recorded 22 target and 23 reference crossings. There were 0 pairs within two bins.

[Coverage](coverage.json) · [Input slices and hashes](samples.json) · [Counts per block](counts.csv) · [Comparison](comparison.json) · [Label controls](labels.json)

## A regularly spaced pattern near 7272 MHz

**GBT-61027-blc26-COMB-7272** is a reference feature for future interference checks. Three near-stationary peaks in the [earlier catalogue](../2026-12-21/global-pairs.json) suggested a spacing of about 54.25 kHz. We tested ten higher frequencies. Nine had enough data. Four successive positions stood out in at least two reference scans. The tenth test, step 11, fell outside the usable interval.

The residuals at steps 2–5 increased with frequency. Fitting those reference measurements gave an estimated spacing of **54,253.27 Hz**. Recentring the comparison recovered all five remaining higher positions in at least two reference scans. This adjustment was exploratory and reused the same observations. [Initial ranks](spacing.csv) · [Adjusted ranks](refined.csv) · [Fit](spacing.json)

![Rank by scan and spacing step on the original and revised grids](spacing.png)

### Four predictions on fresh frequency slices

We froze the revised grid before fetching steps −2 through −5. The corresponding frequencies were 7272.189600, 7272.135347, 7272.081094 and 7272.026841 MHz. All four ranked **first among 41 positions** in each of the three target and three reference scans. The peak missed its prediction by at most one 2.79 Hz channel. Each position used the maximum within ±8 channels. These 24 ranks share an instrument and observing session.

[Predictions and offsets](prediction.csv) · [Green Bank inputs](prediction-inputs.json) · [ATA inputs](comb-inputs.json) · [Both telescopes](comb-control.csv)

![Power contrast for the four predictions at Green Bank and the ATA](prediction.png)

At Green Bank the median peak contrast above neighboring control peaks was +2.61 dB on target and +2.71 dB in reference scans. At the ATA just one of 24 target and one of 24 reference tests ranked in the first two positions. The median contrasts were −0.01 and +0.04 dB. The ATA comparison covers six pilot visits in July, months before the December Green Bank session. These are separate static-frequency tests and add no survey windows.

**Interpretation.** The pattern predicts real spectral structure in the Green Bank recording. Comparable strength in all three reference directions argues against localization to 3I/ATLAS. The observations cannot distinguish a local emitter from a receiver artifact, and a negative comparison at a different epoch cannot rule out variability. Change the receiver tuning and repeat simultaneously at another site. Keep all original crossings.

## Selected Green Bank fit

**GBT-61027-blc26-0047-C26-b62-f246784** · 7131.635557 MHz · 73.01 s · +1.85 Hz/s · score 6.001

Only scan 0047 crossed the primary threshold at this window. The strongest comparison at a fixed frequency reached 2.522 in two other target scans and 1.933 in three reference scans. Propagating the drift gave maxima of 2.785 and 1.873. The latter includes a restored [scan 0050 check](adjacent.csv) with score 1.706.

Eleven of twelve time rows contributed positively. Dropping the strongest row without refitting leaves 5.343, just below the primary threshold of 5.359 on the original normalization. The half-interval fits favored +1.75 and +2.00 Hz/s. Because the second reached the edge, a [wider scan](boundary.csv) checked −4 through +4 Hz/s in 0.05 Hz/s steps at this frequency and duration. The best full-interval fit stayed at +1.85 Hz/s. None of the 30 other recorder comparisons in this section crossed threshold. A single selected maximum cannot establish a modulation, direction of origin or transmitter.

In the [six pilot pairs](ata-scans.csv) the anchor reached the top four zero times in the target beam and once in reverse. The difference ranked 79th of 81 including ties. These visits were excluded from the reserved comparison.

![Selected interval in its scan and comparison frequencies in the other five visits](waterfall.png)

![Slope sensitivity within the selected fit](stability.png)

[Visit comparisons](recurrence.csv) · [Median lines](median-lines.csv) · [Contributions](contributions.csv) · [Time profile](profile.csv) · [Receiver checks](instrument.json) · [Slope fits](stability.csv) · [Additional fits](secondary-stability.json)

## Recovering incomplete comparisons

The first 17 tests were already complete. The [extra input](edge/samples.json) for scan 0045 at 7175.532010 MHz increased coverage from 204 to 220 of 220 allowed trials. Its best score was 2.111. We verified all 777 shared channels in each row before shifting the slice. Scores from the two slices must not be added together.

The [cross-strip table](bridge.csv) recovered 18 of 18 comparisons. 0 passed threshold. Repeated historical checks are counted only as validation. Missing comparisons do not constitute null results.

![Available trials before and after extending the coverage](bridge.png)

## Independent telescope · ATA

The 35 reserved visits at each frequency on July 8, 2025 exclude the six pilot pairs. Both profiles use the same visits. The primary comparison is the number of visits in the top four positions for the target minus that count for the reversed beams. Rank counts ties across 81 positions. Swaps reverse seven groups of five visits together across both profiles.

| Frequency (MHz) | Target / reversed top four | Difference rank | Swaps at least as large / 128 | Target wins / 35 | Median difference | Peak rank before / after removing best visit |
|---|---:|---:|---:|---:|---:|---:|
| [7266.387850](previous/ata-scans.csv) | 1 / 2 | 67 | 96 | 20 | -0.031 | 33 / 65 |
| [7131.635557](second/ata-scans.csv) | 2 / 0 | 18 | 32 | 20 | +0.053 | 37 / 50 |

![Direction ranks and differences across all comparison positions](ata.png)

[Primary and secondary controls](exchange.json) · [First profile](previous/robustness.json) · [Second profile](second/robustness.json) · [First beam powers](previous/background.json) · [Second beam powers](second/background.json)

These tests look at the same received frequency months apart. They cannot exclude a transient or a source with a different received frequency. The [ATA campaign, Table 4](https://arxiv.org/pdf/2512.18142) lists an interference interval at 7300–7307 MHz. Neither anchor falls there. That fact cannot rule out other interference. Our separate search does not change the [Green Bank survey conclusion](https://seti.berkeley.edu/atlas/). The [SETI@home Nebula portal](https://setiathome.berkeley.edu/nebula/) still reported offline on December 22. We obtained no historical data there.

**Priority.** Retain 7131.635557 MHz for a new epoch behind the earlier [7181.664372 MHz follow-up](../2026-12-20/median-check.json). At 7131.635557 MHz two target visits ranked second and fourth, versus no reversed top-four visit. However, 18 of 81 positions matched or exceeded this difference. At the fixed anchor 32 of 128 grouped exchanges did at least as well. Across the two grids every assignment had at least one such position. The 7266.387850 MHz profile had fewer high target ranks than reversed ranks. Lower its priority.

Both high 7131.635557 MHz visits favored the same start row (9, counting from zero) and duration (five integrations). The [retrospective timing check](timing.json) found this kind of repetition at four of the 81 target positions and two reversed positions for this profile. Test whether it follows scan timing by changing the start schedule as well as receiver tuning. This coincidence was noticed after selection.

## Validation and additional searches

The 6 OpenCL batches took 2.156 s summed across blocks, excluding acquisition and setup. There were 36 reference comparisons and 0 fallbacks. Each ranking preserved all 192 windows. The full pair comparison took 1.699 s.

* **Four families.** The search for spikes, Gaussian profiles, triplets and pulse trains up to ±50 Hz/s evaluated 69,120 fits and 3,841,569,360 track trials in 23.878 s. Another 75,258,288 edge trials were unavailable.
* **Weak repeats.** The separate search marked 1 of 192 windows in 3.356 s. The fixed control identified 0 with scores of at least three in every reference scan. It took 0.004 s and removed none.
* **Voltage channel 3.** We reused 42 cached fragments and acquired 38 more to complete blocks 1–80 of [blc23 scan 0013](https://bldata.berkeley.edu/ATLAS/GB_ATLAS_raw/blc23_guppi_61027_17226_DIAG_3I_ATLAS_0013.0000.raw). Channel 3 adds one channel. Channel zero remains a control. The original 17 rates marked 170 of 10,240 windows in 249.141 s including 229.087 s for inputs. The 16 intermediate rates added six marks, retaining all original marks, in 12.058 s. The resulting 176 include two estimates near baseband DC. Retuning is needed to test a receiver origin. The 33-rate diagnostic checks one best estimate per window. It changes neither Fourier resolution nor the primary threshold. Its combined false-alarm rate has not been calibrated.

## Additional research checks

The six-step CPU run took 10.346 s of processing, about 14 s including startup and saving.

* **Injected controls.** Three development blocks, two calibration blocks and one evaluation block supplied 48, 32 and 16 cases. The groups were too small for a calibrated comparison. Recovery and false-alarm rates are unavailable.
* **Interference model.** Across 3,328 test groups, the Brier score was 0.16879 versus 0.16856 for a constant prediction. Lower is better. The model did not improve the baseline.
* **Repetition and paired observations.** The cumulative archive contains 60 same-frequency pairs, including 34 mixed target and reference pairs. The 756 ATA pairs share 41 observing times. The 48 additional static-frequency beam measurements are counted separately.
* **Patterns.** We checked all 1,152 scan identifiers and retained all 105 crossings. Uncalibrated pattern scores remain local.
* **Experimental variants.** Too few independent blocks were available for the generated variant. No variant was adopted and no thresholds changed.
* **Atlas.** The [interactive sky view](https://mcgee1704.github.io/open-seti-atlas/) and [aggregate data](../../../research/public/summary.json) cover 98,304 Green Bank scan measurements with 8,348 crossings. Counts represent measurements of one Green Bank sequence. They do not measure the number of sources.

[Exact resume inventory](inventory.json) · [Original archive](https://bldata.berkeley.edu/ATLAS/) · [Direct inputs](sources.json)
