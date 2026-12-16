# Coherent drift trial, Green Bank blc23, 16 December 2026

This is a new bounded experiment on the same 80 voltage blocks as the
previous single transform. Keep the 0.417–0.443 s GPU reference and
6.914–7.063 s NumPy reference intact. The original 1,000× objective applies
to the original full single transform, including all powers in RAM. The new
bank is extra work. No reduction of original coverage is admissible.

Use 17 mid-time linear frequency derivatives, from −16 to +16 in steps of
two units of 1/T², T = 41943040 / 2929687.5 s. Preserve every frequency at
each rate, both polarizations, the unmodified zero-rate plane and original
file integrity checks. Center time at sample N/2. Apply the negative of the
quadratic phase in complex baseband before the FFT. No celestial
interpretation of the sign. Use the existing pinned index and inputs.

Compare the CPU reference with the existing Stockham stages in a reusable
session, then fuse adjacent radix-four stages. A secondary variant can test
host scheduling. Use reversed order for confirmation. Include reading,
SHA-256, OpenCL setup, transforms and return of the full power matrix. No
compiler, network, cross-comparison or disk output in the timing. Time
the single transform separately. No reuse of computed spectra. Run one
short GPU development check first. Check each plane for missing or added
positions above 10 times the CPU mean, all window peaks and the global
peak. Record any low-level argmax changes. Also compare the whole zero plane
against the previous validated GPU output. Require identical crossings, same
global peak and RMS relative error under 1e-4. Keep all original results
independently. No equivalence claim outside the measured thresholds.
Stop on input corruption. Limit to 25 minutes of experiments, three GPU
variants, 6 minutes per reference run and two full CPU passes. Work locally
with no new archive requests or model updates. CUDA plan probe returned
code 11, so use the existing OpenCL setup.

## Detection experiment

Compare a single coherent zero-drift transform against the bank on identical
data, dividing the band into 10,240 disjoint windows of 4,096 bins. Score
the largest power in each window divided by the zero-plane mean there.
Use the same 1% calibration rule (strict exceedance, at most 20 out of
2,048 windows) separately for both methods. Evaluate the original and the
union of the two decisions. Never suppress the original list. Fix a random
permutation with seed 6102917. Use 2,048 windows for calibration, 4,096 for
an untouched sky check and 4,096 for injections. Report the original
unmodified marks separately. Use the unmodified data for calibration and
sky check. Test a separate noise-only realization with independent complex
Gaussian samples, rounded and clipped to int8, seed 6102918, at the same
split and with its own calibration. Do not equate real marks with false
alarms. No decisions based on the data after observing test outcomes.

Inject 4,096 artificial lines simultaneously in a copy of the real raw
channel. Target strengths 0.00030, 0.00040, 0.00050, 0.00060 times RMS
voltage per polarization, 1,024 each. Use random phases, random interior
centers on a 64-bin subgrid with fractional-bin offsets and both signs
of linear drift. Use 16 groups sharing fractional offset and drift within
group, 64 of each strength per group. Include off-grid rates. Round and
clip the composite to the original input type. Require a threshold crossing
and mid-time error no greater than one bin, and separately count tracks
within one bin at both time boundaries. Report the zero-only, bank-only and
joint counts, added and missed localizations, changes in negative marks,
and uncertainty across the 16 injection groups. A simultaneous multitone
experiment on one short scan does not establish cross-day sensitivity.

Use the plan in signals.py. Draw one drift uniformly within ±0.9 units
of each odd number from −15 to 15 and one offset in [−0.5, 0.5) bins for
each group. The integer frequency component repeats exactly every N/64
samples. A shorter inverse transform synthesizes it without approximating
the added phase. Each polarization gets its own phases and RMS scale.
Use component standard deviation 32 for the synthetic noise. Use seed
6102919 and 5,000 group bootstrap draws for the paired improvement.
Require consistency between the two GPU methods for all selected hit IDs,
frequencies, drift indices and negative flags on both datasets.

## Third timing candidate

The fused stages shortened the drift trial. For the original single
transform, test starting the OpenCL session before reading local blocks,
in parallel with the unchanged four verification workers. Repeat three
balanced pairs, including the original implementation with the same input
pipeline. Also time fresh NumPy single transforms before and after the
pairs. Require byte-identical hashes against the archived power spectrum
for every GPU result, the previous CPU agreement checks and all inputs.
Do not promote a change if faster on the best case only. Report individual
times and medians. Time the fastest acceptable method on all 17 planes too.

## Supplemental review burden after the first synthetic experiment

The union added 29 held-out noise flags in 4,096 windows. Keep both
original lists. Separately test a high-priority supplement with a stricter
bank cutoff. Use the same calibration set, set the bank threshold to the
second largest score (one allowed crossing), leave zero unchanged. Report
the original operating point alongside it. Do not remove any original
flag. Test on a new Gaussian channel, seed 6102920, all 10,240 windows
using the first noise calibration. Also count marks on the same negative
channel with the real-data calibration used for the injections. Test
injections at the same strengths on the other 4,096 non-calibration windows
of the same original channel with new offsets, slopes, carriers and phases,
seed 6102921. Test the identical ordinary and cautious choices on this new
copy. This is a new simulated pattern, not an independent observation.
Check injection synthesis against direct sums at 64 independently selected
time samples. No further tuning on these outcomes.
