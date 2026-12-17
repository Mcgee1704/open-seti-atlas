# Short drift search · 17 December 2026

**A 36.51 s track at 7301.823746 MHz appears in one target scan.** It does not recur in the other two target visits. Its frequency falls inside a band excluded for interference in an independent ATA survey. We retain the event for review. There is no independent confirmation of an extraterrestrial source.

[Measurements](events.csv) · [Leads](leads.csv) · [Interpretation for automated analysis](interpretation.json) · [Method and code](METHODS.md) · [Checksums](SHA256SUMS) · [Wiki](https://github.com/Mcgee1704/open-seti-atlas/wiki/Short-drift-search-2026-12-17)

## What was measured

We completed blocks **0–25 of 64** in the fifth blc26 frequency strip. The 832 new windows contribute 4,992 measurements in six Green Bank scans of 3I/ATLAS on 18 December 2025. Window centers range from 7240.262032 to 7313.592911 MHz. The combined width of the tested inner channels is 2.380371 MHz with gaps. We have now searched **9,024 windows** across the five strips. The [original 45 channels](../../gbt-0013.json) remain in the register. All [14 outstanding S-band checks for four candidates](../2026-12-14/s-check.csv) were completed on December 14.

![Complete and incomplete blocks by scan and crossing rates by pointing](coverage.png)

| Scan pair | Target above threshold | Reference above threshold | Difference |
|---|---:|---:|---:|
| 0045 / 0046 | 74 | 75 | −1 |
| 0047 / 0048 | 65 | 58 | +7 |
| 0049 / 0050 | 80 | 70 | +10 |
| Total | 219 / 2,496 | 203 / 2,496 | +16 |

The rate difference was +0.64 percentage points. The central 95% block bootstrap interval was −1.52 to +2.96 points. Two of eight paired label assignments and six of 20 unrestricted assignments reached at least the observed target count. Of the maxima above threshold, 211 target and 193 reference fits had nonzero slopes. There is no compelling evidence of an excess specific to the target.

The full-catalogue comparison added 1,523,414 comparisons per hypothesis involving at least one new event. None matched at the original frequency and slope tolerances. The 15 previously reported matches remain in the catalogue. Pair tests are dependent and one pair can qualify twice. A source could be missed if its drift changed or a stronger peak occupied the same window.

[Comparison](comparison.json) · [Counts per block](counts.csv) · [Label test](labels.json) · [Pair results](global-pairs.json) · [Coverage and next search](inventory.json)

## The strongest eligible fit

**GBT-61027-blc26-0049-C26-b4-f151552** starts about 85 s into scan 0049. It moves down by about 16.4 Hz over six integrations, with a fitted slope of −0.45 Hz/s. All six rows contribute positively. Removing the strongest row reduces the score from 6.187 to 5.154, below the original threshold of 5.359. This removal test has no independent calibration.

![The fitted interval in scan 0049 and the same frequencies in five other scans](waterfall.png)

The two halves favour −0.45 and −0.50 Hz/s, one grid step apart. Over the same selected interval, the best stationary fit within two channels scores 1.619. This supports a sloping feature in the selected samples. A selected noise peak or drifting interference can give the same pattern. There is no resolved message or established modulation.

![Slope checks on the full event and both halves](stability.png)

| Fixed duration and slope | Highest other target score | Highest reference score |
|---|---:|---:|
| Same event midpoint frequency | 3.150 | 2.847 |
| Propagated drift | 2.740 | 2.413 |

All 150 checks at the corresponding recorder position in other blocks stayed below threshold. None of the three OFF median lines ranked among the four strongest of 81 local positions. Across all leads, shifting to neighbouring slices completed all 46 truncated drift checks without an additional crossing. No fixed-profile target repeat survived. A separate single-integration search found 116 target and 127 reference crossings. Its sole close pair near 7272.515119 MHz occurred in target scan 0047 and reference scan 0048.

[Time profile](profile.csv) · [Waterfall values](pixels.csv) · [Slope fits](stability.csv) · [Repeat tests](recurrence.csv) · [Adjacent windows](adjacent.csv) · [Median lines](median-lines.csv) · [Recorder checks](instrument.json) · [Single rows](pulses.json)

### Interference and priority

[Sheikh et al., Table 4](https://arxiv.org/pdf/2512.18142) excluded 7300–7307 MHz in their ATA analysis because of interference. In our Green Bank data, 64 of the new window centers fall in this interval, with 30 threshold crossings across 384 measurements. We retained all of them. The ATA mask is a caution about that site and epoch. It does not identify a Green Bank transmitter.

In six July 8 [ATA pairs](ata-scans.csv) the strongest target contrast ranked 48th of 81 positions and the reverse contrast ranked 54th. No target pair ranked in the first four at this frequency. These data come from the interference-prone interval and provide no independent confirmation. [ATA input hashes](ata-samples.json)

Four target scores and one reference score stayed above the original threshold after removing the strongest row. None of the four produced a copy in the other tested recorder blocks. Two use the same local window offset in different blocks but their relative positions differ by about 268 bins and their drift signs disagree. The long fit at **7266.649247 MHz** (GBT-61027-blc26-0047-C26-b16-f157696, −1.75 Hz/s for 97.35 s) merits an independent check outside the ATA exclusion band. An OFF maximum in that window has a different slope and frequency. The exact profile did not repeat. This is a secondary choice made after inspecting the data. The older double event at 7255.237403 MHz still merits a new observing date.

[Contributions](contributions.csv) · [Additional receiver checks](replicas.json) · [Previous pair](../2026-12-14/next/leads.csv)


[Split fits for all four surviving targets](secondary-stability.json) show two 97.35 s tracks with identical preferred slopes in both halves. At 7266.649247 MHz, both halves favour −1.75 Hz/s. At **7249.103055 MHz**, both favour +0.45 Hz/s, with similar contributions (4.161 and 4.294 at the fitted profile). Scan 0050 also crosses the threshold in the second window at a different slope of −0.20 Hz/s. Both long target tracks come from scan 0047. Selection on the whole interval favours agreement. These are useful frequencies for a fresh observation, without independent evidence of a source.
## Did the 7164.236009 MHz event recur?

**The additional 35 ATA beam pairs do not confirm the event.** The original [GBT-61027-blc26-0045-C26-b51-f112640](../2026-12-16/selection.json) lasted 73.01 s with a fitted slope of +0.10 Hz/s. For that slope the strongest contrast in the held-out pairs ranked 23rd out of 81 positions, versus 55th after reversing the beams. Removing the strongest pair lowered the target rank to 33. The target contrast was greater in 19 of 35 pairs. The median simultaneous correlation was 0.052, close to the control median of 0.052.

![Target and reversed beam ranks in all held-out pairs](ata.png)

The target position ranked in the top four five times, versus once with the beams reversed. None of the 80 neighbouring positions reached that difference in the observed assignment. However, reversing the beam roles in whole groups of five gave a difference of at least four in **24 of 128** assignments at the anchor and **124 of 128** somewhere in the grid. This was an exploratory check after looking at the data. A result this sensitive to the comparison is insufficient for a claim of directional recurrence.

![Count difference by position and label assignment check](beam-check.png)

[Paired ranks](holdout/ata-scans.csv) · [Input slices and hashes](holdout/ata-samples.json) · [Sensitivity to drift and deletion](holdout/robustness.json) · [Beam comparison](beam-check.json) · [Simultaneous power](holdout/background.json)

### Availability of a second ATA date

[Sheikh et al., Tables 1 and 4](https://arxiv.org/pdf/2512.18142) list July 8 as the only high-band session among the five observing sessions in their study. We verified all 28 tuning records in the first listed target scan on each of July 3, 5, 9 and 10. The highest upper edge was 6375.75 MHz. None of those 112 tunings covers either 7164.236009 MHz or the [older pair at 7255.237403 MHz](../2026-12-14/next/leads.csv). This is missing coverage. The 35 pairs and the six pilot pairs use one ATA epoch. A new date with simultaneous on-source and off-source measurements, preferably at two sites, would provide a stronger test. [Metadata and hashes](tuning.json)

The [Green Bank survey team](https://seti.berkeley.edu/atlas/) reported no artificial emission localized to the target. Our shorter tracks and partial bandwidth have different selection criteria. Neither result excludes an intermittent source outside the sampled times and frequencies. The historical [SETI@home Nebula interface](https://setiathome.berkeley.edu/nebula/) reported that it was offline. No SETI@home records entered this analysis.

## Additional searches and checks

The OpenCL batch search took 17.902 s summed over blocks, excluding acquisition and setup. All 156 original-filter comparisons passed without fallback. Each ranking retained all 832 windows. The full pair search across ten sections took 0.903 s including its tolerance audit. The 81 exploratory settings gave 8–17 matches. Only the original setting determines the primary result.

* **Four signal families.** The spike, Gaussian, triplet and pulse-train search up to ±50 Hz/s processed 4,992 spectra in 123.622 s. It evaluated 299,520 fits and 16,646,800,560 distinct track trials. Another 326,119,248 edge trials were unavailable. These trials overlap and do not measure independent exposure.
* **Weak repeats.** The additional search marked 27 of 832 windows in 16.872 s. At two of these positions the fixed-channel score was at least three in every reference scan. That suggests persistent interference. A lower score cannot exclude interference. The fixed OFF check took 0.013 s, added no windows and removed none. All 27 remain available for review.
* **[blc23 voltage observation](https://bldata.berkeley.edu/ATLAS/GB_ATLAS_raw/blc23_guppi_61027_17226_DIAG_3I_ATLAS_0013.0000.raw).** The 300 s acquisition limit left 40 of 80 pieces verified for channel 1. No new or reused science channel was counted. Channel 0 is a control. Resume at piece 41 before running the 17-rate search, 16 intermediate rates and baseband DC check. The power track above lies away from the nominal recorder block center. This does not substitute for a voltage DC check.

## Method evaluation and sky atlas

[Aggregate measurements](../../../research/public/summary.json) · [Interactive atlas](https://mcgee1704.github.io/open-seti-atlas/) · [Evaluation procedure](../../../research/DAILY.md)

The supplementary CPU run took about 32 s. It preserved all 422 primary crossings by identifier. The following comparisons use the same section. Historical totals cover all sections.

| Check | Observation | Interpretation |
|---|---|---|
| Inserted signals and controls | On 96 held-out examples the straight filter recovered 37, pooled filters 37, separate shapes 54 and the generated variant 54. Control marks were 20, 21, 28 and 28 respectively. | Separate shapes improved recovery on curved and stepped tracks but marked more controls. Control marks can include real interference. |
| Interference model | Brier score 0.16249 versus 0.16214 for the constant predictor across 1,856 held-out groups. | Lower is better. The model did not improve on the constant. |
| Repeats and beam checks | 387 paired frequency checks across 41 ATA scans, up by 41 checks. No new primary Green Bank pair. | Multiple frequencies share the same visits. |
| Pattern search | 559 additional scan windows, 315 target and 244 reference. | Exploratory marks require independent checks. |
| Generated variants | 29 variants tested. The selected variant added 149 target and 149 reference windows beyond the primary list. Of these, 143 overlap the pattern additions. | No gain over separate shapes in the held-out trial. No variant adopted. |
| Atlas | 54,144 Green Bank scan measurements and 4,544 primary marks. | The plotted positions are telescope pointings. They do not localize a transmitter. |

## Next observation and remaining coverage

Seek simultaneous, independently tuned observations of 7255.237403 MHz, then 7266.649247 and 7249.103055 MHz. Compare drift after correcting for observatory motion and check whether a line moves with receiver tuning. For 7301.823746 MHz, obtain local interference monitoring at the same time.

Resume strip five at **block 26** and continue through 63, using offsets 133120–164864 in steps of 1024. Of the 228 scan blocks required, 90 are cached but unscored and 138 are missing. Revalidate cached data against archive versions and score complete six-scan blocks only. [Exact inventory](inventory.json) · [Scan coverage](coverage.json)
