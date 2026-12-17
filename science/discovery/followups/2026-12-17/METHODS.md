# Reproduction guide · 17 December 2026

[Plan](protocol.md) · [Initial code revision](https://github.com/Mcgee1704/open-seti-atlas/commit/8c3e1bbaca0df19c8164ab28515fb0f81412c64a) · [Checksums](SHA256SUMS)

## From a measured slice to a follow-up

```mermaid
flowchart TD
    A[Six Green Bank scans] --> B{Complete block and matching headers?}
    B -->|No| C[Save missing scans and resume later]
    B -->|Yes| D[Verify 192 slice hashes]
    D --> E[Search 81 slopes and seven durations]
    E --> F{CPU agreement?}
    F -->|No| G[Recompute with original filter]
    G --> H[Keep every window maximum]
    F -->|Yes| H
    H --> I[Fixed profile and continuous drift tests]
    H --> J[Compare peaks across all dates of analysis]
    I --> K[Check OFF scans and recorder copies]
    J --> K
    K --> L[Check another telescope and observing epoch]
    H --> M[Separate exploratory filters and controls]
```

[Archive](https://bldata.berkeley.edu/ATLAS/) · [Direct inputs](sources.json) · [Slice hashes](samples.json) · [Per-scan coverage](coverage.json)

### Green Bank

Scans 0045, 0047 and 0049 point at 3I/ATLAS. Scans 0046, 0048 and 0050 are offset references. Each array has 49 rows at 6.084537 s and 1,801 channels with signed spacing −2.793968 Hz. Only the inner 1,024 channels count toward the searched bandwidth. They anchor the track at scan midpoint. The intervals are disjoint across recorder blocks. Additional bins protect the fits near boundaries.

The form filter uses robustly standardized log power with the per-channel median removed. It accounts for frequency smearing within one integration. The search uses two phases per channel, slopes from −2 to +2 Hz/s in 0.05 Hz/s steps, durations of 2, 3, 4, 6, 8, 12 and 16 rows and all allowed start rows. A score above 5.359151704977687 triggers review. This is an empirical threshold. It does not give a probability of extraterrestrial origin. The [batch implementation](../../../accelerate/batch.py) compares normalized data with the CPU and checks a full original fit per scan per block. A worker mismatch requires the reference path. Input inconsistencies stop the section.

[Recurrence tests](recurrence.csv) hold the original duration and slope fixed while allowing different start times and a ±2-channel adjustment. One test fixes the event midpoint frequency, the other propagates drift across scans. [Adjacent slices](adjacent.csv) restore truncated searches where possible. Missing trials are unknown. [Lead ranking](leads.csv) first requires three available fixed OFF tests below threshold and fewer than two prominent OFF median lines. It then favours fixed-profile repeats and high scores. Local machine rankings cannot change this selection. The [receiver check](instrument.csv) uses the same relative position in other blocks. [Time contributions](contributions.csv) remove the largest contribution without refitting. This statistic has no separately calibrated threshold.

The [catalogue](global-pairs.json) compares maxima above threshold between different scans at equal event midpoint frequency or after propagating the earlier drift. The tolerances are one channel and 0.10 Hz/s. One pair can satisfy both hypotheses. Closely spaced grid points are dependent. The 81 tolerance combinations in the audit are exploratory and include the nominal setting. Our one-row pulse check retains the [previous threshold](../2026-12-16/benchmark.json) for widths of one to five bins. One row cannot determine a drift direction.

The target-minus-reference rate uses three pointings per role. We resample whole recorder blocks 20,000 times and report the central 95% of the differences. This describes variation across sampled blocks at one epoch. The eight paired and 20 unrestricted label assignments include the observed arrangement. Frequency gaps, interference and selection of the maximum in every window limit generalization.

### Allen Telescope Array

We reuse the [December 16 target parameters](../2026-12-16/selection.json) and exclude the [six pilot pairs](../2026-12-16/ata-samples.json). The remaining July 8 pairs are disjoint from the pilot yet share its epoch. For each of 81 positions, we compare the target beam with the simultaneous reference, subtracting positive reference contributions at the same time and offset. We also reverse the beams. Lower ranks mean a stronger contrast. We test robustness by deleting each pair in turn and by allowing a free slope in a separate exploratory analysis. The background check compares simultaneous normalized power in five bins around each position. Equal received frequency months apart is a limited hypothesis because relative motion can shift a carrier.

## Replay

Use a fresh checkout of this report's commit and an empty workspace. The commands below rewrite derived products. They require Linux, Python 3.12 or newer with the project dependencies, h5py, hdf5plugin, NumPy, Matplotlib, g++ and archive access. Use an OpenCL device if available. A CPU fallback may take longer. The local review models are optional for scientific reproduction. Historical timings and private review state are not regenerated.

```bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE PYTHONPATH="$PWD"
d=science/discovery/followups
tag=2026-12-17
o="$d/$tag"
w=$(mktemp -d)
(cd "$o" && sha256sum -c SHA256SUMS)
python science/accelerate/daily.py install "$w"
python "$o/prepare.py" "$w" --headers
python "$o/replay.py" "$w"
python "$o/prepare.py" "$w" --replay
python science/accelerate/daily.py batch "$w" --section "$w" --manifest "$o/samples.json"
python "$o/reduce.py" "$w"
python science/accelerate/daily.py pairs "$w" --day "$tag" --root "$d"
cp "$w/global-pairs.json" "$o/"
python "$o/reduce.py" "$w" --repeat
for s in rank pairs profile compare contributions labels adjacent instrument pulses; do
    python "$o/$s.py" "$w"
done
python "$o/independent.py" "$w" --holdout
if test -f "$o/ata-summary.json"; then python "$o/independent.py" "$w" --pilot; fi
for s in check_ata background robustness replicas stability inventory; do python "$o/$s.py" "$w"; done
python "$o/tuning.py"
python "$o/beam_check.py"
python "$o/plot.py"
```

Additional procedures are described in [classic](../../../accelerate/classic/DAILY.md), [weak signals](../../../accelerate/weak/DAILY.md) and [the research pipeline](../../../research/DAILY.md). Keep all private inputs and outputs isolated. Repeating reductions of the same observations does not increase exposure.

## Exploratory check of repeated high ranks

After seeing the fixed-profile ranks, we counted the number of scans in which each frequency was among the four strongest of 81 tested positions, then subtracted the corresponding count after reversing the beams. We split the 35 held-out pairs chronologically into seven groups of five. Each of the 128 assignments preserves all five pairs in a group and swaps both beam roles together across all positions. The fixed-frequency comparison asks how many assignments produce at least the observed difference at the anchor. A second comparison asks how many do so anywhere in the grid. The pilot has six pairs and uses single-pair groups. The group size and statistic were chosen after inspection. Exchangeability of the beams and independence of the groups are unverified. These are sensitivity checks, not discovery probabilities.

## Receiver and grid checks

We repeated the recorder test for all four target fits still above the original threshold after removing their strongest time row. The [replica summary](replicas.json) reports the difference between the fixed-frequency refit and the original grid score. At 7266.649247 MHz the refit is lower by about 0.00046. The search uses a half-bin phase relative to an integer offset. The fixed-profile calculation instead reconstructs the track from its MHz midpoint and rounds absolute bins for the finite 15-tap kernel. At a half-bin boundary the end tap can differ. The direct original-grid reconstruction is the check of the primary score. The diagnostic refit neither replaces that score nor changes the crossing decision.

For the leading event the [stability check](stability.csv) keeps its time interval fixed and tests all 81 slopes on the full interval and its two halves. At each slope the original midpoint can move by up to two channels. Both halves refer to the same full-event midpoint. They were selected together. Agreement tests internal shape, not independent recurrence. The two orange traces on the waterfall are guides at ±11 Hz from the fitted line. They are not error bounds.

We applied the same midpoint and slope sensitivity check to every target fit that stayed above the original threshold after deleting its largest contribution. We used the original full intervals, split into equal halves, and kept all four summaries in [secondary stability](secondary-stability.json). This post-selection check measures shape only.
