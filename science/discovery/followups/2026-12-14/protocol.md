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
