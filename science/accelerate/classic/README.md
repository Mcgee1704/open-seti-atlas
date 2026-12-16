# Four signal families in the Green Bank search

**16 December 2026 · Open SETI Atlas · Supplement to the [six-scan pilot](../ranking/README.md)**

The expanded search found the injected time and frequency pattern in
**180 of 288** held-out target examples when scored within the correct
scan and family. It located 144 of 144 stronger injections and 36 of 144
weaker ones. These results describe simulated patterns in one observation.
They do not measure a detection or false-alarm rate.

[Protocol](PROTOCOL.md) · [Aggregate measurements](measurements.json) ·
[Input manifest](../../discovery/followups/2026-12-16/samples.json) ·
[Survey procedure](DAILY.md) · [Reproduction](#reproduction)

![Localization by family, with 72 injected target cases in each row](localization.svg)

## What changed

We ran an additional search on the [Green Bank 3I/ATLAS observations](https://seti.berkeley.edu/atlas/)
of 18 December 2025, receiver chain blc26. All six scans, the 51 complete
blocks from 13 to 63 and the 32 windows per block remain in the survey.
The original search, its threshold, pair checks and review list remain
available independently. The new list retains all 1,632 window groups.

The historical client tested spikes, Gaussian beam transits, triplets and
pulses, with 31,555 drift rates and 15 FFT resolutions. See
[Korpela et al. (2001)](https://setiathome.ssl.berkeley.edu/sah_papers/CISE.pdf)
and [Anderson et al. (2002)](https://setiathome.berkeley.edu/sah_papers/cacm.php).
This implementation adapts those ideas to already integrated power spectra.
A Gaussian time profile here has no verified connection to the Arecibo beam.
The historical phase correction, FFT bank and full pulse search cannot be
reconstructed from these spectra. Equal counts of nominal parameters would
not imply equal sensitivity or computational work.

| Measurement | Previous primary search | Additional search |
|---|---|---|
| Drift | 81 rates from −2 to +2 Hz/s, two phases | 31,555 uniformly spaced rates from −50 to +50 Hz/s plus width-specific grids |
| Spectrum | Native 2.794 Hz channels and 15-tap signal shape | 15 overlapping boxcar widths from 1 to 437 native channels, about 2.79 to 1,221 Hz |
| Time | Seven finite track lengths | Four families over 49 rows at 6.085 s per row |
| Full local replay | 16.83 s and 19.06 s | 218.35 s of extra work for the dense pass |

The additional pass took about 3 minutes 38 seconds on an i7-6700K and
GTX 1060 6 GB. This includes building the device program, verifying local
slices, joining the strips, normalization, search, checking winning templates
and writing results. Archive retrieval, HDF5 decoding, training and ranking
are excluded. No acceleration factor for this additional work is claimed.

## Coverage and numerical checks

At 50 Hz/s a track moves roughly 5,227 native bins between the first and
last row centers. The search verifies the SHA-256 of every window and the
777 shared columns of each adjacent pair before assembling a continuous
33,545-column strip. It normalizes log power by the row median and scaled
median absolute deviation, clips at ±12 and removes each channel's temporal
median. Cumulative sums provide the spectral boxcars.

Each uniform rate is assigned to the closest width for its drift during
one integration. Each width also gets 49 slopes covering up to one width
of motion per integration, limited to ±50 Hz/s. Rounding the union to ten
decimal places gives 31,893 nominal rates. The raw floating-point count
in the measurements includes near-duplicates. Rounding to native columns
yields **28,155 distinct sequences of row offsets**. Identical paths within
a width share one calculation. There are 28,710 width and path combinations,
including repeated paths at different widths. The reported rate is a
representative of a discretized path. The mid-scan frequency stride varies
from 1 to 128 bins with width. This is a joint grid, not a Cartesian product.

The dense pass covered 32,653,339,560 track positions. Another 639,695,448
would extend past a measured edge and were unavailable. There is no wrap,
zero filling or substitution of a neighboring block. Short patterns near
edges can therefore go untested at large drifts. For each scan, window,
width and family we retain one maximum, giving 587,520 fits. A weaker
pattern may be hidden by that maximum. The host checks winning scores
in double precision. An [independent CPU enumeration](check.py) of 637,074
tracks from scan 0045, block 13 verified 20 maxima across five selected
widths and windows. The maximum absolute score difference was 3.51 × 10⁻⁷
or less. Replaying block 39 yielded an identical result file.

| Family | Statistic and range |
|---|---|
| Spike | Largest single row. The scanner uses zero as a placeholder for the unmeasurable drift. |
| Gaussian | Mean-subtracted projection on Gaussian profiles with standard deviations of one or two rows, truncated at two standard deviations. |
| Triplet | Largest weakest member of three equally spaced samples with gaps of 2–16 rows, about 12–97 s. |
| Periodic pulses | Mean-subtracted folded sums at integer periods of 2–12 rows, about 12–73 s. All phases are tested, with at least four pulses. |

## Local model and held-out results

The version 2 model learns the review order from the original observations
and [injected signals](simulate.py). It uses the strongest standardized target
peak and nearby reference support for each family. Reference support uses
local frequency offsets, drift, and spacing for triplets or pulse trains.
It tests recurrence in scan coordinates. A coherent cross-scan extrapolation
is a separate scientific test. The original model remains unchanged.

We estimated background scales on training scans, enumerated 390,624
nonzero integer weight vectors and selected from the best 64 using separate
validation blocks. Training used 432 target examples in blocks 13–18,
selection used 144 in blocks 19–20 and evaluation used 288 in blocks 47–50.
Generating and scoring injected spectra took 58.39 s. Fitting took 2.68 s.
Weights and spectra stay local under the [data policy](../../data-and-privacy.md).

Each target-only case has a matched reference-contaminated case and an
unmodified control. The simulated review queue has 864 entries and 288
slots. Ties at the cutoff receive fractional credit. The comparator
subtracts the highest standardized reference peak from the highest target
peak. Both methods see exactly the same four-family fits.

| Family | Localized in the injected scan | Model in first third | Comparator in first third |
|---|---:|---:|---:|
| Spike | 57/72 | 71.11% | 68.06% |
| Gaussian | 45/72 | 70.83% | 66.67% |
| Triplet | 40/72 | 67.50% | 66.67% |
| Periodic pulses | 38/72 | 72.50% | 61.39% |
| **Total** | **180/288** | **70.49%** | **65.69%** |

The difference was **+4.79 percentage points** before rounding. For the
126 multi-row injections outside the old ±2 Hz/s range, the search located
73. At exactly ±50 Hz/s it located 20 of 36. These counts do not establish
how many the previous search would have missed. The injected scan and family
were supplied for localization scoring only. A high review rank may be due
to a different feature of the background.

The three pairs reuse each background. They share simulated drift rates
within a strip. Only four frequency blocks from one observation were held
out. The test distribution differs from that of the previous pilot. Direct
comparisons between the two models' published percentages are inappropriate.
No operational detection threshold was fitted. Independent observations and
a false-alarm study are needed before interpreting peaks as candidates.

## Reproduction

Follow the [input instructions](../ranking/README.md#reproduction) for
the fourth strip. The dense supplement requires Linux, Python 3.12+ with
NumPy, g++, OpenCL headers and a compatible GPU. Run from the repository
root with the verified block files under work/search-20261216/c26. The
example creates a fresh directory. On interruption, reuse the directory
for run.py. Rebuild trained models only in local storage.

```bash
s=science/accelerate/classic
m=science/discovery/followups/2026-12-16/samples.json
cache=work/search-20261216/c26
w=$(mktemp -d work/classic-XXXXXX)
export OPENBLAS_NUM_THREADS=1
python "$s/run.py" "$m" "$cache" "$w/survey"
python "$s/check.py" "$m" "$cache" "$w/survey" > "$w/check.json"
python "$s/simulate.py" "$m" "$cache" "$w/injections"
OPENBLAS_NUM_THREADS=4 python "$s/learn.py" fit "$m" "$w/survey" "$w/injections" "$w/model.json" "$w/train.json"
python "$s/learn.py" evaluate "$m" "$w/survey" "$w/injections" "$w/model.json" "$w/test.json"
python "$s/model.py" "$m" "$w/survey" "$w/model.json" "$w/review.csv"
python -m unittest discover -s "$s"
python "$s/report.py"
```

The [plot script](report.py) reads the published aggregate measurements.
To replace them with a local reproduction, run it with `--collect "$w"`
in a disposable checkout. Review hashes and timings before sharing.
