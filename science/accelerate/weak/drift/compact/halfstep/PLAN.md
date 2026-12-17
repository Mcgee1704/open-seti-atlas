# Half-bin checks on the full long observation

Freeze before seeing half-bin scores. Keep the 80-block 33-rate primary,
the 125-block 81-rate bank and all results of the prior strict plus refit
experiment. This is a separate additive study. It cannot change a queue.
Test one extra lattice shifted by half of one native long bin. This reduces
grid mismatch. Physical frequency resolution is unchanged by the shift.
Use the same two independent polarizations, all 81 long rates and both
immediate half-bin neighbours of each stored rate maximum per window,
within the original window. A left neighbour of local bin zero belongs to
the preceding window and is skipped. Keep only the best shifted fit for
each window. This is a subset of possible half-bin positions. No earlier
search is approximated, replaced or truncated.

Compute one half-bin modulated FFT per polarization, then apply unit-norm
Fourier coefficients of each chirp at the selected positions. Use radius
128, compare with 512 and check threshold differences. Report a conservative
version requiring both radii to select the same position and rate and exceed
15.24290824, the previous fixed ideal threshold for one additional grid.
Use the original zero-drift mean for each window. Report the risk allowance
for the additional grid separately from the previous long-grid allowance.
Retain existing fits and count additional localizations under that strict
rule, and separately under an extra fit limited to the old short flags.
Do not use synthetic truth, a trained filter or measured controls to choose
a threshold. Compare the two test backgrounds, the same three noise records,
the unchanged observation and eight fresh small simulations with independent
seeds 17125300 through 17125307. For small simulations use exact shifted
transforms and the same peak-neighbour rule. Preserve old and new marks and
count the short and long endpoint tests separately. Include gains at 0.03%
and 16-group paired descriptive percentile intervals on the two full tests.
Measure raw input and extra compute time separately from archived work.

Before trusting the estimate compare the shifted method with direct FFT
on independent small data at every rate, and spot check a physical full
channel using direct sums. Report discrepancies and all failed tests.
The first-pass timing denominator is unchanged. No GPU is required.
