# Reproduction guide · 20 December 2026

[Plan](protocol.md) · [Previous report revision](https://github.com/Mcgee1704/open-seti-atlas/commit/900a98de3c9a6ca2eaafa3daffc4454af3955dea) · [Checksums](SHA256SUMS)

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

### Second telescope and sensitivity tests

The [reserved comparison](previous/selection.json) uses the July 8, 2025 ATA sequence at the Green Bank event midpoint frequency and fixed slope. The [plan](protocol.md) excludes the pilot. Each beam is scored at 81 positions, 12 channels apart. At each position we maximize the target score minus any positive simultaneous control score over allowed time intervals and channel adjustments. We also reverse the beams. Rank 1 means the anchor has the largest maximum. We assess stability by deleting one pair at a time and separately allowing a free slope. A five-bin power comparison tests for common variation. Equal received frequency months apart is a limited hypothesis because relative motion can shift a carrier.

At each of the 81 positions, count visits where the position ranks among the four strongest. Subtract the count after reversing the two beams. Report the number of positions with a difference at least as large as the anchor, including ties. In a separate sensitivity check divide the 35 time-ordered visits into seven groups of five. All 128 sign assignments in the [exchange table](exchange.json) retain the frequency structure within each group. They are diagnostic because beam symmetry is unverified.

The [slope check](stability.csv) keeps the time interval fixed and tests the whole interval and both parts, allowing shifts of up to two channels. For the primary slope we reconstruct the original half-bin phase relative to the integer part of the offset. The independent fixed-frequency refit rounds absolute bins, so the endpoint of the finite kernel can change at a half-bin boundary. The original grid score is authoritative. The orange guides on the waterfall are ±11 Hz from the fitted line. They are not error bounds. The [secondary fits](secondary-stability.json) use the same split on every target crossing that remains above the original threshold after removing its largest contribution. Selection on the whole interval favours agreement.

## Replay

Use a fresh checkout of this report's commit and an empty workspace. The commands below rewrite derived products. They require Linux, Python 3.12 or newer with the project dependencies, h5py, hdf5plugin, NumPy, Matplotlib, g++ and archive access. Use an OpenCL device if available. A CPU fallback may take longer. The local review models are optional for scientific reproduction. Historical timings and private review state are not regenerated.

```bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE PYTHONPATH="$PWD"
d=science/discovery/followups
tag=2026-12-20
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
mkdir -p "$o/previous"
cp "$d/2026-12-19/selection.json" "$o/previous/"
for f in previous; do
    python "$o/independent.py" "$w" --"$f"
    python "$o/background.py" "$w" "$f"
    python "$o/robustness.py" "$w" "$f"
done
python "$o/independent.py" "$w" --pilot
python "$o/stability.py" "$w"
python "$o/long_fit.py"
python "$o/independent.py" "$w" --second --pilot
for s in check_ata exchange replicas inventory; do python "$o/$s.py" "$w"; done
# Complete the cross-strip diagnostics below before drawing the figures.
```

[Four signal families](../../../accelerate/classic/DAILY.md) · [Weak lines and voltage checks](../../../accelerate/weak/DAILY.md) · [Research pipeline](../../../research/DAILY.md)

These procedures use separate thresholds and controls. The 16 intermediate drift rates increase drift resolution only. They leave the native Fourier spacing unchanged. The reported counts include no new exposure from reprocessing. Interpretations and historical timings are separate from the machine-generated tables.

## Extending incomplete drift checks across strips

We examine [earlier incomplete trials and the current section](bridge.csv) after the primary search. For each partial or missing propagated fit, use the next window 1,024 bins in the direction of the predicted frequency. Check observation identifiers, archive version, frequency and timing headers, both input hashes and all 777 overlapping channels per row. Repeat the same forced fit using the neighbouring slice's normalization. The new score covers the whole available interval, including any trials that were already valid. Never add the old and new counts together. Missing results are unknown. This check does not alter the peak catalogue.

To repeat this step, supply each dated section's local directory of verified scan arrays from its published manifest. The two parts of the December 14 second strip can share a directory. Only the December 20 workspace is used for new search work.

```bash
python "$o/bridge.py" "$w" \
    "2026-12-14/next=$cache14" "2026-12-14/next/remainder=$cache14" \
    "2026-12-15=$cache15" "2026-12-15/fourth=$cache15fourth" \
    "2026-12-16=$cache16" "2026-12-17=$cache17" \
    "2026-12-18=$cache18" "2026-12-19=$cache19" "2026-12-20=$w/c26"
python "$o/persistence.py" "$w"
python "$o/plot.py"
```

## Exploratory median and temporal controls

The reserved ATA fits compare two and three integrations of 16.777216 s, with channel spacing 1.907349 Hz. Each visit gives the best margin over both durations for each position in each direction. Compute the difference of the two beam medians across time. Rank this difference across positions. Also take the median of within-visit differences and repeat the original statistic with each group omitted. The pilot is summarized separately.

For time shuffles, apply one common permutation to both beams and all frequency positions within each visit. Refit both durations, all starts, offsets and adjustments. Repeat with adjacent pairs of rows as units, retaining any odd last row as a singleton. The original order must reproduce every visit maximum within 1e-8. Both variants use seed 20261220 for 255 permutations. A permutation need not preserve natural receiver correlations. No nominal significance is assigned.

```bash
python "$o/median_check.py"
python "$o/time_order.py" "$w"
python "$o/time_order.py" "$w" --pairs
python "$o/plot_control.py"
```

## Repeated-line diagnostic

Run `python "$o/persistence.py" "$w"` before `plot.py`. Count distinct scan pairs separately from matches under two rules. At the first matching frequency compare the highest median power of five channels to 80 neighbouring groups spaced 12 bins apart. Repeat these rankings separately in each integration. Refit a stationary 12-row profile with the original start and ±2-bin search. This is a follow-up on the selected line and leaves the catalogue unchanged.

## Additional long fit and edge checks

As a separate exploratory selection, [long_fit.py](long_fit.py) takes the strongest eligible 16-row fit that survives deletion of the largest contribution and has the same preferred slope in both halves and the full interval. This is post-selection. The second pilot uses the same six visits at its own frequency. Neither pilot contributes to the reserved 35-visit comparison.

Run `python "$o/edge.py" "$w"` after the bridge command to obtain the two forced comparisons for recorder block 12, offset 231424, scans 0045 and 0046. The code checks all 777 overlap channels in every row. The [input hashes](edge-inputs.json) and [completed trials](edge.csv) supplement the frozen cross-strip table. They add no six-scan primary search coverage.

After both pilots run `python "$o/pilot_review.py"` to reproduce the [pilot checks and reserved scan identifiers](pilot-control.json). The six visits start with the first and continue every eighth visit. Each visit uses two durations bracketing the Green Bank fit length in ATA integrations, with a minimum of one integration. The strongest-visit removal drops the entire visit at all 81 positions.
