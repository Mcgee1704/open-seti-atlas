# A longer coherent baseline, December 17, 2026

Keep all of the checked 80-block 33-rate research results intact, including
the original zero, coarse, fine, priority and crossing lists. Add only a
separate experimental measurement. Use 125 contiguous checked blocks starting
at block 1 of channel 00 of the same version of blc23 scan 0013. Reject the
first discontinuity or incomplete header, timestamp or packet count. Exclude
block 0 as before. No zero padding. Preserve the same physical windows and
both polarizations. Extend the drift grid to integer units from -40 to 40
in 1/T_new^2 to cover the prior drift range. Retain the best location,
power and sum per rate and window. Never subsample a window.

Freeze the zero and best-of-81 thresholds using the same real calibration
windows and strict 21st-highest rule. Use the existing pilot noise seed
6102918 to normalize the merged long-grid score to the number of short-grid
pilot flags. Keep the multiplier fixed on the two paired tests. Compare
(1) the previous 33-rate result alone, (2) long-grid estimates alone,
(3) the union preserving all previous selections, and (4) adding new fits
only inside previously marked windows. Only (4) guarantees identical counts
on all controls. Never claim a fixed false alarm rate from calibration alone.

Use the archived confirmation design and the recent synthetic pair
(design seed 17123331 and noise 17123332). Regenerate longer injections
using identical prefix amplitudes, phases and physics. Require exact SHA-256
of the first 80 blocks for every negative and positive input. Recalculate
64 time samples per injection including the tail. Score both endpoints of
the original interval, with one original bin tolerance for both methods.
Also report follow-through at both ends of the longer interval within one
new bin. Count gains and losses, separately at 0.03%, plus 10,240 noise
windows per control. Give 95% descriptive percentiles by resampling 16
paired groups 5,000 times with seed 17123511. No independent sky claim.

Verify all 81 raw planes against the unmerged GPU path and selected rates
against NumPy. Check two known tones separated by two new bins at native
resolution, with a valley at least 6 dB below the smaller peak. Time full
input and computation separately. The extra observations and larger grid
do not change the original 1,000x denominator. Keep raw measurements local.
