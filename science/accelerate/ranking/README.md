# A local ranker for six Green Bank scans

**16 December 2026 · Open SETI Atlas · Reanalysis and injection experiment**

For the same review budget, the trained ranker put **70.61%** of target-only
injections in the first third of the queue, compared with **65.44%** for
the difference between the strongest target and reference scores. All
windows remain available. On a separate numerical check, the batched search
reproduced the 51 original result files byte for byte.

[Protocol](PROTOCOL.md) · [Measurements and hashes](measurements.json) ·
[Observation sources](../../discovery/followups/2026-12-16/sources.json) ·
[Original events](../../discovery/followups/2026-12-16/events.csv) ·
[Reproduction](#reproduction)

![Target-only cases by injected strength and ranking method](ranking.svg)

## Question and data

Can a small, locally trained model help an observer decide where to look first?
We used the [public Breakthrough Listen observations of 3I/ATLAS](https://seti.berkeley.edu/atlas/)
from Green Bank on 18 December 2025, recorder blc26. Scans 0045, 0047 and
0049 point at the target (ON). Interleaved scans 0046, 0048 and 0050 are
references (OFF). The fourth strip of the 16 December follow-up contains
1,632 windows per scan across blocks 13–63. Their centers range from
7,129.025 to 7,275.599 MHz with gaps. We used the
[archived slice hashes](../../discovery/followups/2026-12-16/samples.json).

Each window contributes three related cases. We kept the original background,
injected a drifting signal in the three ON scans, and paired that injection
with the same track added to one, two or three OFF scans. We computed the
six fits once for each original and injected group. Cases share identical
ON fits where appropriate. Each synthetic signal follows a constant drift
across scans and has a random start within each scan. Amplitude multiplies
a robust dispersion estimate in each row. This is a simulation of reference
contamination. Real interference may be absent from every reference scan.

## Model and test design

The inputs are the three ranked ON peak levels, two highest OFF levels, the
best alignment of ON pairs, the best ON–OFF alignment and the number of OFF
crossings. [Feature code](rank.py) quantizes levels and combines frequency
agreement, time separation and drift difference. A linear model assigns
one review score to each complete group. Scores are dimensionless and
uncalibrated. The original filter still supplies all scientific measurements.

[Training](train.py) enumerated every nonzero assignment of eight weights
from −2 through +2, or 390,624 models. Each received 3,328 pairwise
comparisons on 832 training groups. The top 64 entered selection on 256
other groups. Only then did we score the 544 groups from 17 held-out blocks.
All versions of each window stayed in one split. The observed selection
recall was 72.28%. No language model made a scientific decision.

### Results on the held-out frequency blocks

The simulated queue has 1,632 cases and 544 review slots. Ties at the
boundary receive fractional credit. The table gives expected counts, with
no advantage for the input order.

| Ranking method | Target-only cases in budget | Shared cases in budget | Original backgrounds in budget | Target-only recall |
|---|---:|---:|---:|---:|
| Trained model | 384.13 | 55.02 | 104.85 | 70.61% |
| Maximum ON minus maximum OFF | 356.00 | 158.00 | 30.00 | 65.44% |
| Maximum ON | 272.00 | 272.00 | 0.00 | 50.00% |

The primary difference was **+5.17 percentage points**. The 95% percentile
interval from 2,000 paired resamples of the 17 frequency blocks was
**+3.99 to +6.95 points**. This describes this observation under the
chosen simulation and split. It does not measure variation across days.

| Amplitude multiplier | Target-only cases | Model recall | ON minus OFF recall |
|---|---:|---:|---:|
| 2 | 136 | 25.72% | 13.97% |
| 4 | 136 | 65.22% | 59.56% |
| 6 | 136 | 91.52% | 88.24% |
| 10 | 136 | 100.00% | 100.00% |

There are trade-offs. The model promoted more unmodified backgrounds.
In direct comparisons of each target-only case to its own contaminated
counterpart, the model scored **85.20%** with half credit for ties.
The simple difference scored **86.67%**. The model tied on 157 such pairs,
the simple difference on 79. The model also left almost three quarters of
the weakest target-only examples outside the first third. **Never discard
a group because of its rank.** The operational CSV uses window IDs to
order exact ties and retains every group.

This is a test of review order. It does not establish a lower false-alarm
rate, localization of a hidden signal, or extraterrestrial origin. Original
backgrounds have no known negative label. A peak summary cannot reveal a
weaker track hidden by a stronger one. The separate
[weak-signal benchmark](../../weak-signal-benchmark.md) requires independent
observing days and remains open.

## Computational cost and checks

We measured an Intel Core i7-6700K and GeForce GTX 1060 6 GB with Python
3.14.10, NumPy 2.5.5 and GCC 16.2.1. The injection generator and search
processed 9,792 synthetic spectra in 58.67 s, including 306 original-filter
comparisons. Training from the saved fits took 4.10 s, including 3.83 s
for the exhaustive weight search. Scoring the held-out data and computing
the bootstrap took 0.46 s. Ranking all 1,632 unmodified groups, including
reading the manifest and CSV and writing the complete list, took 0.156 s.
The trained model can be reused locally. It adds a ranking step to the
scientific search.

The GPU evaluates 32 windows at a time. Two adjacent frequency offsets
share coefficients. Input hashes are checked while the GPU normalizes and
filters each batch. A separate CPU calculation uses the middle order
statistic on each odd-length axis. It checks every normalized value. The
screening bound retains tiles within 0.101 of the coarse maximum, allowing
0.05 per score under the [bounded-input assumptions](../matched.cpp).
Competitive tiles are recomputed by the original double-precision filter
in reference order. Each block also checks one full fit per scan against
the original implementation. Numerical failures trigger a reference replay
of the block and the remaining work. An invalid input digest stops the run.

| Same 768 windows, blocks 48–51 | Original four CPU processes | Checked batch | Ratio |
|---|---:|---:|---:|
| First paired trial | 9.053 s | 1.507 s | 6.01× |
| Second paired trial | 8.817 s | 1.364 s | 6.46× |

The order was original, batch, batch, original. These are individual wall
times for decoded local NPY input, checks, normalization, full-grid search
and survey JSON output. They include process pool or GPU initialization.
Imports, manifest parsing, compilation, archive retrieval, HDF5 decoding,
cross-scan comparisons and ranking are separate. On development blocks
28–31 the serial reference checks, overlapping checks and direct median
selection variants took 3.267, 2.980 and 1.464 s respectively. System load
and caching can change timings.

The complete replay of 9,792 windows took **16.83 s**, including 864,134,208
normalization comparisons and 306 full reference spot checks. All **876**
original threshold crossings were retained. All 51 JSON files matched the
archived output. A separate no-device check reproduced block 32 using the
reference fallback. The full six-scan pair report over 8,192 cumulative
windows still contained 15 matches. These are numerical checks on known inputs.

We repeated the full search from the release checkout in **19.06 s**.
All 51 block files again matched the originals, including a block already
present from a preliminary check. Every field in all 9,792 rows matched
the published event table. A separate four-process check on blocks 48–51
took 12.96 s. These replication runs were unpaired and are excluded from
the speed ratios above. Refitting on the same simulated measurements
reproduced the exact model file, review order and test metrics.

### What limits a first-pass speedup?

A predeclared target of 1,000× against a 9.971 s reference would allow
9.97 ms per 768 windows. Seven four-thread trials of SHA-256 verification
alone on immutable in-memory inputs took **154–215 ms** (median 175 ms).
All 9,792 recorded window hashes were distinct. Neighboring windows share
777 columns. Storing those columns once reduces 271.1 MB to 157.8 MB for
the timed batch, a factor of 1.72 in bytes. This cannot justify a 1,000×
first-pass claim. [Fast searches on prepared peaks](../README.md) measure
a different operation.

## Comparison with SETI@home Classic

The comparison refers to the published 2001–2002 client. It is not a
timing comparison against the full volunteer network or later BOINC versions.

| Property | SETI@home Classic | This Green Bank experiment |
|---|---|---|
| Input | Complex Arecibo samples near 1,420 MHz | Decoded blc26 power spectra in six scans |
| Work item | About 9.77 kHz for 107 s | 49 rows over 298.14 s, 1,801 stored channels, 1,024 trial offsets spanning 2.86 kHz |
| Drift sampling | 31,555 rates extending to ±50 Hz/s | 81 rates from −2 to +2 Hz/s in 0.05 Hz/s steps, two phases per rate |
| Frequency analysis | FFTs at 15 resolutions from 0.075 to about 1,221 Hz | 2.794 Hz channels, a 15-tap shape filter and seven durations |
| Scientific checks | Spikes, Gaussian beam transits, pulses and triplets, followed by candidate analysis | Short drift tracks, target/reference comparisons and a separate review order |
| Reported time | 10–12 hours per work unit on a typical 500 MHz computer of the period | 16.83 seconds for 9,792 already decoded spectral windows on this host |

Sources for the historical client are [Korpela et al., 2001](https://setiathome.ssl.berkeley.edu/sah_papers/CISE.pdf),
[Anderson et al., 2002](https://setiathome.berkeley.edu/sah_papers/cacm.php)
and [Three Years of SETI@home](https://setiathome.berkeley.edu/~korpela/papers/korpela_bioast02.pdf).
Classic covered a wider range of drift rates and resolutions. This experiment
uses dedicated target and reference scans for one object. Input representations,
coverage and objectives differ too much to infer a relative speed or sensitivity.

## Reproduction

Use Python 3.12+ with the repository dependencies on Linux. Use a fresh
working directory. The [retrieval procedure in German](../../discovery/followups/2026-12-16/METHODS.md)
and [source list](../../discovery/followups/2026-12-16/sources.json) identify
the original data. Keep verified files under `work/search-20261216/c26`.
The verification step compares every field of the generated block files
with the archived events before timing the four-process replay. Build
with GCC. The optional GPU path
requires OpenCL, double precision, FMA, OpenSSL development headers and
`xxd`. The current installer targets the local NVIDIA configuration.
All local artifacts, including trained weights, stay outside version control
under the [data policy](../../data-and-privacy.md).

```bash
s=science/accelerate
d=science/discovery/followups/2026-12-16
src=work/search-20261216
mkdir -p work
w=$(mktemp -d work/rank-XXXXXX)
export OMP_WAIT_POLICY=PASSIVE OPENBLAS_NUM_THREADS=1
python "$s/daily.py" install "$w"
ln -s "$PWD/$src/c26" "$w/c26"
python "$s/daily.py" batch "$w" --manifest "$d/samples.json"
python "$s/audit_input.py" "$d/samples.json" "$src/c26"
python "$s/single/reference.py" "$w/reference.so" "$w" --source "$w" --verify-events --blocks 48 49 50 51
python "$s/daily.py" pairs "$w" --day 2026-12-16 --root science/discovery/followups
cmp "$w/global-pairs.json" "$d/global-pairs.json"
gpu=()
if test -f "$w/batch.so"
then
    gpu=(--gpu "$w/batch.so")
fi
python "$s/ranking/simulate.py" "$d" "$src/c26" "$w/reference.so" "$w/simulation" "${gpu[@]}"
OPENBLAS_NUM_THREADS=4 python "$s/ranking/train.py" fit "$d" "$w/simulation" "$w/model.json" "$w/training.json"
python "$s/ranking/train.py" evaluate "$d" "$w/simulation" "$w/model.json" "$w/test.json"
python "$s/ranking/rank.py" "$w/model.json" "$d/samples.json" "$d/events.csv" "$w/priority.csv"
python "$s/ranking/plot.py"
python -m unittest discover -s "$s"
```

[Simulation code](simulate.py) regenerates the exact injection plan and
local cases from the published seed. The test scorer checks the hashes of
the simulated fits and injection truth against the frozen model.
[Figure source](plot.py) uses the archived aggregate measurements.
