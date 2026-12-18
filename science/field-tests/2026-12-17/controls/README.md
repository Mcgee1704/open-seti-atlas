# How many extra lines can we recover at the same observed noise count?

[Research guide](../../../../science/README.md) · [Data and skill credits](../../../../RESEARCH-CREDITS.md#statistical-analysis)

**Open SETI Atlas · 17 December 2026 · Exploratory follow-up**

On a recorded background we localized **20 of 1,024** injected lines at the
lowest amplitude, up from 12. On a synthetic background we localized **19
of 1,024**, up from 10. The number of flagged windows stayed unchanged on
three separate noise controls. Eight smaller simulations reproduced the
overall improvement but showed **one recovery out of 128 at the weakest
level with either method**. The gain at that level needs independent data.

[Original study and data source](../README.md) · [Full-rate results](full.json) ·
[Simulations](simulation.json) · [Checked read times](io.json) ·
[Source and protocols](../../../accelerate/weak/drift/compact/streamed/)

## What changes in the search

We reused the Green Bank blc23 channel, all 33 short rates over 14.32 s,
all 81 long rates over 22.37 s and the published cutoffs. The 80 input
blocks are a shared prefix of the 125-block observation. Native spacing
changes from 0.069849 to 0.0447035 Hz. We keep all short estimates and
compare four additions. These are deterministic calculations. No model
chooses which samples or candidates survive.

- **Refit** adds the best long estimate to each short-flagged window even
  below the long threshold. This differs from the earlier study's refit,
  which required a qualifying long estimate.
- **Strict** adds the best long estimate only above a new cutoff of 15.24290824.
- **Both** applies these two rules together. A long estimate counts once.
- **Union** repeats the previous broad search, adding qualifying zero-drift
  and best long fits using the original pilot thresholds.

## Paired results

Each full-rate trial has 4,096 injected lines in separate windows, with
1,024 at each of four amplitudes. The weakest amplitude is 0.03% of the
polarization RMS. Each entry below gives **all correct / weakest correct**.
A fit must agree with the injected frequency within one short bin at both
ends of the 14.32 s prefix. We count each line at most once.

| Search | Recorded background | Synthetic background | Noise flags, three runs of 10,240 | Unmodified observation |
| --- | ---: | ---: | ---: | ---: |
| Short | 1,139 / 12 | 1,127 / 10 | 159, 143, 142 | 234 |
| Refit | 1,341 / 16 | 1,297 / 16 | 159, 143, 142 | 234 |
| Strict | 1,673 / 16 | 1,648 / 14 | 159, 143, 142 | 234 |
| Both | 1,745 / 20 | 1,703 / 19 | 159, 143, 142 | 234 |
| Union | 2,490 / 102 | 2,361 / 64 | 276, 245, 259 | 423 |

With both rules, the recorded injection trial gained 404 flagged windows
and the synthetic trial gained 406. All additions were in injected
windows. Flags outside those windows stayed at 140 and 91. At the lowest
amplitude, flagged targets rose from 40 to 44 and from 28 to 31. Some
localization gains come from better fits to windows already flagged.
An extra estimate gives another opportunity for a chance match. Neither
of the first two noise controls matched a planted track when evaluated
against the corresponding injection plan. For the third noise control
we reused the archived short and union counts and verified that the
long strict rule selected zero windows.

For the weakest group the gains were 0.78 and 0.88 percentage points.
Descriptive 95% percentile intervals were 0.29–1.27 and 0.39–1.46 points
after 5,000 paired resamples of 16 drift groups (seed 17124232). The
groups share a background. These intervals describe variation within
the trials. We had seen the earlier study before fixing this protocol.
The stricter endpoint test uses the full 22.37 s and one long bin. Short
and both then gave 751 / 9 and 1,711 / 19 on recorded data with injections,
and 531 / 4 and 1,623 / 14 on synthetic data with injections.

On the unmodified observation, the local supplement retained the exact
234 flagged IDs and all 138 priorities. It provides one additional fit for
each of these windows. Only 22 passed the strict cutoff, all inside the
original list. These marks have no confirmed astrophysical origin.

### Independent seeds at reduced bandwidth

We computed every rate on the CPU for eight fresh trials of 64 windows
each, with the original durations and 1/160 of the bandwidth. Multiplying
the relative amplitudes by √160 preserves nominal coherent signal-to-noise
ratio before quantization. We kept the conservative full-band cutoff.
This smaller search has fewer opportunities for false alarms.

| Search | Prefix, 512 / 128 trials | Longer horizon, 512 / 128 trials | Noise flags out of 512 |
| --- | ---: | ---: | ---: |
| Short | 154 / 1 | 89 / 0 | 8 |
| Refit | 175 / 1 | 159 / 1 | 8 |
| Strict | 202 / 1 | 168 / 0 | 8 |
| Both | 207 / 1 | 191 / 1 | 8 |
| Union | 281 / 11 | 259 / 11 | 14 |

### Why this cutoff

Under independent circular white Gaussian noise of equal variance in both
polarizations, a normalized bin power follows a Gamma(2, 1) law. The local
mean uses L = 6,400 zero-drift bins and can share noise with the tested
chirp. Keep L − 1 orthonormal directions in the window orthogonal to the
chirp. Their summed power is independent of the numerator and follows a
Gamma(b, 1) law with b = 2(L − 1). Omitting the remaining nonnegative
power increases the ratio. This gives a scaled
[beta-prime tail](https://docs.scipy.org/doc/scipy/tutorial/stats/continuous_betaprime.html).
A [union bound](https://www.itl.nist.gov/div898/handbook/prc/section4/prc473.htm)
over M = 65,536,000 × 81 tests bounds the chance of any strict long
crossing on this single ideal channel by

    M (1 + t/L)^(-b) (1 + b t/(L + t)).

We require this expression to be at most 0.01 and round the root upward.
The [forward check](tail-check.json) gives 0.00999999989447. With SciPy
1.18.1, directly inverting the survival function and evaluating it again
gave 0.01000013435. Checking the forward probability matters in this tail.
The bound only covers the added strict test under the ideal model. Real
interference, quantization, clipping, unequal polarizations, repeated
searches and the original short flags fall outside that guarantee.

## Reading the same input faster

On the local Linux Btrfs volume, sorting the 80 files by their first
reported extent and overlapping validation with reads reduced median
read and verification time from **2.798 to 2.069 seconds** (26.0%).
We read ordinary files, restore time order by block ID and check every
header, block checksum and the assembled SHA-256. Three rotating trials
per method selected the candidate. It won all six fresh alternating
pairs. The ratio of medians was 1.352× and the median paired ratio was
1.329× (range 1.297–1.472×). Four parallel readers were slower here.

Each trial started with zero resident pages among the 41,120 input pages.
We checked process and partition read counters for 168,345,600 input
bytes. The drive cache and concurrent activity were uncontrolled. Sorting
and integrity checks are timed. Device computation and output are excluded.
The original end-to-end measurement remains **35.71×** against one
233.434 s CPU run. The new GPU experiment could not allocate its working
buffer. We cannot multiply the read ratio by the earlier speedup. The
1,000× goal would allow only 233.43 ms overall on this reference task.
The longer search costs additional time.

## Reproduction

Use the repository root, Linux and the environment in the
[original instructions](../README.md#reproduction). Start with an empty
local directory. The first checks only require NumPy and Python.

```bash
d=$(mktemp -d)
q=science/accelerate/weak
c="$q/drift/compact"
z="$c/streamed"
f=science/field-tests/2026-12-17
export PYTHONPATH="$c/longer:$c:$q/drift:$q"
python -m unittest discover -s "$z"
python "$f/controls/verify.py"
python "$z/blind.py" "$f/measurements.json" "$d/simulation.json"
python "$f/controls/verify.py" "$d/simulation.json"
```

With SciPy installed, run the forward check. The remaining commands
use the two validated directories from the original study. The reader
experiment requires Linux x86-64, FIEMAP, a SATA device reporting 6.0 Gbps
and 4 KiB pages. It requests clean page eviction only for the test input.
The full-rate replay needs the original OpenCL environment.

```bash
python "$z/tail_check.py" "$f/controls/full.json"
python "$z/input_order.py" "$d/first" "$d/screen.json"
python "$z/input_confirm.py" "$d/first" "$d/screen.json" "$d/read.json"
python "$z/replay_controls.py" "$f" "$d/first" "$d/more"
```

This follow-up scored the saved full-rate outputs and repeated the
small CPU experiment. An independent full-band observation at a fixed
review budget remains the next test. The daily search is unchanged.
