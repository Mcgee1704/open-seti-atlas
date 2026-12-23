# Short drift search · December 23, 2026

**All nine distinct matching pairs involving this section fall near two previously flagged C-band lines.** Both lines also appear in reference directions. No signal has independent confirmation of an extraterrestrial origin.

The 18 [match records](global-pairs.json) count each [pair](line-pairs.csv) twice because both frequency tests accept it. Six pairs lie near 7272.189600 MHz and three near 7272.135347 MHz. Every peak is within 4.20 Hz of its corresponding prediction, with fitted drift of 0 or +0.05 Hz/s. Seven pairs include a reference scan. The two target-only pairs each have a reference counterpart at the same line. This favors interference. The earlier targeted measurements used the same recordings, so agreement is a consistency check.

[All measurements](events.csv) · [Leads](leads.csv) · [Machine-readable interpretation](interpretation.json) · [Workflow and reproduction](METHODS.md) · [Checksums](SHA256SUMS) · [Wiki](https://github.com/Mcgee1704/open-seti-atlas/wiki/Short-drift-search-2026-12-23)

## Green Bank · Ninth strip

We measured **51 of 64 blocks** in strip nine of Green Bank blc26. Scans 0045–0050 observed 3I/ATLAS and nearby reference directions on December 18, 2025. The 1,632 windows added 9,792 measurements. Their centers range from 7160.794258 to 7313.226700 MHz with gaps. The inner bins cover 4.669189 MHz in total. At the acquisition cutoff 12 scan slices were cached but unscored and 66 were missing. These provide no null result. The [earlier diagnostic overlap](overlap.json) affects 10 windows, including margins. No scores were excluded.

![Availability and crossing rates in six scans](coverage.png)

The target produced **390** threshold crossings and the reference **420** out of 4,896 fits each. The difference was -0.61 percentage points. The central 95% block bootstrap interval was -1.80 to +0.59 points. At least the observed target count occurred in 7 of eight paired and 19 of 20 unrestricted label assignments. These estimates describe one epoch.

The [catalogue](global-pairs.json) now contains 18,016 windows, 9,158 crossings and 69 match records across the two hypotheses. Of the matches, 18 involve this section. We evaluated 5,909,056 comparisons per hypothesis involving at least one new event. The 81 exploratory tolerance settings gave 24–82 matches. The [single-row search](pulses.json) recorded 174 target and 187 reference crossings. There were 31 pairs within two bins.

[Coverage](coverage.json) · [Input slices and hashes](samples.json) · [Counts per block](counts.csv) · [Comparison](comparison.json) · [Label controls](labels.json)

## Testing the four lines at different receiver settings

**GBT-61027-blc26-COMB-7272** appeared at four predicted frequencies in both target and reference directions in the [earlier C-band test](../2026-12-22/prediction.csv). We rechecked its exact recorder coordinates at three other tunings. These 72 new measurements are targeted controls. The 24 C-band measurements are reused.

| Setting and scans | Target top-two / 12 | Reference top-two / 12 | Flagged positions / 4 | Median contrast (dB) |
|---|---:|---:|---:|---:|
| L · 0013–0018 | 1 | 1 | 0 | −0.023 |
| S · 0029–0034 | 0 | 0 | 0 | −0.017 |
| C · 0045–0050, reused | 12 | 12 | 4 | +2.662 |
| X · 0061–0066 | 2 | 0 | 0 | −0.034 |

![Rank at the same four recorder coordinates for each tuning and scan](retune.png)

No other tuning reproduced the pattern. At each position the criterion was rank 1 or 2 among 41 positions in at least two of three reference visits. The two high X-band target ranks were at a single position with no corresponding reference ranks. This is insufficient to identify a new source.

The result weakens the hypothesis of a permanent artifact tied to these recorder coordinates across all settings. The receiver band and observing time changed together. A local emitter, tuning-dependent electronics and time-variable interference remain possible. The other tunings do not sample 7272 MHz. A decisive check would place the same radio frequency at different recorder offsets in simultaneous observations. Preserve the affected data and flag the C-band pattern for interference review.

[Rank and contrast table](retune.csv) · [Count summary](retune.json) · [Original inputs and hashes](retune-inputs.json) · [Tuning inventory](tunings.json)

### The four lines vary together

In the [single-integration search](pulses.csv), 30 of 31 close pairs came from the two line windows in block 14. The other pair joined reference scans 0046 and 0048 at about 7263.40371 MHz. The two block 14 lines peaked in the same time row in each target scan, but at different rows in the references.

To test whether that distinction extends beyond the maxima, we compared all 49 time rows across all four predicted lines. The median of six pairwise correlations ranged from 0.381 to 0.592. In **all six scans**, including all three references, the predicted group ranked first among 41 groups. Removing the three strongest rows per group left the same ranking. Shared variability in both directions favors a common interfering process. The coincidence of the target peaks alone is weak evidence for directionality. This exploratory comparison reuses previously inspected data and does not locate the emitter.

![Correlations at the four frequencies compared with shifted groups](synchrony.png)

[Time series in dB relative to local power](synchrony.csv) · [Correlations and controls](synchrony.json) · [Analysis](synchrony.py)

For comparison, [the same calculation at the other three tunings](synchrony-controls.json) gave median correlations between −0.097 and +0.089. The four recorder positions ranked first in zero of 18 scans, both before and after trimming. These results reuse the retuning data.

### Could those lines hide a repeating drift elsewhere?

We repeated the [directional comparison](labels.json) in two exploratory subsets. One left out recorder block 14. The other required absolute drift above 0.10 Hz/s. Both selected **GBT-61027-blc26-0049-C26-b8-f277504** at 7289.751701 MHz and −0.35 Hz/s. The two target scores (5.159 and 4.204) were below the primary threshold. The contrast ranked 11th of 20 label assignments and fifth of eight paired assignments in both subsets. The same observations drive both tests. Archive this as a low-priority comparison. No catalogue entries were removed.

[Label assignments](contrast.json) · [Input scores](anchor-scores.csv)

## Selected Green Bank fit

**GBT-61027-blc26-0045-C26-b52-f274432** · 7160.853442 MHz · 48.68 s · -0.85 Hz/s · score 6.411

The fixed-frequency comparison reached 2.376 in 2 other target scans and 2.468 in 3 references. Propagating the drift in the original window gave maxima of 2.415 and 2.673 across 2 other target and 3 reference visits respectively. [Adjacent-window checks](adjacent.csv) report any additional coverage.

Of 8 time rows, 8 contributed positively. Dropping the strongest row without refitting leaves 5.376 on the original scale. The best slopes for the two parts were -0.80 and -0.85 Hz/s. The best stationary fit scored 2.897. An [extended check](boundary.csv) across ±4 Hz/s gave 6.411 at -0.85 Hz/s. There were 0 crossings among 300 other checks at the corresponding recorder offset. These are selected fits without independent parameter errors.

The [six pilot pairs](ata-scans.csv) at the Allen Telescope Array on July 8, 2025 gave 0 target and 1 reversed top-four ranks. The difference ranked 80 of 81 including ties. The target peak ranked 69 and ranked 71 after removal of its strongest visit. The [other 35 visits](pilot-control.json) remain reserved for a fixed-profile test. The pilot measures the same received frequency at an earlier epoch. It cannot establish the emitter or exclude a shifted carrier. [Beam input hashes](ata-samples.json)

[Comparing all threshold crossings](compare-peaks.json), five target events including the selected one and one reference event reached the selected score (6.411 rounded). After dropping each event’s largest contribution, eight target and five reference events reached the selected residual score. Among eight-row fits the residual counts were 3 of 73 and 1 of 81. Persistence after a single row is removed therefore does not establish a source.

![Selected interval in its scan and comparison frequencies in the other five visits](waterfall.png)

![Selected eight rows and cumulative scores at matching times](detail.png)

[Pixel values](pixels.csv) · [Time contributions](profile.csv). The right panel fixes the same time rows in all scans. The recurrence tests below allow the start time to vary.

![Slope sensitivity within the selected fit](stability.png)

[Visit comparisons](recurrence.csv) · [Median lines](median-lines.csv) · [Contributions](contributions.csv) · [Time profile](profile.csv) · [Receiver checks](instrument.json) · [Slope fits](stability.csv) · [Additional fits](secondary-stability.json)

## Recovering incomplete comparisons

The first 18 rows check previously recovered comparisons, including the earlier edge now covered by the survey. [Available trials](bridge.csv) must not be added across overlapping windows.

The [cross-strip table](bridge.csv) recovered 23 of 26 comparisons. 0 passed threshold. Of the eight new comparisons, five were recovered and three remain open. Repeated historical checks are counted only as validation. Missing comparisons do not constitute null results.

![Available trials before and after extending the coverage](bridge.png)

## Two earlier candidates

### 7181.664372 MHz · sensitive to frequency adjustment

The [December 20 comparison](../2026-12-20/median-check.json) ranked the target-minus-reversed median contrast first on the 81-position grid. We reproduced the value (+0.482) and the original control counts before filling the 11 intervening integer channels per gap. The anchor remained first among 961 positions with the original ±2-channel adjustment. Removing that adjustment gave +0.281 and rank 42.

| Search at the same +0.50 Hz/s | Positions | Anchor rank | Exchanges reaching anchor at its frequency | Exchanges reaching anchor anywhere |
|---|---:|---:|---:|---:|
| Original | 81 | 1 | 2/128 | 3/128 |
| All integer centers | 961 | 1 | 2/128 | 39/128 |
| All centers, no adjustment | 961 | 42 | 1/128 | 128/128 |

![Median contrast with and without channel adjustment](grid.png)

The fixed-frequency and across-grid questions differ. When we let every exchange choose its strongest position, the apparent advantage weakened. The overlapping positions are correlated. The median statistic was selected after seeing the data. Keep **GBT-61027-blc26-0049-C26-b45-f165888** for an independent, frequency-registered observation with a preselected tolerance. The grid comparison adds no observing time.

[Contrasts](grid.csv) · [Ranks and exchanges](grid.json) · [Original beam inputs](../2026-12-20/previous/ata-samples.json)

### 7131.635557 MHz · two hits depend on scan timing

For **GBT-61027-blc26-0047-C26-b62-f246784**, both high-ranking visits used five integrations starting at zero-based row 9. We refitted the original 35 visits at +1.85 Hz/s after removing this option everywhere. The target and reversed top-four counts changed from 2 and 0 to 0 and 1. The count-difference rank fell from 18 to 65 among 81 positions. None of the other 14 single-start exclusions reduced the difference as far. When we removed every four- or five-row interval overlapping rows 9–13, one different target visit qualified, giving rank 29.

![Effect of excluding each five-row start from the allowed fits](timing.png)

Lower its priority pending an observation with a different scan schedule. Removing the winning intervals after selection can itself reduce a score. These checks do not identify an instrumental cause or establish a periodic signal.

[All refits](timing.csv) · [Summary](timing.json) · [Original beam inputs](../2026-12-22/second/ata-samples.json)

## Validation and additional searches

The 51 OpenCL batches took 18.293 s summed across blocks, excluding acquisition and setup. There were 306 reference comparisons and 0 fallbacks. Each ranking preserved all 1,632 windows. The full pair comparison took 2.767 s.

* **Four families.** The search for spikes, Gaussian profiles, triplets and pulse trains up to ±50 Hz/s evaluated 587,520 fits and 32,653,339,560 track trials in 209.259 s. Another 639,695,448 edge trials were unavailable.
* **Weak repeats.** The separate search marked 17 of 1,632 windows in 23.469 s. The fixed control identified 1 with scores of at least three in every reference scan. It took 0.010 s and removed none.
* **Voltage channel 4.** The 300 s acquisition and processing allowance expired during input transfer. 74 of 80 fragments were cached and verified. Blocks 75–80 are still missing. No new voltage coverage is claimed. Resume channel 4 before the next intermediate-rate check. Channel zero remains a control.

## Additional research checks

The six-step CPU run took about 49 seconds including startup and saving. The development, calibration and evaluation sets each contained 144 cases from disjoint sets of 31, 10 and 10 recorder blocks.

| Method | Recovered injections / 144 | Control marks / 144 |
|---|---:|---:|
| Straight | 50 (34.7%) | 12 (8.3%) |
| Pooled | 52 (36.1%) | 27 (18.8%) |
| Separate shapes | 79 (54.9%) | 31 (21.5%) |
| Generated | 82 (56.9%) | 41 (28.5%) |

* **Injected signals and controls.** All four methods used the same held-out cases. A control mark is a false alarm for the injection test. Actual archive signals may also occur in controls.
* **Interference model.** The Brier score over 3,648 test groups was 0.17026 versus 0.17010 for a constant prediction. Lower is better. The model showed no improvement.
* **Repetition and paired observations.** The cumulative research archive counts 76 same-frequency pairs, including 44 mixed target and reference pairs. This separate statistic uses the [research pipeline](../../../research/DAILY.md). The 762 ATA beam pairs share 41 observing times.
* **Patterns.** We checked all 9,792 scan measurements and retained all 810 primary crossings. The extra pattern search marked 639 additional target and 663 additional reference rows.
* **Experimental variants.** The generated method added 853 marks, of which 234 overlap the pattern additions. Across both methods 1,921 distinct additional rows remain for review. The higher recovery comes with many more control marks. No variant was adopted and no thresholds changed.
* **Atlas.** The [interactive sky view](https://mcgee1704.github.io/open-seti-atlas/) and [aggregate data](../../../research/public/summary.json) cover 108,096 Green Bank scan measurements with 9,158 primary crossings. All come from one Green Bank sequence. Multiple measurements can describe a single feature.

## Next observations

Resume strip nine with scan 0049 of block 50. Blocks 50, 51 and 53–63 remain open. Recheck all 12 cached slices before use. Test 7160.853442 MHz on the 35 reserved ATA visits and prioritize a new epoch for 7181.664372 MHz. The [historical SETI@home archive](https://setiathome.berkeley.edu/nebula/) was offline at the check. No historical observations were ingested.

[Exact resume inventory](inventory.json) · [Original archive](https://bldata.berkeley.edu/ATLAS/) · [Direct inputs](sources.json)
