# Reproduction guide · 23 December 2026

[Plan](protocol.md) · [Previous report revision](https://github.com/Mcgee1704/open-seti-atlas/commit/812c741d88ad96f41850a8fcff9d27c55182c02a) · [Checksums](SHA256SUMS)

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

For a new selected track, use the July 8 ATA session, visits 1, 9, 17, 25, 33 and 41. Compare the same received frequency at fixed slope with a simultaneous offset beam. Maximize the target score minus any positive comparison score at the same time and channel adjustment. Repeat with beam labels reversed. Search 81 positions 12 channels apart. At each position allow ±2 channels, all start times and the two ATA durations bracketing the original interval. Rank 1 means the anchor has the highest maximum. The held-out test is defined in [pilot-control.json](pilot-control.json).

The [slope check](stability.csv) keeps the time interval fixed and tests the whole interval and both parts, allowing shifts of up to two channels. For the primary slope we reconstruct the original half-bin phase relative to the integer part of the offset. The independent fixed-frequency refit rounds absolute bins, so the endpoint of the finite kernel can change at a half-bin boundary. The original grid score is authoritative. The orange guides on the waterfall are ±11 Hz from the fitted line. They are not error bounds. The [secondary fits](secondary-stability.json) use the same split on every target crossing that remains above the original threshold after removing its largest contribution. Selection on the whole interval favours agreement.

## Replay

Use a fresh checkout of this report's commit and an empty workspace. The commands below rewrite derived products. They require Linux, Python 3.12 or newer with the project dependencies, h5py, hdf5plugin, NumPy, Matplotlib, g++ and archive access. Use an OpenCL device if available. A CPU fallback may take longer. The local review models are optional for scientific reproduction. Historical timings and private review state are not regenerated.

```bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE PYTHONPATH="$PWD"
d=science/discovery/followups
tag=2026-12-23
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
python "$o/independent.py" "$w" --pilot
for s in check_ata pilot_review stability boundary replicas inventory tunings; do
    python "$o/$s.py" "$w"
done
# Complete the cross-strip diagnostics below before drawing the figures.
```

[Four signal families](../../../accelerate/classic/DAILY.md) · [Weak lines and voltage checks](../../../accelerate/weak/DAILY.md) · [Research pipeline](../../../research/DAILY.md)

These procedures use separate thresholds and controls. The 16 intermediate drift rates increase drift resolution only. They leave the native Fourier spacing unchanged. The reported counts include no new exposure from reprocessing. Interpretations and historical timings are separate from the machine-generated tables.

## Extending incomplete drift checks across strips

We examine [earlier incomplete trials and the current section](bridge.csv) after the primary search. For each partial or missing propagated fit, use the next window 1,024 bins in the direction of the predicted frequency. Check observation identifiers, archive version, frequency and timing headers, both input hashes and all 777 overlapping channels per row. Repeat the same forced fit using the neighbouring slice's normalization. The new score covers the whole available interval, including any trials that were already valid. Never add the old and new counts together. Missing results are unknown. This check does not alter the peak catalogue.

To repeat this step, supply each dated section's local directory of verified scan arrays from its published manifest. The two parts of the December 14 second strip can share a directory. Use the December 22 cache including its edge and prediction folders. Rebuild previous beam inputs from the cited reports in their corresponding workspaces.

```bash
set -- \
    "2026-12-14/next=$cache14" "2026-12-14/next/remainder=$cache14" \
    "2026-12-15=$cache15" "2026-12-15/fourth=$cache15fourth" \
    "2026-12-16=$cache16" "2026-12-17=$cache17" \
    "2026-12-18=$cache18" "2026-12-19=$cache19" "2026-12-20=$cache20" "2026-12-21=$cache21" "2026-12-22=$work22/c26" "2026-12-22/edge=$work22/edge" "2026-12-23=$w/c26"
python "$o/bridge.py" "$w" "$@"
python "$o/overlap.py" "$w" "$work22"
python "$o/retune.py" "$w" "$work22/prediction"
python "$o/timing.py" "$w" "$work22/ata"
python "$o/grid.py" "$w" "$work20/ata"
python "$o/line_pairs.py"
python "$o/contrast.py" "$w"
python "$o/compare_peaks.py"
python "$o/synchrony.py" "$w" "$work22"
python "$o/plot.py"
```

## Recorder coordinates and earlier comparisons

Use the [frozen offsets](protocol.md) at the same recorder position for every scan, independently of sky frequency. Take the median log power over integrations at each channel, then the maximum within ±8 channels. Compare with 40 maxima centered every 18 bins, twenty on each side. Rank counts ties against the anchor. Contrast is the difference from the median control maximum multiplied by 10/ln(10), in dB. A flag requires a top-two rank in at least two of three reference visits. [Headers and sources](retune-inputs.json) · [Earlier C-band inputs](../2026-12-22/prediction-inputs.json)

The ATA sensitivity checks reuse two existing 35-visit comparisons. For [7181 MHz](grid.py) use the previously fitted slope with two and three integrations. Recompute the contrast between the median maximum in each beam direction, under all 128 reversals of seven consecutive five-visit groups. Compare the original anchor with the whole grid and with a fixed-channel version. For [7131 MHz](timing.py), refit the four- and five-integration maxima, excluding each five-integration start individually. Apply every exclusion to both beam directions and all positions. The broader exclusion removes any window sharing a row with rows 9–13. None of these controls modifies the primary event tables.

## Reproducing partial coverage

The [acquisition snapshot](coverage.json) records files present at the cutoff. The replay downloads exactly the scored blocks. Recompute the header comparison and SHA-256 checks before using any partial cache. The [overlap table](overlap.json) records intersections with the earlier targeted slices, including their margins. These windows retain their original survey scores.

## Counting distinct comparisons

Run `python "$o/line_pairs.py"` after the global pair search. For each match involving the new section, group the two hypotheses by the same ordered pair of source files, windows and scans. Report both frequencies relative to the nearest [previously predicted line](../2026-12-22/prediction.csv) to the first peak. The offsets are descriptive. No cut on distance is applied. These measurements overlap the previous targeted checks.

Run `python "$o/compare_peaks.py"` after contributions.py. Count the target and comparison crossings at least as strong as the selected event on each scale separately. Repeat within its duration. Dropping the strongest time row retains the original normalization. This is a sensitivity check on already selected crossings. It gives no calibrated significance.

## Comparing fluctuations across the four predictions

Before plotting, run `python "$o/synchrony.py" "$w" "$work22"`, where the previous workspace contains the four verified [prediction slices](../2026-12-22/prediction-inputs.json) per scan in its prediction directory. Lines 1–4 follow increasing recorder offsets. For each of 41 common shifts from −360 to +360 channels in steps of 18, average the five central power bins, convert to decibels and subtract the median across shifts for that line and time. For each shift take the median of the six pairwise Pearson correlations over 49 time rows. Repeat after excluding the three rows with the highest mean excess across the four lines at that shift. Rank ties against zero shift. This post hoc diagnostic uses shared baselines and does not estimate a false-alarm probability. The peak row indices in the JSON file refer to the separate single-row filter.

The same script reads the retuning files produced by retune.py and repeats the fluctuation check for 18 additional scans. The time series contains all 24 scans. Only the six C-band scans have separate single-row peak indices.

## Sensitivity of the direction test

[Reproduce the two exploratory subsets](contrast.py) from all six scan scores for each anchor. First verify the full [label comparison](labels.json). For each assignment and target anchor, take the lower of the source score and the best other target score at the same profile. Subtract the largest reference score, floored at zero. Compare the maximum of this difference for the real assignment to all assignments, repeating the maximization each time. The block exclusion and the drift restriction are separate, post hoc diagnostics. Keep the primary results unchanged.
