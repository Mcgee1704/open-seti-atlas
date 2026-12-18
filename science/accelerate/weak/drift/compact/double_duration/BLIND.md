# Blind check of the short list against a full grid

Freeze this check before the eight simulations. It supplements the 250-block
plan and probes the price of limiting work to the two earlier winners.
Use eight new independent simulated bands, seeds 18120400 through 18120407.
Each contains 64 windows, the same sample intervals in units of elapsed
time as the full search, one hundred sixtieth of the bandwidth, and two
complex polarizations. Draw an independent quantized Gaussian control and
add 64 continuous drifting tones to that same array. Assign one per window
at random. All are in the weakest class, 0.0003 times the short polarization
RMS multiplied by sqrt(160) to preserve coherent signal power relative to
noise. Draw the same 16 drift groups with new offsets, phase and carriers.
Clip and requantize. No model selection or threshold adjustment on these data.

Compare the original short grid, the earlier union including native and
shifted 125-block winners, that union plus the two-seed 250-block search,
and an additional exhaustive 321-rate unshifted 250-block search. Use
strict thresholds, plus the same refit permission on original short flags
only. Retain all earlier estimates. Report the exhaustive addition both
independently and in combination with the projected search. Test localization
within one bin at both ends for 80, 125 and 250 blocks. Keep the same full-band
cutoffs for all reduced bands. Report flags and chance localizations in the
paired controls. Use the eight bands as resampling units, with 5,000 replicates
and seed 18120409. Compare timings without charging synthetic input generation,
compilation or earlier searches to either additional stage. Audit all
above-cutoff differences, including peaks missed by projection. This is a
simulation under specific noise, quantization and linear drift assumptions.
It does not replace the original full-band benchmark.
