# GBT blc26 and S follow-up, 14 December 2026

Use the [previously registered plan](../2026-12-13/inventory.json) and the frozen C-band shape gate 5.359151704977687 from blc25. S first, then C. S comparisons use the former L target maximum per ID, with its fitted event-midpoint frequency and drift held fixed, and the published S gate. Preserve every individual result and check the sample hashes.

Before ranking C events, define the following follow-up. For every target crossing, fit the same slope and duration in every other pointing within two frequency bins, testing a repeated frequency and a continuous drift separately. Compare the time-median line in each reference at the fixed anchor (strongest of five bins versus 80 nearby five-bin groups at 12-bin intervals). Flag a persistent reference if it ranks in the top four in at least two references. Keep missing predictions explicit.

Select the strongest target crossing without a threshold crossing in a covered fixed-frequency reference and without this persistent-reference flag, preferring a second target crossing. If none pass, report the strongest target as a control. For an eligible lead within the Allen Telescope Array July 8 coverage, compare target and simultaneous comparison beams in all 41 available paired scans at the fixed received frequency. Use the same 80 offsets as controls and the previous two bracketing durations. Rank by maximum contrast, and report how often the anchor ranks in the top four per scan. These are exploratory ranks amid correlated backgrounds, not calibrated detection probabilities.

## Additional scan after the registered 16 blocks

Extend the identical C test to the other 48 blocks, in ascending block order, retaining the same core offsets, durations, slope grid, thresholds and reference checks. Report this extension separately. The ATA comparison above is tied to the initial selection. Keep the two frequency sets disjoint.

## Short-duration sensitivity test

The shortest existing template spans 12.17 s. For shorter bursts compare it with a restricted bank of 1, 2 and 3 integrations, using identical spectral templates. One integration cannot resolve drift direction. Label one-row slopes as template parameters only. Use initial 16 blocks, OFF 0046 for calibration, OFF 0048 and 0050 for held-out background. Set each method's gate to the 26th highest of the 512 calibration maxima (strictly above). Test one deterministic injection in each of 512 windows in scan 0048 for each of 1, 2 and 3 integrations at 8 and 16 robust power scales. Use paired seeds, require localization by the earlier time and frequency criteria, and report both recovery and background. Test the short bank in all six scans. Retain all maxima, with a cross-pointing test for target crossings. This exploratory comparison reuses observations seen in the earlier search. It is not a blind astrophysical confirmation.

## Second, disjoint strip

Proceed to the next 32 offsets, 34816 through 66560 at intervals of 1024, in all 64 recorder blocks of blc26. Use a separate cache and identical thresholds and cross-checks. The registered comparison and supplementary sets remain distinguishable. Use the same candidate ID scheme with the absolute fine offset.

## Third strip and validation

Continue the identical search with 32 more offsets starting at 67584 in every block. In addition, validate the primary short-bank experiment using the 16 original block numbers in the second strip, reusing the two primary gates without recalibration. Use scan 0050 for paired injections with seeds starting at 20261215000. Count background in scans 0048 and 0050 including only unmodified powers. This validation tests transfer to adjacent frequencies on the same telescope and day.

For the leading extension anchor near 7149.887667 MHz, the fitted −2 Hz/s falls on the lower boundary. Test six ATA pairs (indices 0, 8, 16, 24, 32, 40) at the original rate. Separately refit every initial or extension target maximum at either slope boundary using ±4 Hz/s, 0.05 Hz/s steps. Restrict the wider comparison to the same peak vicinity and recheck other pointings. Treat a larger optimized value as a diagnostic only, since the trial count increased.

## Exploratory higher drift

Several fits move away from the original grid boundary. Search the initial 16 blocks and then the other 48 first-strip blocks with 2.05 through 4 Hz/s in absolute slope, both signs, 0.05 Hz/s steps. Keep the same durations and score but calibrate on the 26th highest of the first 512 OFF 0046 maxima. Apply that gate unchanged to the 48 other blocks. This is a new exploratory pass over the same samples. Record anchors again for reproducible control tests. Exclude predictions outside the available spectra.

For the leading event of the first nine complete third-strip blocks (7313.695703 MHz), check all 41 simultaneous ATA pairs. Median-line ranks 4 and 1 in the two other targets and 3 in a reference motivate testing persistence separately from the transient. Keep this selection exploratory.

For the leading second-strip event (7264.004226 MHz, first 41 complete blocks) use the same 41 ATA beam pairs at fixed received frequency. Keep the remaining second-strip blocks separate so that this selection cannot change with the later data.

## Exploratory pair follow-up

Inspection of the strongest second-strip repeat contrast revealed two independent per-scan fits in C26-b20-f48128 with closely matching received frequency but different slopes and durations. This is post-selection. Freeze the 0049 frequency, duration and drift for a separate 41-pair ATA test before retrieving its powers. Compare all above-gate same-window peak pairs across all six GBT scans with a tolerance of one fine bin and 0.1 Hz/s. Also report frequency-only coincidences and results under all target/reference allocations. Do not infer a 0.017 Hz measurement precision from the fit arithmetic.

The completed second-strip remainder has a higher single target score at 7184.875657 MHz with zero fitted drift. Before opening ATA measurements for that anchor, specify the same fixed-frequency 41-pair check. Zero fitted drift is also compatible with stationary interference.

## Completion of partly downloaded blocks

Freeze the 4,384-window comparison. Use the remaining acquisition budget to finish third-strip blocks 9, 10 and 11 separately. These were the only partially acquired blocks. Check all six pointings and fixed-template recurrence. This supplemental batch is outside the earlier pair search and its control rotations.

For the supplementary 96 windows check the selected anchor at 7287.403095 MHz with the six scans at July indices 0, 8, 16, 24, 32, 40, using paired beams and the same controls. Reserve the other scans at this frequency for subsequent work.
