# Additional weak-line test, 17 December 2026

This is an exploratory follow-up to the paired 80/125-block study. The
original outcomes have already been seen. Fix the new rules before
computing their results. Reuse the same input hashes, maximum powers and
window means for both positive trials, both negative controls, the extra
noise and the original unmodified record. No archive or daily output changes.

The first method keeps every result and permits a single supplemental
long-grid best fit within each short-flagged window, regardless of the
long threshold. This preserves the number and identity of flagged windows.
An extra estimate may improve localization by chance. Count these fits
separately. Do not equate window count and scientific false positives.

The second method keeps every original result and adds only long estimates
above a preselected bound. The third combines both changes. For each
additional long-grid search set an ideal Gaussian family-wise error budget
of 0.01 across every frequency and rate in that channel. No tuning to
measured controls. Compare all three methods with the old short search
and the unrestricted union. Report the two timing horizons, gains, losses,
weak-level recovery, matched noise counts and unmodified sky additions.
Resample the same 16 groups in pairs, 5,000 draws with seed 17124232.

In the ideal model two independent equal-variance complex white Gaussian
polarizations give a Gamma(2,1) numerator in mean per-polarization units.
In the denominator window, choose L-1 orthonormal frequency directions
orthogonal to the tested chirp. Dropping the remaining nonnegative component
can only raise the ratio. The retained denominator sum is Gamma(2(L-1),1)
and independent of the numerator. The resulting scaled beta-prime tail
times the number of rate-bin tests is an upper bound by the union bound.
Quantization, clipping, colored noise, interference, polarization imbalance
and finite precision all violate or perturb this model. Never extend the
ideal bound to a measured sky false-alarm guarantee. Reject this as a
replacement for measured controls. Keep every earlier list unchanged.

Check independently by scipy.stats.betaprime and a small exact CPU FFT
simulation at fixed duration with fresh noise. The auxiliary simulation
uses 64 windows and a proportionally reduced sample rate for CPU cost,
both durations, identical prefixes, full 33 and 81 step grids and the
original thresholds. Use 8 independent seeds 17124300 through 17124307,
with 16 lines per amplitude and no offset exactly tied to a grid.
Scale relative amplitudes by sqrt(160) to preserve coherent input SNR.
This simulation cannot replace the two full-rate tests.
