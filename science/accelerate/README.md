# Milestone · Faster searches across six Green Bank scans

On 16 December 2026 we tested two changes to Open SETI Atlas 0.5.0 Field Station.
A frequency index speeds up repeated comparisons of previously measured peaks.
A separate filter speeds up the first search in local power spectra. Both are
optional experiments. The historical results remain unchanged.

## Weak lines and coherent frequency drift

The [weak-line study](weak/README.md) adds two checks to the
[daily procedure](weak/DAILY.md). In a confirmation trial on recorded
voltages, the combined search localized 1,045 of 4,096 injected lines,
up from 61. Noise flags rose from 95 to 151 out of 10,240. The compact
GPU export reproduced both review lists in 4.34–4.40 seconds from disk
using stored references. The report separates these timings from the
additional checks on new channels.

## Four signal families and wider drift coverage

The [four-family experiment](classic/README.md) adds spikes,
Gaussian profiles, triplets and periodic pulses. It covers drift rates
up to ±50 Hz/s. In a controlled test it localized 180 of 288 injected
patterns within the correct scan and family. The supplemental pass
took 218.35 seconds for 9,792 decoded spectra. The original search and
all of its results remain available.

## Six-scan review order and checked GPU search

A [local ranking pilot](ranking/README.md) placed 70.61% of target-only
injections in the first third of the review queue, compared with 65.44%
for the simple target-minus-reference score. The pilot covers one
observation. It retains every window and leaves detection thresholds
unchanged. A separate GPU replay reproduced all 51 result files for
9,792 decoded spectra in 16.83 seconds. The report includes the
exhaustive training protocol, limitations and a comparison with
SETI@home Classic.

## What changed

| Workload | Previous implementation | New implementation | Speedup |
|---|---:|---:|---:|
| All 49,152 peaks, prepared query | 13.58–13.79 s | 2.11–2.19 ms | 6,301–6,425× |
| Standard repeat search, 4,122 prepared peaks | 446–455 ms | 0.109–0.110 ms | 4,071–4,191× |
| 81 settings, starting from loaded rows including grouping or sorting | 37.37–38.76 s | 17.06–17.36 ms | 2,191–2,233× |
| First search in 192 local spectra, validation block | 8.31–8.40 s | 3.77–3.91 s | 2.15–2.21× |

**What does a first query cost?** Building the index from loaded rows reduces
the full-catalogue speedup to **213–288×**. Adding the measured file read and
validation time to both sides gives an estimated **23–24×** for that single
query. The latter is a sum of measured stages. No figure here measures an
entire observing campaign, archive downloads or an AI model's response time.

For the 81 settings, opening an existing index and verifying 18 input files
took 27–32 ms including the queries. Building the on-disk index from scratch
and querying it took 536–585 ms. Those comparisons give 1,179–1,427× and
66–70× respectively against the already loaded reference loop. Different
hardware, file caches and signal densities can change these ratios.

[Timing samples, source hashes and input hashes](measurements.json) cover two
local runs on an Intel Core i7-6700K with Linux, Python 3.14.10, NumPy 2.5.5
and GCC 16.2.1. Ranges span the two runs. Ratios were calculated within each
run before rounding. Timing excludes compilation, interpreter startup, result
serialization and subsequent scientific review.

## What was compared

The [frozen follow-up](https://github.com/Mcgee1704/open-seti-atlas/tree/b0f92d6a3794b1e1338180272cf2c119b2a8d17a/science/discovery/followups/2026-12-16)
uses [Breakthrough Listen observations of 3I/ATLAS](https://seti.berkeley.edu/atlas/).
Each of six scans, 0045 through 0050, contributes one maximum from each
of 8,192 windows. For a fixed frequency and for a linearly drifting frequency,
we ask which peaks in different scans are consistent with one another.

* **Standard search.** The published score cut of 5.359151704977687 admits
  4,122 peaks. There are 7,078,836 possible pairs per hypothesis. Both methods
  reproduce the [archived 15 matches](../discovery/followups/2026-12-16/global-pairs.json).
* **Sensitivity to settings.** Nine frequency tolerances from 0.25 to 2.25
  channels and nine drift tolerances from 0 to 0.4 Hz/s give 81 combinations.
  The two methods agree on every ordered result, including event identities,
  frequency differences and counts.
* **Full-catalogue stress test.** Setting the cut to zero includes all 49,152
  positive maxima. Both methods return 51 matches from 1,006,632,960 possible
  pairs per hypothesis. The scientific threshold remains unchanged. A pair
  can occur under both hypotheses, and some involve reference scans.

The [NumPy reference](check_pairs.py) exposes the two tolerances in the
[original loop](../discovery/followups/2026-12-16/global_pairs.py).
The [new implementation](pairs.cpp) sorts peaks by frequency before searching.
If the maximum absolute drift is R, the time span is T and the frequency
tolerance is B, a gap greater than R × T + B cannot match either hypothesis.
The coarse test includes one extra Hz for rounding. The final comparisons
use the original tolerances. The index stores input features and provenance.
Every query recalculates its matches. A peak catalogue cannot recover weaker
signals hidden behind a stronger maximum in the same window.

The full-catalogue test compares medians of three samples per run, averaging
30 fast queries per sample. The standard test uses seven samples and 500 fast
queries per sample. The grid compares one reference pass per run with the
mean of nine indexed passes from loaded rows or the median of nine reloads.

## Reproduce the catalogue results

Use the repository root, a Python 3.12+ environment with the project
dependencies and a C++17 compiler on Linux. All catalogue inputs are in this
repository. No telescope download or AI subscription is needed.

```bash
s=science/accelerate
d=science/discovery/followups
w=work/benchmark
mkdir -p "$w"
g++ -O3 -ffp-contract=off -std=c++17 -fPIC -shared "$s/pairs.cpp" -o "$w/pairs.so"
python -m unittest discover -s "$s" -v
python "$s/check_all.py" "$d" "$w/pairs.so"
python "$s/check_pairs.py" "$d" "$w/pairs.so"
python "$s/pairs.py" "$d" --library "$w/pairs.so" --cache "$w/cache" --grid
```

The tests cover randomized inputs, boundary cases, ties, negative drift,
missing scans and cache invalidation. To help independently verify the
milestone, [share a reproduction](../../CONTRIBUTING.md) with the revision,
CPU, compiler flags, versions, timings and any differences in returned pairs.

## Separate spectral search

The [optional filter](matched.cpp) uses AVX and FMA on x86 for the specific
49 × 1,801 geometry, 162 paths, 1,024 offsets, 15 taps and seven durations.
It screens paths in single precision with a conservative rounding bound.
Paths that can still win are evaluated in the original double-precision
order. Use round-to-nearest and the compiler flags below. Avoid fast math.

Each block covers 192 spectra across six scans. The development block improved
from 8.29–8.57 s to 3.78–3.87 s. The separate validation block is shown in
the table. Both implementations agreed on every score, time, duration,
frequency offset and drift. Checks also agreed on 32 injected examples and
two tied backgrounds. These results establish numerical agreement on the
tested cases. [Weak-signal recovery and false alarms](../weak-signal-benchmark.md)
require a separate study.

The spectral test requires local observation slices. Use the source manifests
and retrieval procedures for [15 December](../discovery/followups/2026-12-15/METHODS.md)
and [16 December](../discovery/followups/2026-12-16/METHODS.md) in a separate
checkout. Keep the six scan files per block as `<scan>-<block>.npy` under
`work/search-20261215/c26` for block 12 and `work/search-20261216/c26` for block
13. The benchmark checks the SHA-256 of each slice against the published
manifest. It includes local file opening, hashing, normalization, search and
comparison with archived fits. Template weights are warmed. The development
run uses three passes per implementation and validation uses one per run.

```bash
p=science/discovery/followups/2026-12-13
g++ -O3 -march=native -ffp-contract=off -fopenmp-simd -std=c++17 -shared -fPIC "$p/matched.cpp" -o "$w/base.so"
g++ -O3 -march=native -ffp-contract=off -fopenmp-simd -std=c++17 -shared -fPIC "$s/matched.cpp" -o "$w/matched.so"
python "$s/check_raw.py" "$d" "$w" --work work
```
