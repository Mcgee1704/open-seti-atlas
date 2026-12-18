# What a second 22 seconds adds to a weak-line search

**Open SETI Atlas · 18 December 2026 · Green Bank blc23 · Scan 0013 · Channel 0**

[Research guide](../../README.md) · [Data and contributors](../../../RESEARCH-CREDITS.md#reproducing-the-latest-study) · [Earlier arithmetic](math/README.md) · [First-pass speed](storage.md) · [Reproduction](reproduce.md)

Doubling the integration from **22.37 to 44.74 seconds** recovered 89 more
of the 1,024 weakest artificial lines on a recorded background. The same
change recovered 40 more on simulated noise. On the recording without
injections, all 18 windows above the new threshold were already on the list.
The longer analysis takes extra time. It is an optional follow-up.

## Observation and controls

The [Breakthrough Listen release](https://seti.berkeley.edu/atlas/) supplied
a public voltage recording of 3I/ATLAS. We used one coarse channel from
blocks 1–127 of [file 0000](https://bldata.berkeley.edu/ATLAS/GB_ATLAS_raw/blc23_guppi_61027_17226_DIAG_3I_ATLAS_0013.0000.raw)
and the first 123 blocks of [file 0001](https://bldata.berkeley.edu/ATLAS/GB_ATLAS_raw/blc23_guppi_61027_17226_DIAG_3I_ATLAS_0013.0001.raw).
Block 0 remains excluded pending [clarification of its packet count](https://github.com/UCBerkeleySETI/breakthrough/issues/20).
We checked sequence numbers, acquisition metadata, zero reported losses,
version tags and block digests. All six 125-block prefixes matched their
archived SHA-256 values. A header check cannot exclude every instrument fault.

| Blocks | Time, s | Native spacing, Hz | Drift increment, Hz/s | Search |
| ---: | ---: | ---: | ---: | --- |
| 80 | 14.31656 | 0.06984919 | 0.00487891 | 33 rates including zero |
| 125 | 22.36962 | 0.04470348 | 0.00199840 | 81 rates on each of two frequency grids |
| 250 | 44.73924 | 0.02235174 | 0.00049960 | Two local searches per window within a 321-rate grid |

For 131,072,000 complex samples per polarization at 2,929,687.5 samples/s,
duration is sample count divided by sample rate. The frequency and drift
increments are 1/T and 1/T². The maximum absolute rate at 250 blocks is
160/T² = 0.079936 Hz/s. The earlier shifted grid sampled the same
frequency spacing as the final row, with only half the duration.

## Paired line recovery

The comparison starts from the [complete previous result](../2026-12-17/halfstep/README.md).
The same injected signals continue through the additional interval.
Each trial assigns one line to each of 4,096 different windows. The
weakest 1,024 have amplitude 0.03% of the short polarization RMS.
A line counts once if one eligible estimate is within one original bin
at both ends of the first 14.32 seconds. This common endpoint test allows
direct comparison with the earlier experiment.

| Background | Group | Earlier | With follow-up | Gain in percentage points [95% interval] |
| --- | --- | ---: | ---: | ---: |
| Recording | All | 1,892 | 2,773 | 21.51 [18.33, 24.59] |
| Recording | Weakest | 26 | 115 | 8.69 [6.54, 10.74] |
| Simulation | All | 1,913 | 2,609 | 16.99 [13.40, 20.53] |
| Simulation | Weakest | 19 | 59 | 3.91 [1.86, 6.15] |

The paired bootstrap resamples 16 drift and offset groups 5,000 times
with seed 17124232. Each group contains 256 lines, 64 of them weakest.
The intervals describe these groups on reused backgrounds. They cannot
measure variation between independently recorded skies.
[Group counts](groups250.json) · [Counts and controls](counts.json)

Requiring one 44.74-second bin at both ends of the entire interval
changes the test. The totals then rise from 942 to 2,689 on the recording
and from 1,122 to 2,501 in simulation. The weakest counts rise from 10 to
111 and 7 to 52. This comparison extrapolates the earlier estimates past
their original data. Both the tolerance and the extrapolation matter.

**Why retain both lists?** Using only the new strict fit would lose 67
and 91 earlier localizations, including 14 and 18 of the weakest.
Keeping every estimate preserved all earlier matches by construction.
Across 10,240 windows the injected trials now flag 2,949 and 2,715, up
from 2,068 and 2,019. The counts outside injected windows stay at 140
and 91. Three quantized Gaussian controls retain 159, 143 and 142 flags.
For the third we used the archived total and verified zero additional
strict crossings. The first two controls produce zero chance matches
at the designated injected locations. Equal observed counts do not
guarantee equal false-alarm probabilities.

In a post hoc review simulation we rank only the 4,096 injected windows
by maximum score divided by the corresponding strict cutoff, breaking
ties by window ID. The first 100 include 97 and 100 correctly localized
lines both before and after the change. The new ranking displaces 33 and
70 formerly correct choices. Neither top 100 contains any of the weakest
correctly localized lines. Keep the original ranking and do not truncate.

## Two closely spaced tones

We mixed two equal continuous tones into the first polarization as floating
values. Each had amplitude 1% of the 125-block RMS. The lower tone was
at one eighth of the sampling rate and the separation was 0.04470348 Hz.
We require distinct local maxima within half a bin of each tone and an
intervening bin at least 6 dB below the weaker peak. On the original short
grid the two centers occupy adjacent bins, so the valley criterion cannot
pass there. On the 250-block grid all four relative phases passed with
valleys 42.54–42.67 dB deep. Moving both tones by a quarter of the old
spacing gave **zero of four** successes at either duration.
[Aligned tones](on_grid.json) · [Offset tones](off_grid.json)

That failure motivated a separate sweep over 32 offsets and 16 phases.
We added the exact rectangular-window sinusoid response to measured complex
Fourier coefficients and reproduced all 16 earlier decisions. On the long
interval the native grid passed 308/512, the shifted grid 307/512 and
either one independently 497/512. The worst offset passed 11/16 using
both grids. On the shorter interval the corresponding counts were 0, 3
and 3. The tolerance includes exact half-bin ties. The two grids never
share peaks to form a pair. This is a grid-dependent strong-tone test
on one background, with no additional intrinsic resolution from shifting.
[Offset table](pair-sweep.json) · [Sweep protocol](../../accelerate/weak/drift/compact/double_duration/PAIR.md)

## What the two starting points miss

We take the strongest native and shifted 125-block estimates in each
window, even below threshold. A midpoint bin k and drift index r project
to 2k + r and 4r. We test offsets −3 through +3 on each axis at both
starts, within the original window and the new rate limits. This covers
at most 98 positions per window, with repetitions. The recording had
985,054 evaluations, including repeats, and one empty window. Each
polarization needs one FFT. We convolve with unit-energy chirp kernels
truncated to radii 512 and 1,024 and accept only matching winners at
the lower score. Twenty recorded windows disagreed. All previous
results remain available.

For an additional flag we test against **16.30225449**. Under the
[ideal white-noise assumptions](../2026-12-17/controls/README.md#why-this-cutoff)
we bound the family by M = 131,072,000 × 321 possible positions and
rates, even though the choice of starting points depends on the data.
For L = 12,800 and b = 2(L − 1), the bound is
M (1 + t/L)^(−b) (1 + b t/(L+t)). One fixed radius must pass even
when both are required. The [independent forward probability check](tail-check.json)
gives 0.009999999951. The bound covers only this extra strict family.
Adding the two previous strict long grids gives at most 0.03 under the
same assumptions. Short flags, refits, non-Gaussian effects and further
analyses lie outside this statement. Below threshold we only offer a
refit for a window flagged by the original short search.

A post hoc direct time-domain audit examined four disputed injected
windows. [Three recorded-background cases](confirm-pos-direct.json)
had different winning positions despite both passing. Direct sums
confirmed a crossing in each. The conservative rule withholds these fits.
[One simulated case](new-pos-direct.json) crossed on only one radius.
Direct evaluation placed it below threshold. The published counts retain
the original rule.

### Independent reduced-band test

Eight new bands contain 64 of the weakest lines each at 1/160 bandwidth.
Amplitudes scale by √160 to preserve coherent signal power relative to
noise. We searched the same quantized samples with each method. The
full reference evaluates every unshifted frequency at 321 drift rates
in double precision. In all columns earlier fits remain eligible.

| 14.32-second endpoint test | Lines recovered / 512 | Gain over the previous union, percentage points [95% interval] |
| --- | ---: | ---: |
| Short only | 8 | — |
| Previous union | 12 | Reference |
| Two starting points | 32 | 3.91 [2.54, 5.47] |
| Complete 321-rate addition | 43 | 6.05 [4.49, 7.82] |

The two-start search missed **11** localizations relative to the complete
addition. Both added searches left the controls at 9 flags per 512
windows and zero chance localizations. The median additional computation
on the injected bands was 0.085 s for projection and 37.959 s for the
complete grid. These are different searches and implementations. Both
timings exclude earlier fits, acquisition and injection generation.
They cannot establish a full-band speedup at unchanged sensitivity.
We resampled eight paired bands 5,000 times, seed 18120409. Two
interrupted jobs resumed from completed bands with the original code
and fixed seeds. No partial trial entered the totals.
[Band totals](blind.json) · [Frozen test](../../accelerate/weak/drift/compact/double_duration/BLIND.md)

## Interpretation

The six selected unmodified tracks checked against direct time sums had a
maximum score discrepancy of 0.00429 and zero threshold disagreements.
The additional 250-block fit alone took about 50.6 seconds on the recorded
channel on one low-priority CPU thread under concurrent load. It required
the earlier maxima and excluded acquisition, input generation and checks.
The measured sensitivity change includes the longer duration, additional
trials and retaining previous fits. It cannot be assigned to AI training.
The [local models](../2026-12-17/training.md) were unchanged.

No new window, independent visit or station supports a new sky claim.
The test did not establish OFF rejection, adjacent-channel rejection,
instrumental DC exclusion or persistent sky drift for any source.
Receiver structure and interference remain plausible. Another epoch with
matched reference pointings and adjacent channels is needed. The daily
candidate lists and search code remain unchanged.
