# Six-scan ranking pilot · 16 December 2026

This protocol precedes model fitting and evaluation. It measures ordering of
simulated follow-up cases from the 18 December 2025 blc26 observation. It is
a within-observation pilot. It cannot resolve the separate cross-day
[weak-signal benchmark](../../weak-signal-benchmark.md).

Use all 1,632 windows in the 16 December fourth-strip sample manifest. Group
scans 0045 through 0050 by window. Keep all versions of a background together.
Train on recorder blocks 13–38, select on 39–46 and evaluate on 47–63. These
frequency blocks belong to the same observation, previously used for timing
and other research. This test split applies only to fitting this ranker.

Each group has three cases. One is unmodified. Two share exactly the same
synthetic signal in the three ON scans. In one of these, add the same track
in one, two or three OFF scans to simulate reference contamination. Draw
a mid-observation offset within ±160 bins, a drift from −1.00 to +1.00 Hz/s
in steps of 0.05, and a duration from 2, 3, 4, 6, 8, 12 and 16 rows. The
start within each scan is random. Balance amplitudes of 2, 4, 6 and 10
times a robust row dispersion within each block. Use seed 61027045. Integrate
a squared sinc over nine substeps per row. Only add power to temporary copies.
Compute the usual full-grid maxima without giving injection labels to the
search. Use the same frozen maxima for all ranking methods. Retain the
original threshold, 5.359151704977687, for the scientific search. The
ranking score cannot reject any window or modify an event.

Exhaust all nonzero eight-feature weight vectors on {-2,-1,0,1,2}.
Rank target-only examples above the matched reference-contaminated and
original cases and above those two controls from the next training window
in cyclic order. Each comparison earns 1 for a win and 0.5 for a tie.
Keep the top 64 by total credit, then smaller L1 norm and lexicographic
weights. Select by target-only recall in the top third of validation cases
with fractional credit at the cutoff, breaking ties in training order.
Freeze the model before test scoring.

Primary comparison: fraction of target-only cases in the top third of the
test queue against ranking by maximum ON score minus maximum OFF score.
Also record ranking by maximum ON alone, matched-pair credit, controls
selected, and amplitude strata. Report the paired difference with a 95%
percentile interval from 2,000 resamples of whole test blocks (seed 20261216).
This describes variation by frequency block within one observation. Synthetic
reference contamination does not cover all terrestrial interference,
unmodified backgrounds are unlabeled, and ranking is distinct from recovery
of correctly localized signals. Report failures, computational cost and
coverage. Do not select a different model after viewing the test.
