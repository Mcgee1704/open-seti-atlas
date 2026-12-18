# The first pass on the original voltage bytes

[Study](README.md) · [Storage measurements](storage.json) · [Full GPU runs](gpu.json) · [Code](../../accelerate/weak/drift/compact/packed/) · [Reproduction](reproduce.md)

**The 1,000× target remains open.** The denominator is a single
233.4343852-second CPU run on 80 blocks, two polarizations and 33 drift
rates. The fastest comparable median remains the [17 December GPU
result](../2026-12-17/halfstep/README.md) of 4.1323421 seconds, or 56.49×.
The new comparisons below used the same i7-6700K and GTX 1060 6 GB under
changing system load. We report every timing, including slower runs.

## What must fit in 233.434 milliseconds?

We need to read 168,345,600 bytes including headers, validate them,
reconstruct the channel, evaluate the 33 rates, retain the zero-drift
spectrum in memory, reduce the powers and write three CSVs and a maxima
archive. Acquisition, compilation, subsequent independent comparisons and
durable synchronization are excluded. The [SATA 6 Gb/s link](https://sata-io.org/sites/default/files/documents/SATA-Revision-3.0-FAQ-FINAL.pdf#page=4)
allows at most 600,000,000 bytes per second before protocol overhead.
Even with zero processing time the budget permits 140,060,631 bytes.
The original file segments alone require at least 280.576 ms. This
constraint applies to the tested representation on one link. It says
nothing universal about other representations or storage paths.

## What did the local predictor learn?

We fit one eight-lag least-squares predictor for each signed component on
blocks 1–8. The coefficients were frozen as integers with 12 fractional
bits. Each block keeps its first eight time samples unchanged. For later
samples we encode the signed prediction residual modulo 256. Decoding
reconstructs the exact original bytes, even when the prediction is wrong.
All fitted coefficients stayed local. This model predicts bytes, with no
authority over detection, ranking or thresholds.

| Storage representation | Bytes including framing | Last 72 blocks, bytes | Ideal minimum read, ms |
| --- | ---: | ---: | ---: |
| Original segments | 168,345,600 | 151,511,040 | 280.576 |
| Single verbatim container | 168,345,930 | 151,511,328 | 280.577 |
| Zstandard level 1 | 151,990,365 | 136,790,222 | 253.317 |
| Prediction then Zstandard | 152,033,082 | 136,827,940 | 253.388 |

On the held-out suffix, mean empirical zero-order entropy per component
fell from 7.17633 to 7.17048 bits per byte. The encoded archive **grew
by 42,717 bytes**, including 37,718 on the suffix. Marginal histograms
alone cannot predict the coded size or bound every possible compressor.
Fitting took 0.692 s. Encoding alone took 0.305 s for direct
[Zstandard](https://www.rfc-editor.org/rfc/rfc8878.html) and 1.514 s
with prediction. Preparing and checking all variants together took
11.639 s. We timed reads after preparation.

We rotated three screening trials per format and selected direct Zstandard.
Across six new alternating pairs the original read and verification took
2.171 s at the median and the prepared container 1.867 s, a 13.99%
reduction, faster in five pairs. All 21 checked reads started with zero
resident input pages. Process and device byte counters supplied additional
evidence. Only the relevant clean file pages were evicted. Unrelated I/O
and drive caches remained uncontrolled. We restored all three archives
and rejected reordered, changed, truncated and extra-frame inputs.

## End-to-end tests on 18 December

Each row uses three alternating pairs in order A B B A A B. The search
used the previously validated merged GPU kernel. Stage medians do not
generally sum to the median of total times.

| Comparison | A median | B median | B faster in |
| --- | ---: | ---: | ---: |
| Original export vs grouped export, original segments | 5.750 s | 4.660 s | 2/3 |
| Original segments vs prepared Zstandard, grouped export | 4.417 s | 4.257 s | 2/3 |

The grouped export itself fell from 436 to 188 ms in the first series.
The second comparison includes decoding and checks, excluding preparation.
It yielded 54.84× against the CPU reference on the prepared source and
52.85× on the original. The result does not improve the earlier GPU
median. The three pairs are too few to attribute the changes solely to
the new code. Do not multiply the ratios.

On every writer trial the tables, maxima and zero spectrum matched the
archived GPU result. The storage comparison checked the output of each
subsequent pass against the first. There were 3,499 tracked threshold
crossings on the 17 original planes, 234 flagged windows and 138
priorities. The previous GPU/CPU difference at one unflagged intermediate
maximum still limits any numerical equivalence claim.

## An independent CPU path

One low-priority, single-threaded CPU run used a periodically reset
double-precision phase recurrence and in-place single-precision FFTW.
It took 471.350 s under concurrent workloads. The run matched the CPU
reference on all 337,920 window maximum positions, the 17-plane crossing
lists, decisions, selected frequencies and ranks. The maximum relative
error of peak power was below 7.5 × 10⁻⁷. It reproduced the decisions on
this input without bitwise equality of the spectra. It offers no speed
advantage in this trial. None of the tested changes replaced the daily
search. Queries on precomputed detections are a separate workload.
