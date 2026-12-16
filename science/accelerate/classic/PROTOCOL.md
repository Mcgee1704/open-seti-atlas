# Four-family extension · 16 December 2026

This is an additional experiment for blc26. Keep all existing tests, controls,
events, thresholds and the original review queue. Never reject a result by rank.
Keep raw arrays, per-track fits and trained models local.

For each six-scan block verify every original window hash and every overlap,
stitch the 32 windows, and search 49 integrations on the continuous strip.
Use 15 spectral boxcar widths in native channels, including a wide 437-channel
control. Use an adaptive drift grid including zero and ±50 Hz/s. Also test a
dense uniform bank of 31,555 rates from −50 to +50 Hz/s with width matched
to integration smear. Deduplicate identical integer paths only within the
same width. Count edge losses explicitly. Do not extrapolate or wrap data.
Save results for all four families in each frequency window at every width.

Use a separate validation experiment with simulated signals on verified real
backgrounds. Keep whole blocks together. Use training blocks 13–18, selection
blocks 19–20 and test blocks 47–50 of the fourth strip, all from one observing
day. Use deterministic synthetic signal placement, all four families, and
two power levels. Use only simulated cases for which the full track fits.
Include original backgrounds and paired reference contamination. Measure
ranking at one-third review budget, including ties fractionally, and separately
test localization. Compare with maximum target score minus maximum reference
score. Tune on training and selection only. No claims of detection, calibrated
false alarms or cross-day sensitivity. Document all discrepancies.

## Injection and scoring details fixed before simulation

Per block use 24 inner windows (4–27) and three target/reference pairs.
Inject into copies of both scans in a pair. All 24 signals in one strip
are parallel to avoid crossings. The paired reference repeats the local
pattern, not a phase-continuous extrapolation across scans. Each synthetic
example replaces one ON record only, or that ON and its paired OFF record.
Also use the unchanged group once per pair. This reuses backgrounds. The
test is descriptive and the examples are correlated. The strongest track
of an adjacent window may influence a fit. The outer four windows on each
side remain in the survey and are excluded only from simulated scoring.

Use seed 61027049, the rate lists in simulate.py, and injected template
L2 amplitudes of 5 and 12 in units of within-row power dispersion. Include
three sets of all four families and both levels per scan. Use compact
squared-sinc profiles averaged over 257 substeps within a row. A spike is
centered on the middle integration. Gaussian standard deviations are 1 or 2
rows. Triplets have spacing 2–16 and periodic pulses have periods 2–12 rows.

Estimate robust location and spread per width and family on original training
scans. Select the strongest standardized ON peak per family and paired OFF
support near that peak. Enumerate nonzero vectors on {-2,-1,0,1,2}^8 as in
the first pilot. Select among the top 64 by validation review recall. The
comparison uses the strongest standardized ON minus the strongest OFF peak.
Score localization on the strongest standardized fit within the correct
family and the injected ON scan, independent of review rank. Require exact
triplet interval or pulse period, onset or phase within one row (cyclic for
periods), Gaussian center within two rows and spike on the injected row.
Require path error at the first and last active rows at most two bins or
one integration-smear width, whichever is larger. For a spike only the
observed row is tested. This is a localization diagnostic without a detection
threshold. No claim about false alarms or newly discovered radio sources.
