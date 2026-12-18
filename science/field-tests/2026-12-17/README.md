# When a longer observation helps a weak line

[Research guide](../../../science/README.md) · [Data and skill credits](../../../RESEARCH-CREDITS.md#research-skills)

**Open SETI Atlas · 17 December 2026 · Green Bank · single-computer experiment**

Extending a coherent measurement from 14.32 to 22.37 seconds reduced the native
frequency spacing by 36%. Keeping the previous results and adding the longer
search recovered 102 of 1,024 very weak test lines on one recorded background,
up from 12. The corresponding noise control also produced 117 more flags.
**Keep both estimates.** Replacing the short search would have lost 40
previously localized lines across the four amplitudes in that experiment.

[Measurements](measurements.json) · [Reproduction](#reproduction) ·
[How we train and use local AI](training.md) · [Findings for contributors](contributions.md)

[Follow-up on noise controls and faster input](controls/README.md)

[Faster first pass and half-bin recovery tests](halfstep/README.md)

## Data and scope

We thank Breakthrough Listen and the Green Bank Telescope team for the
[public 3I/ATLAS observations](https://seti.berkeley.edu/atlas/).
This test uses the first coarse channel from recorder blc23, scan 0013,
[file 0000](https://bldata.berkeley.edu/ATLAS/GB_ATLAS_raw/blc23_guppi_61027_17226_DIAG_3I_ATLAS_0013.0000.raw).
Only a small part of the recording was analyzed. Each 8-bit complex stream
has 2,929,687.5 samples/s per polarization. The two polarizations contribute
power after separate phase corrections and transforms.

We started at block 1. Header 0 reports 16,383 packets, with both drop
counters at zero. Blocks 1 through 125 report 16,384 each and advance by
16,384 in packet index. The first header warrants clarification. It cannot
establish a missing sample or an archive fault. We verified the archive
version, record layout, timestamps, sample clock and channel hashes.
The [archive documentation](https://github.com/UCBerkeleySETI/breakthrough)
explains the header layout and timing.

## Paired line recovery

| Quantity | Short | Long |
| --- | ---: | ---: |
| Contiguous blocks | 1–80 | 1–125 |
| Complex samples per polarization | 41,943,040 | 65,536,000 |
| Native spacing, Hz | 0.069849 | 0.0447035 |
| Bins per fixed physical window | 4,096 | 6,400 |
| Linear drift grid, in units of 1/T² | −16 to +16 | −40 to +40 |

Both searches cover 10,240 windows. T denotes the coherent duration in
seconds. We used unpadded transforms. The longer grid spans the original
physical drift range. Both duration and grid changed, so the results cannot
separate their effects. The short search keeps the zero-drift, even-rate
and full-grid estimates. The long search keeps zero drift and the best
of 81 rates. Each score is peak power divided by the zero-drift window mean.

We used the 21st highest value among 2,048 fixed calibration windows for
each score, with a strict greater-than test. We scaled both long thresholds
together to match the short search's 135 flags on one simulated pilot
(seed 6102918), then froze them. This calibrates each duration on the pilot.
The union itself has more opportunities to flag noise.

Each test adds 4,096 synthetic drifting lines in distinct windows. Amplitudes
are 0.03%, 0.04%, 0.05% and 0.06% of the original polarization RMS, equally
represented. The first test uses the actual voltage background and the
[held-out placement](../../accelerate/weak/drift/confirm.py). The second
uses a new design (17123331) on simulated quantized noise (17123332).
The latter case uses the same noise with and without injection. The first
negative control is simulated separately (6102920). The short inputs were
verified as exact prefixes of the longer ones. An independent time-domain
sum checked 64 sampled instants per injected stream before scoring.

A localization requires an eligible estimate in the injected window within
one original bin at **both ends of the original interval**. The stricter
long-interval check, reported separately, uses one new bin at both new
endpoints. We retained each qualifying estimate when merging results.

| Selection | Recorded background, all / weakest | Simulated background, all / weakest | Noise flags in three controls |
| --- | ---: | ---: | --- |
| Short | 1,139 / 12 | 1,127 / 10 | 159, 143, 142 |
| Long alone | 2,450 / 98 | 2,267 / 57 | 129, 111, 132 |
| Both estimates in already flagged windows | 1,325 / 13 | 1,286 / 14 | 159, 143, 142 |
| Union of both searches | 2,490 / 102 | 2,361 / 64 | 276, 245, 259 |

Each noise column entry counts flags out of 10,240 noise windows. The third
control (17123901) was added after the main experiment. The long search
alone lost 40 and 94 previously correct localizations. The union preserved
them by construction. The strict extended-interval check yielded 2,409 and
2,218 localizations for the union. Unmodified telescope data produced 234
short and 230 long flags, with 423 unique windows. The 189 additions are
review items with unknown origin. No additional observing day was tested.

The weakest-level paired gains were 8.79 and 5.27 percentage points.
Descriptive 95% bootstrap intervals were 6.05–11.52 and 3.22–7.42 points.
We resampled the 16 groups sharing drift and fractional offset, preserving
the pairs within each group (5,000 draws, seed 17123511). These groups
share a background. The intervals cannot characterize variation across
telescopes, epochs or interference conditions. Most weakest-level lines
still escaped both searches.

**Exploratory review budget.** Raising the maximum normalized score
threshold to 1.041254 on pilot noise restored 135 pilot flags. The three
controls yielded 140, 114 and 142 flags. Reviewing only those windows would
have missed 10 and 11 earlier correct localizations. This threshold is
unsuitable as a rejection rule. Neither it nor the long search has changed
the operational queue.

## Two lines and four phases

We added two equal tones separated by 0.089407 Hz to both polarizations,
then rounded and clipped back to signed 8-bit values. The test requires the
two strongest peaks in a 37-bin neighborhood at offsets −1 and +1 and a
central valley at least 6 dB below the smaller peak.

| Initial phase difference | Short valley, dB | Long valley, dB |
| --- | ---: | ---: |
| 0 | 7.61 | 43.00 |
| π/2 | −1.87 | 43.00 |
| π | −1.24 | 43.00 |
| 3π/2 | 9.74 | 43.00 |

Both transforms passed the original equal-phase test. We then added the
other three phases. The longer transform passed four of four, the shorter
two of four. The tones align with the long grid, which favors this design.
This small test illustrates phase sensitivity. It cannot establish a
general resolution limit. An independent NumPy replay reproduced all four
decisions for each duration.

## Speed and numerical agreement

A separate **same-work** test read 168,345,600 bytes from storage, checked
the original 80 blocks, searched 33 rates, summarized windows and exported
results. Hardware was a Core i7-6700K, 32 GB RAM and a GTX 1060 6 GB.
No input file pages were resident at the start of these measurements.
Network acquisition, compilation and the subsequent independent comparison
are excluded.

| Backend | Read and verify, s | Search and summarize, s | Export, s | Total, s |
| --- | ---: | ---: | ---: | ---: |
| NumPy, one run | 2.721 | 230.295 | 0.419 | 233.434 |
| OpenCL, run 1 | 5.562 | 2.651 | 1.143 | 9.357 |
| OpenCL, run 2 | 3.408 | 2.304 | 0.390 | 6.102 |
| OpenCL, run 3 | 3.780 | 2.346 | 0.411 | 6.537 |

The end-to-end ratio against the GPU median was **35.71×**. The compute
ratio was 98.18×. One CPU run gives no estimate of CPU timing variance.
All 3,499 tracked threshold positions in the original 17-rate stage, 234
marked windows, 138 priorities and final selected fits agreed. One of
337,920 intermediate maximum positions differed in an unmarked window.
A double-precision direct sum favored the CPU position. The result supports
agreement of these decisions on this input only.

A 1,000× first pass would require 233.43 ms overall. Even an ideal
[600 MB/s SATA link](https://sata-io.org/sites/default/files/documents/SATA-Revision-3.0-FAQ-FINAL.pdf#page=4)
needs 280.58 ms to read this uncompressed input. That bound applies to
this storage path. The GPU calculation alone also exceeds the target.

The larger 81-rate trial took 11.76 s from memory through readback,
compared with 19.40 s for separate GPU stages. All 829,440 peak positions,
powers and window sums matched between those implementations. A separate
NumPy test covered three planes (−40, 0, +40), 196,608,000 bins in total.
All 829 threshold positions and window maxima locations agreed. Relative
RMS error was below 1.28 × 10⁻⁶. The extra observation and computation are
additional work. This experiment provides no speed ratio against SETI@home.

## Reproduction

See the [original protocol](../../accelerate/weak/drift/compact/longer/PLAN.md)
and [subsequent checks](../../accelerate/weak/drift/compact/longer/ROBUSTNESS.md).
We used Python 3.14 and NumPy 2.5.5 on Linux. Start in the repository root.
Choose a fresh local directory outside version control. The first two commands
using Python request about 251 MiB of selected public byte ranges and validate
the archive. Stop if the archive has changed. The phase check uses a CPU
and several GiB of RAM. The full paired search also needs a C++17 compiler,
OpenCL headers, a suitable GPU with FP64 support and the OpenCL runtime.

```bash
d=$(mktemp -d)
q=science/accelerate/weak
x="$q/drift/compact/longer"
f=science/field-tests/2026-12-17
python "$q/raw_channel.py" "$d/first"
python "$x/acquire.py" "$d/first" "$d/more"
python "$f/phase_check.py" "$d/first" "$d/more"
python "$x/replicate.py" "$d/first" "$d/more" > "$d/replay.json"
python "$f/verify.py" "$d/replay.json"
```

With only NumPy, run `python science/field-tests/2026-12-17/verify.py`
for the offline consistency and bootstrap checks. The full replay
regenerates both injection tests, the three noise counts and observed
coverage from the two input directories. It does not time the separate
cold disk experiment. Runtime, floating-point results and peak ties can
vary by device. Report any discrepancy with the software and device
versions. Keep the downloaded data, spectra, individual results and trained
parameters local under the [data policy](../../data-and-privacy.md).

### Reading the aggregate file

In `replication`, window-count arrays list short, long, union and short-only
counts in that order. Localization pairs give all amplitudes and the weakest
subset. The recorded background is `confirm`, and the simulated background
is `new`. The two entries in each phase row give short and long valley depths.
The review controls follow the recorded-background control, simulation
control and fresh noise order. The original control for each case remains
separate. No individual detection coordinates are included.
