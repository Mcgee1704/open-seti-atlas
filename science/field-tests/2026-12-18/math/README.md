# Which results survive a paired comparison?

[Latest experiment](../README.md) · [Sources](../../../../RESEARCH-CREDITS.md#reproducing-the-latest-study)

**Audit of the 17 December 2026 measurements** · [Source revision](https://github.com/Mcgee1704/open-seti-atlas/tree/f1c29eff11abd3e47022f7b9a29b9893d2aa53e1/science) · [Group counts](groups.json) · [Recalculate](verify_math.py) · [Contributors and data sources](../../2026-12-17/contributions.md)

Two separate questions matter. On **injected tracks**, the longer search and
shifted grid together recovered 753 more lines on a recorded background and
786 more on simulated noise. On **unmodified telescope measurements**, a
separate six-scan survey found a target excess of 0.64 percentage points.
Its interval spans zero. Neither result establishes a source.

## Signal recovery on the same injected lines

The [blc23 voltage experiment](../../2026-12-17/README.md) injected
4,096 tracks into distinct windows on each background. Of these, 1,024
had amplitude 0.03% of the polarization RMS. The table counts a line
once if one eligible estimate puts it within one original frequency bin
at both ends of the same 14.32 s prefix. The three result columns are cumulative.
The search uses fixed signal-processing rules. A [learned ranking](../../2026-12-17/training.md)
does not enter the localization test.

- **Short** keeps the original 33-rate estimates.
- **Native** adds the [strict 125-block search and refits](../../2026-12-17/controls/README.md)
  in originally flagged windows.
- **Shifted** also adds the [complete half-bin grid](../../2026-12-17/halfstep/README.md)
  and its refits. It tests the same duration as Native.

| Background and denominator | Short | Native | Shifted | Shifted minus Short, percentage points [95% interval] |
| --- | ---: | ---: | ---: | ---: |
| Recorded, all 4,096 | 1,139 | 1,745 | 1,892 | +18.38 [12.96, 23.73] |
| Recorded, weakest 1,024 | 12 | 20 | 26 | +1.37 [0.78, 2.05] |
| Simulated, all 4,096 | 1,127 | 1,703 | 1,913 | +19.19 [13.11, 25.10] |
| Simulated, weakest 1,024 | 10 | 19 | 19 | +0.88 [0.39, 1.46] |

The last step alone added 147 and 210 localizations. At the lowest
amplitude it added **6 and 0**, respectively. The weakest incremental
gains were 0.59 [0.10, 1.27] and 0.00 [0.00, 0.00] percentage points.
The latter interval means every resampled group had zero gain. It says
little about performance on a new recording. In eight separate reduced-band
[control simulations](../../2026-12-17/controls/simulation.json), Short
and Native each localized 1 of 128 weakest lines. Eight other
[neighbour trials](../../2026-12-17/halfstep/fresh.json) gave 2 of 128
with Native and 4 of 128 with selected half-bin neighbours. Those trials
tested a restricted search.

### How the intervals were obtained

We recounted the saved fits using [independent endpoint arithmetic](recount.py).
For each group, subtract the earlier number recovered from the later
number. Sum the 16 paired differences, divide by the denominator and
multiply by 100. The cumulative interval uses the direct Shifted minus
Short difference. Adding separate interval endpoints would ignore pairing.

The bootstrap draws 16 whole drift and frequency-offset groups with
replacement, 5,000 times, with NumPy seed 17124232. Each group contains
256 tracks including 64 at the weakest level. The same draw applies to
both methods. The table reports the 2.5th and 97.5th percentiles. These
are descriptive intervals conditional on the design and shared background.
In [groups.json](groups.json), `confirm` denotes the recorded background and
`new` the simulated background. The same counts file supports the separate 22.37 s endpoint
test, which uses a tighter tolerance. Repeated analyses of a single
observation do not add independent observing dates.

### Search extent and multiple tests

With 524,288 complex samples per block per polarization and a sample rate
of 2,929,687.5 Hz, duration is sample count divided by sample rate. The
native spacing is 1/T. A change of one bin over T gives drift step 1/T².

| Blocks | T, s | Native spacing, Hz | Rates | Drift step, Hz/s | Maximum absolute drift, Hz/s |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 80 | 14.316558 | 0.069849193 | 33 | 0.004878910 | 0.078062556 |
| 125 | 22.369621 | 0.044703484 | 81 | 0.001998401 | 0.079936058 |

The combined grid samples every 0.022351742 Hz. The intrinsic
125-block spacing stays at 0.044703484 Hz. Both duration and drift
coverage changed in the first step, so the gain cannot be assigned to
one of them alone.

The [Gaussian calculation](../../2026-12-17/controls/README.md#why-this-cutoff)
uses 65,536,000 × 81 = 5,308,416,000 trials per long grid. Evaluating its
tail at 15.24290824 gives an upper bound of 0.0099999998945 for any
strict crossing on one grid. A union bound over both grids gives at most
0.02 under the model, even with dependence. It excludes the original
flags, below-threshold refits and other searches. Three noise controls
retained 159, 143 and 142 flags out of 10,240 windows each. The looser
union in the original study gave 276, 245 and 259. A fixed count of flags
can still allow more opportunities for chance matches within each window.

## Telescope controls and the effect of selection

The [blc26 survey](../../../discovery/followups/2026-12-17/README.md)
used power spectra with 2.793968 Hz channels and 0.05 Hz/s slope steps.
Its 26 completed recorder blocks contributed 832 windows across six visits,
or 4,992 measurements. It is a different experiment from the voltage trial.

| Quantity | Recalculation |
| --- | ---: |
| Target crossings | 219 / 2,496 = 8.77% |
| Reference crossings | 203 / 2,496 = 8.13% |
| Target minus reference | +16 / 2,496 = +0.64 percentage points |
| Paired block interval | [−1.52, +2.96] percentage points |
| Whole-scan assignments reaching at least the target count | 2 / 8 paired, 6 / 20 unrestricted |

The three scan-pair differences are −1, +7 and +10. Resampling whole
blocks retains all six pointings and 32 windows per pointing in each
block. The interval uses 20,000 draws of 26 blocks with seed 20261217.
These data share one observing epoch. Label exchangeability remains an
assumption, particularly in the presence of radio interference.

The [full catalogue](../../../discovery/followups/2026-12-17/global-pairs.json)
has 4,544 marks in 54,144 scan measurements. Across distinct scans, we
recalculated 8,602,250 comparisons per hypothesis. Of these, 1,523,414
involved at least one new mark and yielded zero matches. The 15 historical
match records represent **eight distinct pairs**. Seven qualify under
both the fixed-frequency and propagated-drift criteria.

For a separate [ATA holdout](../../../discovery/followups/2026-12-17/beam-check.json)
of 35 simultaneous beam pairs, the selected position ranked among the
top four in 5 target and 1 reversed comparison. Swapping the beams in
seven groups of five yielded a difference at least this large in 24 of
128 assignments at that position, and in 124 of 128 somewhere among the
81 positions. This exploratory result depends strongly on where one
allows a match. Beam symmetry has not been established.

## Timing the same workload

| Workload | Earlier median | Later median | Ratio of medians |
| --- | ---: | ---: | ---: |
| [Read and verify](../../2026-12-17/controls/io.json), six pairs | 2.798 s | 2.069 s | 1.352× |
| [First 33-rate GPU pass](../../2026-12-17/halfstep/speed.json), three pairs | 5.484 s | 4.132 s | 1.327× |

The first pass covers 168,345,600 input bytes, integrity checks, both
polarizations, search, reduction and export. Acquisition, compilation,
subsequent audits and durable synchronization are excluded. The median of its three
individual speed ratios is 1.370×. The ratio of medians corresponds to
a 24.65% time reduction. Each timed run retained 3,499 tracked events,
234 flagged windows and 138 priorities. One intermediate maximum differed
from the CPU in an unmarked window. Equal selections here do not establish
general numerical equivalence.

The [single CPU reference](../../2026-12-17/measurements.json) of
233.434 s divided by the later GPU median gives **56.49×**. A 1,000×
pass would require 0.233434 s, leaving a factor of 17.70. Even at an
[ideal 600 MB/s](../../2026-12-17/README.md#speed-and-numerical-agreement), reading the same uncompressed input over one link takes
0.280576 s. This bound depends on the representation and storage path.
The longer searches cost additional time. Catalogue queries reuse detected
peaks and omit raw signal processing. Combining any of those timings or
multiplying the speed ratios would give an invalid comparison.

## Reproduce the arithmetic

From the repository root, run the following command with Python and NumPy
(tested with Python 3.14 and NumPy 2.5.5).

```bash
python science/field-tests/2026-12-18/math/verify_math.py
```

The check uses public tables and the 16 aggregate counts per stage.
It reconstructs the bootstrap intervals, recounts crossings, checks
match identities under both hypotheses and enumerates all grouped beam
swaps. It does not rerun raw acquisition or time the hardware. The
optional [recount script](recount.py) takes the original 17 December
field-test folder and three local directories in order, containing
the archived short fits, native banks and complete shifted fits.
It prints the counts used here. That step requires the original local
intermediates. Only aggregate group counts accompany this audit.
