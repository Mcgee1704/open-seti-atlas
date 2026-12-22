# December 22 follow-up plan

Complete blocks 46, 47 and 60–63 of strip eight from the [previous inventory](../2026-12-21/inventory.json). Reuse only matching cached slices, check six headers and score all 192 windows under the unchanged rules. Compare reference and target counts, all previous windows and the seven durations. Track missing data separately.

## Independent comparison

Freeze the 7266.387850 MHz profile at +0.20 Hz/s and 73.014444 s. Exclude the six pilot visits. Use the other 35 July 8 visits for the difference between the number of top-four target and reversed ranks at the anchor. Rank that difference against all 81 positions, counting ties. Check paired wins, median difference, deletion of the highest target peak and grouped beam exchanges separately. Preserve the same six pilot identifiers for the newly selected Green Bank fit. No visit from this single session supplies a second independent ATA epoch.

## Interference diagnostic

Three nearly stationary features near 7272.24386, 7272.29810 and 7272.35236 MHz suggest approximately 54.25 kHz spacing. Freeze an exploratory grid anchored at 7272.298100 MHz with spacing 54,250 Hz. Test positive steps 2 through 11 in the existing block 14 archive, leaving the three defining peaks out. Compare the maximum time-median log power within ±8 channels against the same statistic at 40 local control positions spaced 18 channels apart on either side (20 each). Use the same frequency bins in all six scans. A top-two rank in at least two reference scans is a diagnostic flag. Report all steps, including unavailable coverage. This is a retrospective interference check on previously searched data. Do not assign a discovery probability or change the search threshold.

## Exploratory refinement after the initial check

Steps 2–5 showed increasing residual offsets, with step 5 near the edge. For each of these four steps take the median peak offset across the three reference scans, then fit a line in step number. Retain the original table. Recenter the same rank statistic at the extrapolation for steps 6–10. These steps have already been inspected on the first grid. Report the two grids side by side. Keep step 11 outside the analysis. No independent validation is implied.

## Prospective frequency check in block 14

Before acquiring four lower frequencies, freeze the fitted anchor and spacing from spacing.json. Test steps −2, −3, −4 and −5 at recorder offsets 271878, 291296, 310714 and 330132. Use the same 41-position ranking in six scans. Require rank 1 or 2 in at least two of the three OFF scans per step. Record all ranks including failures. These narrow checks are separate from discovery coverage. They share the original observing date and cannot identify the emitter. Future broad searches must retain these windows and mark prior inspection.

## Second reserved comparison

Before inspecting the 35 reserved visits at the newly selected 7131.635557 MHz frequency, apply the same primary and secondary comparisons, fixing +1.85 Hz/s and 73.014444 s. The slope extension in Green Bank data remains exploratory. Keep both six-visit pilots separate. Exchange the same five-visit groups for both profiles and report maxima across both frequency grids.

## Independent instrument diagnostic after Green Bank predictions

At the four lower predicted frequencies, use the same six pilot dates within the July 8 ATA session (visits 1, 9, 17, 25, 33 and 41). Test the nearest received channel in both simultaneous beams. Retain the same ±8 native channels and 40 comparison positions. Native ATA spacing differs from Green Bank. Count ranks 1–2 and report every visit. This tests static received frequencies only. These dedicated controls do not enter the drift-fit archive.
