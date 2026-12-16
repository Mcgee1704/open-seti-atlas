# Additional weak-line, resolution and throughput experiments · 16 December 2026

Keep all primary fits and both review lists. Never use a new statistic to
veto an existing event. This experiment evaluates a persistent signal
hypothesis separately from the transient and four-family searches.

## Preregistered scope

* Receiver blc26, fourth strip, Green Bank, 18 December 2025, archived manifest
  and events in science/discovery/followups/2026-12-16. Hold blocks 28–43
  (512 groups) for the pilot, no tuning on those blocks. Earlier experiments
  on the same day preclude any claim of independent cross-day validation.
  Freeze this protocol before generating the new injection data.
* Compare maximum single ON against combined ON power, subtracting the mean
  of the three OFF scans in both cases. Both methods share identical data,
  normalization, frequency grid, linear drift grid and hardware. Normalize
  each spectrum robustly across frequency using its median and 1.4826 MAD,
  clip at six scales. Test 1,024 central bins with two phases and 241 slopes
  from −0.30 to +0.30 Hz/s. Use three spectral taps and correct the track
  using the actual start times of all scans. No phase continuity assumed.
* Inject a linear, continuous, squared-sinc track integrated over each row
  at 17 substeps with random off-grid centers and slopes. Use amplitudes
  0.40, 0.65, 0.85 and 1.05 times row dispersion, eight per block each.
  Check against the same unmodified real backgrounds. Separately test
  synthetic gamma power noise (shape 34) with and without a stationary
  and a drifting signal common to ON and OFF. These synthetic controls have
  no target-only signal. Use 512 of each for calibration and 512 of each
  for evaluation with separate seeds. Fit each threshold to at most 1%
  exceedances in pooled calibration controls. Require strict exceedance
  and at most one bin error at the first and last integration center.
  Primary endpoint is the difference of localized recovery fractions across
  all amplitudes with 2,000 paired block resamples. Report new and lost
  cases and descriptive control differences. Do not equate any original
  sky feature with a false alarm. Record both scores before truth matching.
  Seeds 6102721 (calibration), 6102722 (control test), 6102723 (signal test),
  6102724 (bootstrap). Use identical trials for both statistics.
* Separately, read one verified coarse channel of the public blc23 voltage
  stream, scan 0013. Skip block zero (one fewer packet in its header).
  Use contiguous complete packets only, up to 80 blocks. Compare equal
  total exposure with short FFTs of 2^20 points versus one longer transform.
  Verify separation using two injected stationary lines less than 2.794 Hz
  apart and an unmodified control. Do not count zero padding as resolution.
* Preserve the four-process baseline of 9.97075012 s per 768 decoded spectra,
  an allowance of 9.97 ms at 1,000×. Compare the current checked GPU pipeline
  and measure mandatory input costs. Separately compare the v2 dense engine
  with up to two mathematically equivalent reductions on the same strips.
  Development block 13, confirmation blocks 48–51. Require bitwise identity
  for every retained fit. No deployment without verification on the full
  retained dataset. No external compute or paid calls. Limit experimental
  runs to 25 minutes, each detector experiment to 8 minutes, and archive
  reads to one bounded frequency channel plus headers and retries.

## Voltage check specification

Use blocks 1 through 80 of file 0000, one 2.9296875 MHz coarse channel,
both polarizations, rectangular transforms, no padding. Inject on temporary
copies at offsets of ±5 fine bins around short-FFT index 137339 in baseband,
with peak complex amplitude 0.0015 of the RMS in each polarization. Compare
40 averaged 2^20 transforms and one 40 × 2^20 transform over the same samples.
Require the two largest fine bins within ±19 bins to be the injected pair
and the intervening minimum to lie at least 6 dB below the smaller peak.
Report the unmodified spectrum as a control. This is a stationary-line test.

## Second experiment, frozen after the first failed to localize any injections

Treat the first sample as development. Common interference inflated single
and difference-score thresholds. Keep the same single-ON comparator.
Test a repeat requirement on the weakest integrated ON minus excess of the
largest integrated OFF above 1.5 normalized units. Use new frequency blocks
21–27 and 44–52, new random seeds 6102821–23. Keep the same controls,
error tolerance and weak amplitudes. Use the same 1% calibration on each
method for the primary comparison. Separately report a cautious operating
point for the repeat method (at most one calibration flag in 1,024). It
cannot suppress existing hits. No further changes based on this test.

## Throughput addendum before GPU voltage trials

Keep the original 768-window CPU reference and all previous tests. Also test
a full-band voltage calculation separately. Compare the long NumPy transform
on both polarizations with a mixed-radix OpenCL implementation on identical
int8 samples. Include local reading and verification, program setup and
all returned powers. Exclude network, compiler invocation and downstream
comparison. Use a short development segment and then two paired measurements
on all 80 blocks with reversed order. Compare all unmodified power bins,
relative RMS discrepancy, every index above 10 times the CPU mean power and
the peak bin. Require relative RMS below 1e-4 and identical threshold sets.
Check injected peaks separately. No zero padding, selective output or cache
of measured results. This check is empirical, not a proof for arbitrary
near-threshold signals. Keep the CPU implementation available.

## Throughput follow-up

After two paired Stockham checks the CPU verification and loading step took
longer than the GPU transform. Assess a scheduling-only change on the same
80 blocks. Four CPU threads check the immutable input bytes while their
unmodified voltage copies are transferred and transformed. Do not release
any output if even one verification fails. Use the same CPU oracle, metrics
and reversed order. Retain the serial timings and run a corrupt-input test.

## Exploratory comparison with the operational short-track search

The single-ON comparator above was built for the persistent hypothesis.
Also replay the unmodified short-track filter on exactly the second
experiment's injected copies. Count a localized hit if any ON peak crosses
its original threshold and lies within one native bin of the injection at
both ends of that fitted short segment. Use the actual time of the scan.
This is a less restrictive time criterion than localization across the
whole sequence. Show the intersection and union with the cautious repeat
test. Do not select or refit anything from this extra comparison.

## Exploratory frequency refinement

For every cautious repeat flag, retain the original rate and bin, decision
and ID. Separately fit the squared-sinc power profile on the three ON scans
with 7 taps, a grid of 17 offsets ±0.4 native bins and 17 slope offsets
±0.0016 Hz/s around the existing maximum. No changes to selection. Evaluate
the absolute mid-sequence frequency error and the error at the first and
last integration on the 244 already localized injections. This conditional
analysis is exploratory. Estimation precision is distinct from resolving
two neighboring sources. Report how many individual estimates worsen.

## Exploratory control replay

After observing the injection overlap, quantify the extra review burden of
keeping both lists. Regenerate the 1,024 held-out negative groups with seed
6102822. Count a group once if any short-track ON scan exceeds the unchanged
operational threshold, before OFF vetting. Compare the union with cautious
repeat flags in the same simulated groups. No selection changes.
