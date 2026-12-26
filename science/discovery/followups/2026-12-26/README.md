# Green Bank strip 9 is complete

**The full strip has 507 target crossings and 509 reference crossings. Neither of the two short tracks has independent confirmation.** The final 13 blocks showed more target crossings than reference crossings. The earlier 51 blocks showed the reverse. All six pointings came from the same observation of 3I/ATLAS on 18 December 2025.

[Machine-readable assessment](interpretation.json) · [Measurements](events.csv) · [Earlier measurements](../2026-12-23/events.csv) · [Procedure and replay](METHODS.md) · [Checksums](SHA256SUMS) · [Wiki](https://github.com/Mcgee1704/open-seti-atlas/wiki/Short-drift-search-2026-12-26)

## How the final blocks changed the result

| Analysis | Blocks | Windows per scan | Target | Reference | Difference in percentage points |
|---|---:|---:|---:|---:|---:|
| 23 December | 51 | 1,632 | 390/4,896 | 420/4,896 | −0.61 |
| 26 December | 13 | 416 | 117/1,248 | 89/1,248 | +2.24 |
| Entire strip | 64 | 2,048 | 507/6,144 | 509/6,144 | −0.03 |

![Target and reference differences with block intervals and counts for all 64 recorder blocks](strip.png)

The complete strip covers **12,288 measurements** at 2,048 distinct frequency windows per scan. Window centers range from 7128.567696 to 7313.226700 MHz **with gaps**. The inner frequency intervals total 5.859375 MHz. Completion refers to this grid alone. The six scans alternate between three target and three offset pointings.

The full-strip 95% block interval runs from −1.06 to +0.99 percentage points. Five of eight within-pair label swaps give at least as large a target excess as observed. The final subset alone ranks first among eight assignments. Its processing order reflects data availability. There is no independent replication of that local excess. A balanced count cannot exclude a rare signal.

[All block counts](strip-counts.csv) · [Intervals and swaps](strip.json) · [New scan coverage](coverage.json) · [Fit inputs](samples.json)

## A short track at 7154.952928 MHz

[GBT-61027-blc26-0045-C26-b54-f289792](selection.json) spans three integrations, **18.25 s**, at **+0.40 Hz/s**. Its score was 6.157 against the fixed threshold of 5.359. All three rows contributed positively. Dropping the strongest row without refitting leaves 4.610 on the original scale. The best stationary fit scored 4.008. The two short parts favor different slopes, so the exact drift is uncertain.

![Target and reference spectra with the selected track bracketed in scan 0045](waterfall.png)

The track did not recur at fixed frequency or with propagated drift in either other target scan or any of the three references. Another maximum in the same window in scan 0047 was 304.27 Hz away and drifted at −0.85 Hz/s. It fails the matched drift criterion. The initial 72 same-position recorder checks were extended across the entire strip. Neither candidate crossed threshold in any of its 378 [other recorder positions](recorder.json). A short noise fluctuation or intermittent interference remains plausible. No modulation is established.

![Sensitivity to splitting the three integrations, with drift in Hz per second](stability.png)

[Local spectral values](pixels.csv) · [Fitted track](profile.csv) · [Drift profiles](stability.csv) · [Wider scan](boundary.csv) · [Contributions](contributions.csv) · [Recorder positions](instrument.csv) · [All leads](leads.csv)

## Another telescope and another epoch

The Allen Telescope Array measured simultaneous target and comparison beams on **8 July 2025**. We tested the same received frequency at an earlier epoch. A moving or intermittent transmitter could have shifted or disappeared. Ranks include ties, with 1 the strongest among 81 positions.

| Green Bank anchor | ATA sample | Target vs reversed top-four visits | Difference rank | Peak rank after removing the strongest target visit |
|---|---:|---:|---:|---:|
| 7160.853442 MHz | 35 reserved visits | 2 vs 3 | 60/81 | 59/81 |
| 7154.952928 MHz | 6 pilot visits | 1 vs 0 | 21/81 | 70/81 |
| 7154.952928 MHz | 35 reserved visits | 2 vs 1 | 28/81 | 70/81 |

![Counts at the central position and 80 frequency controls in three ATA comparisons](beams.png)

**Lower the priority of [the 7160.853442 MHz event](previous/selection.json).** The target beam won only 15 of 35 direct comparisons, and the median paired difference was −0.082 in score units. These visits were reserved in the [original plan](../2026-12-23/pilot-control.json). The six earlier pilot visits were excluded.

**Retain 7154.952928 MHz at low priority.** The pilot result depended on one visit. We froze the [comparison rule](pilot-control.json) and applied it to the other [35 visits](second/positions.csv) at this frequency. The anchor ranked 28th of 81. The target beam won 15 of 35 direct comparisons with a median difference of −0.068. The [same visits](second/ata-samples.json) also tested the other frequency. These results provide little evidence for a directional effect. Prioritize a different observing epoch with a predetermined frequency tolerance for [7181.664372 MHz](../2026-12-23/README.md).

[Beam results](beam-test.json) · [Reserved position scores](previous/positions.csv) · [Pilot position scores](positions.csv) · [Reserved beam inputs](previous/ata-samples.json) · [Pilot beam inputs](ata-samples.json)

## Recurrence and method checks

None of the 117 new target events repeated above threshold in a second target scan. Adjacent windows restored 24 truncated tests, with zero further crossings. The cumulative comparison now covers 18,432 windows and 9,364 crossings. No new event joined a qualifying pair. The existing 69 match records can include the same pair under both frequency tests.

[Repeat measurements](recurrence.csv) · [Adjacent windows](adjacent.json) · [Global comparison](global-pairs.json) · [Label controls](labels.json)

- The one-row pulse check recorded 51 target and 47 reference crossings. No pair lay within two bins under that check. [Pulse results](pulses.json)
- The four additional shape families ran on all 2,496 new spectra. The weak-repeat filter flagged zero of 416 windows. All original rankings and threshold crossings were retained.
- Channel 4 of the separate blc23 voltage search remains **untested**. All 80 fragments were cached, but OpenCL could not allocate memory. No validated voltage or intermediate-rate result is available.
- On 48 held-out injected cases and matching controls, the straight method recovered 14 with 3 control marks. Pooling recovered 14 with 8 marks. Separate shapes and the generated alternative each recovered 25 with 11 marks. The extra sensitivity came with more false alarms. No alternative was adopted. The lab snapshot includes the pilot and the first reserved test, before the second reserved comparison.
- The interference model scored 0.17063 on the Brier scale versus 0.17052 for a constant prediction, where lower is better. The pattern and experimental searches added 353 distinct review items, including 14 shared items. All 206 primary marks remained. These are exploratory checks.

[Research atlas](../../../research/public/index.html) · [Aggregate trial and history](../../../research/public/summary.json) · [Next search](inventory.json)

Start strip 10 at fine offset 296960 across all 64 blocks. Check prior diagnostic overlaps separately. The [historical SETI@home Nebula endpoint](https://setiathome.berkeley.edu/nebula/) reported that it was offline. No historical observations were ingested.
