# A faster first pass and a separate half-bin search

[Research guide](../../../../science/README.md) · [Data and skill credits](../../../../RESEARCH-CREDITS.md#gpu-optimization)

**Open SETI Atlas · 17 December 2026 · Green Bank blc23, scan 0013, channel 0**

The 33-rate first pass took **4.132 s** on one GTX 1060 and i7-6700K,
down from 5.484 s in a matched comparison. Against the original single
CPU run the ratio was **56.49×**. A separate, more expensive search
on the longer observation improved line recovery on both backgrounds.
The weakest group improved on one of them.

[Data and original study](../README.md) · [Earlier controls](../controls/README.md) ·
[Speed](speed.json) · [Complete shifted grid](complete.json) ·
[Selected neighbours](selected.json) · [Fresh simulations](fresh.json)

[Next experiment with twice the duration](../../2026-12-18/README.md) ·
[Paired arithmetic](../../2026-12-18/math/README.md) ·
[Additional per-band validation](../../2026-12-18/check_groups.py)

## Original 80 blocks, unchanged search

We sorted the 80 input files by first extent, checked each while reading
the next, and restored chronological order by block ID. The OpenCL kernel
combines the final eight-point and five-point transforms and power
calculation. A local memory store preserves the rounding boundary.
The comparison uses serial validation and separate final stages. Each
method includes reading 168,345,600 bytes, header and checksum checks,
device setup, both polarizations, all 33 rates, reduction, retaining
the full zero-drift power spectrum in memory, three CSVs and the maxima
archive. Compilation, network acquisition, subsequent independent audits
and synchronization to durable storage are outside the timing.

| Execution order | Method | Read and verify, s | Search, s | Export, s | Total, s |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1 | Earlier | 2.891 | 2.288 | 0.306 | 5.484 |
| 2 | Merged | 2.122 | 1.717 | 0.293 | 4.132 |
| 3 | Merged | 2.085 | 1.653 | 0.262 | 4.000 |
| 4 | Earlier | 2.847 | 2.323 | 0.311 | 5.480 |
| 5 | Earlier | 3.215 | 2.431 | 0.368 | 6.014 |
| 6 | Merged | 2.135 | 1.732 | 0.394 | 4.261 |

All three paired ratios favored the merged path (1.327×, 1.370×,
1.411×). The ratio of medians was 1.327×, a 24.7% time reduction.
The two changes share this comparison. The earlier 6.537 s GPU median
came from a different run series. We required zero resident input pages
before each trial and checked process and partition read counts.
Other activity and drive cache state remain uncontrolled.

### Which results agreed?

Two of eight candidate kernels changed millions of powers in each of
three planes and were rejected. Of the remaining variants, number 7
had the fastest median in the preliminary screen. All **1,384,120,320**
power values on the original channel agreed exactly with the unmerged
GPU output. Forced capacity overflow triggered full recomputation.
On two injection and two noise inputs the retained zero spectrum,
reduced statistics, locations and events matched the earlier GPU path.

The six timed runs preserved all 3,499 tracked threshold positions in
the original 17-rate stage, 234 flagged windows, 138 priorities, ranks
and selected fits. The CSVs matched the archived GPU files byte for byte.
Against the CPU the previously documented single intermediate peak
position difference in an unmarked window remained. Numerical agreement
on the tested data cannot establish universal losslessness.

At 233.434 s for a single CPU reference, **1,000× would require
233.43 ms for the whole task**. The measured median takes 17.70 times
that budget. The [single-link read bound](../README.md#speed-and-numerical-agreement)
alone is 280.58 ms for this uncompressed representation at 600 MB/s.
The measured compute stage alone also exceeds the target. An additional
[export-only experiment](write.json) grouped operations on the same saved
maxima. Six alternating pairs gave medians of 252 and 97 ms and identical
CSV bytes and archived arrays. That saving is excluded from the reported
first-pass result. The paired end-to-end writer study is pending.

## Longer 125-block observation, supplemental search

The longer observation gives a native spacing of 0.0447035 Hz instead
of 0.069849 Hz. Shifting the tested frequencies by half a long bin gives
a combined grid step of 0.0223517 Hz. It leaves the duration and intrinsic
resolving power unchanged. The aim is to reduce the power lost when
a tone falls between bins. Both methods keep the previous short and
long estimates. Neither uses a trained model to discard candidates.

We first tested the two adjacent half bins within each window around
each of the 81 rate maxima. A single modulated FFT per polarization
plus normalized, truncated Fourier coefficients of each chirp gave
the extra scores. We required the same best frequency and rate at
radii 128 and 512 and took the smaller score. We then evaluated all
5,308,416,000 shifted frequency-rate pairs per input on the GPU by adding
a linear phase to each chirp. We report these alternatives separately.

We used the [previously fixed cutoff](../controls/README.md#why-this-cutoff)
of 15.24290824, with the same unshifted window mean. Each additional
complete grid has an ideal Gaussian error allowance of 0.01. The two
strict grids together have a union bound of 0.02 per channel under
the model. The short flags, extra estimates within short flags and
real telescope interference are outside that bound.

### Recovery of planted lines

Each background received 4,096 injected lines in distinct windows, 1,024
at 0.03% of the polarization RMS. Entries give **all correct / weakest
correct**. Frequency must be within one short bin at both ends of the
14.32 s prefix. Each line counts once. The longer searches use 22.37 s
of data even for this endpoint test.

| Retained estimates and additions | Recorded background | Synthetic background |
| --- | ---: | ---: |
| Short only | 1,139 / 12 | 1,127 / 10 |
| Previous long strict plus refit | 1,745 / 20 | 1,703 / 19 |
| Previous plus complete shifted grid above cutoff | 1,877 / 22 | 1,905 / 19 |
| Also fit within original short flags | 1,892 / 26 | 1,913 / 19 |
| Selected neighbours instead of complete grid, with refit | 1,892 / 26 | 1,911 / 19 |

Relative to the previous long rule, the complete shifted grid with
refits added 147 and 210 localizations with no previous localization
lost. The weakest gains were 6 and 0. Descriptive 95% intervals in
percentage points were 1.44–6.25 and 1.42–9.74 overall, and 0.10–1.27
and 0–0 in the weakest group. We resampled the same 16 drift groups
in pairs 5,000 times, seed 17124232. A zero interval says every sampled
group had zero observed gain. The groups share their backgrounds and
the two full-rate trials have been studied before. An independent
observation remains necessary.

At both endpoints of the full 22.37 s interval within one long bin,
the complete grid with refits gave 1,883 / 25 and 1,906 / 18. The
previous long rule gave 1,711 / 19 and 1,623 / 14. Additional fits
within a flagged window create extra opportunities for chance matches.

On the two injection trials the complete method marked 2,068 and
2,019 windows. Counts outside injected windows stayed at 140 and 91.
The three noise records retained 159, 143 and 142 flags among 10,240
windows each, with zero new strict half-bin crossings. The third short
count comes from the earlier study. No false localization matched either
of the first two injection plans on the corresponding noise controls.
The unmodified observation retained its 234 flags. No origin is established.

### Why keep the full shifted reference?

On the observation the selected method missed one of the 20 shifted
threshold crossings, already inside an existing flag. Among the 19
shared crossings, six best fits differed. On the injection trials it
missed three and four shifted crossings. On this machine the selected
CPU calculation took 21.05 s on the observation and the complete shifted
GPU search took 11.90 s, each with a separate input check. These single
times include different algorithms and devices. Both are extra work
beyond the original unshifted bank and the faster 33-rate first pass.

The two full shifted GPU implementations agreed on 829,440 maxima,
positions and sums on the recorded channel. Direct double-precision
time sums at six selected winning positions, including near-threshold
cases, gave a maximum absolute score difference of 0.00572 or less
and no threshold disagreement. This spot check does not cover every bin.

### Independent seeds on the CPU

Eight fresh trials used seeds 17125300–17125307 and the earlier
[reduced-bandwidth design](../controls/README.md#independent-seeds-at-reduced-bandwidth).
Exact shifted FFT samples at the selected neighbours gave 236 / 4
correct out of 512 / 128 versus 218 / 2 under the previous long rule
and 169 / 2 for the short search. Each method flagged 9 of 512 control
windows. Only two extra weakest lines were recovered.

Among 165,886 evaluated positions, radius 128 changed two threshold
decisions and radius 512 changed none. Three and two best fits differed
from direct evaluation, respectively. Requiring agreement gave the
same aggregate recovery counts as the direct neighbour test. Neither
this agreement nor the finite controls guarantee equal recovery elsewhere.

## Reproduction

Use the repository root and the [original environment](../README.md#reproduction).
Create the verified input directories with the original acquisition
commands for a GPU replay. The aggregate check only requires Python.
The small synthetic comparison needs NumPy and a C++17 compiler.

```bash
q=science/accelerate/weak
c="$q/drift/compact"
h="$c/halfstep"
f=science/field-tests/2026-12-17
export PYTHONPATH="$h:$c/streamed:$c/longer:$c/tiled:$c:$q/drift:$q"
python "$f/halfstep/verify.py"
python -m unittest discover -s "$h"
tmp=$(mktemp -d)
python "$h/direct.py" "$tmp/fresh"
python "$h/fresh_counts.py" "$f" "$tmp/fresh" "$tmp/counts.json"
python "$f/halfstep/verify.py" "$tmp/counts.json"
```

With the validated first and extension directories in `$d`, use one GPU
job at a time. The portable speed replay checks every plane and uses the
grouped writer for both arms. Expect different timings from the reported
series, which used the original writers. The speed replay also requires
the [same Linux storage checks](../controls/README.md#reproduction).

```bash
python "$c/streamed/probe.py" "$d/first" "$tmp/probe.json"
python "$h/check_speed.py" "$d/first"
python "$h/reproduce.py" "$f" "$d/first" "$d/more"
```

The measurements came from the local component runs. The portable wrappers
combine these steps for independent replication. Different devices or
rounding modes can change nearly tied peaks. The daily search remains unchanged.
