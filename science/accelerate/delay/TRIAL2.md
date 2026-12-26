# Follow-up after the correlated-noise failure

Fit a shared 16-tap linear predictor to the four OFF components only. Apply it to both streams, round and clip to signed bytes. Preserve the 8,192 original samples after 16 context rows. Keep all delays 1..4096 including short ones. No retraining on ON. Compare both joint maxima before and after filtering. Independently calibrate each branch on 1,024 new white pairs (seed 74003, strict > 11th largest). Test seed 74004. No combining the two decisions.

Pass the synthetic screening gate if filtered alerts are at most 2% in each of 1,024 held-out white and 1,024 matched MA(1) noise pairs (coefficient .55) and the filtered exact-delay recovery is at least 90% for differential gain .55 over 128 matched MA pairs. Report a deliberate mismatch (white OFF, colored ON) separately. Apply coloring after gain. Add control cases of shared periodic modulation and duplicated gain in both observations. Flag a control only at the winning lag, never automatically reject it. These are point estimates for this toy experiment, not statistical guarantees or survey thresholds. Retain failed tests.

## Exploratory safeguard after the mismatch failure

For N=8192 only, mark a pair as suspect if any of the first 16 pooled, normalized component autocovariances differs by more than 0.10 between ON and OFF. Keep both sets of scores. Test on a fresh seed (42271), 512 pairs per condition including a mild transfer change and matched differential injections. This diagnostic is not tuned for other lengths. Matching does not establish receiver equivalence.
