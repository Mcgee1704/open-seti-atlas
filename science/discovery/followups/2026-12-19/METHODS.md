# Reproduction guide · 19 December 2026

[Plan](protocol.md) · [Previous report revision](https://github.com/Mcgee1704/open-seti-atlas/commit/8be31714840e9384ccaaa31b8157fb54f255d9e7) · [Checksums](SHA256SUMS)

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

We use the two [previous fits](previous/selection.json) and [second selection](second/selection.json) at their GBT event midpoint frequencies and slopes. At the Allen Telescope Array (ATA) all 41 paired visits on July 8, 2025 sample both frequencies. The 82 comparisons share those visits. Each beam is scored at 81 positions, 12 channels apart. At each position we maximize the target score minus any positive simultaneous control score over allowed time intervals and channel adjustments. We also reverse the beams. Rank 1 means the anchor has the largest maximum. We assess stability by deleting one pair at a time and separately allowing a free slope. A five-bin power comparison tests for common variation. Equal received frequency months apart is a limited hypothesis because relative motion can shift a carrier.

For each position we count top-four ranks over visits and subtract the count with reversed beams. We split the sorted 41 visits into eight groups of sizes 6, 5, 5, 5, 5, 5, 5, 5. All 256 sign assignments preserve both frequencies, both beams and every offset in a group. [Exchange counts](exchange.json) compare each observed difference with the difference at that fixed position, the largest in the same grid and the largest in either grid. Beam symmetry is unverified. These counts describe sensitivity to the control choice.

The [slope check](stability.csv) keeps the time interval fixed and tests the whole interval and both parts, allowing shifts of up to two channels. For the primary slope we reconstruct the original half-bin phase relative to the integer part of the offset. The independent fixed-frequency refit rounds absolute bins, so the endpoint of the finite kernel can change at a half-bin boundary. The original grid score is authoritative. The orange guides on the waterfall are ±11 Hz from the fitted line. They are not error bounds. The [secondary fits](secondary-stability.json) use the same split on every target crossing that remains above the original threshold after removing its largest contribution. Selection on the whole interval favours agreement.

## Replay

Use a fresh checkout of this report's commit and an empty workspace. The commands below rewrite derived products. They require Linux, Python 3.12 or newer with the project dependencies, h5py, hdf5plugin, NumPy, Matplotlib, g++ and archive access. Use an OpenCL device if available. A CPU fallback may take longer. The local review models are optional for scientific reproduction. Historical timings and private review state are not regenerated.

```bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE PYTHONPATH="$PWD"
d=science/discovery/followups
tag=2026-12-19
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
python "$o/select_previous.py"
for f in previous second; do
    python "$o/independent.py" "$w" --"$f"
    python "$o/background.py" "$w" "$f"
    python "$o/robustness.py" "$w" "$f"
done
python "$o/independent.py" "$w" --pilot
for s in check_ata exchange stability replicas inventory; do python "$o/$s.py" "$w"; done
# Complete the cross-strip and companion diagnostics below before drawing the figures.
```

[Four signal families](../../../accelerate/classic/DAILY.md) · [Weak lines and voltage checks](../../../accelerate/weak/DAILY.md) · [Research pipeline](../../../research/DAILY.md)

These procedures use separate thresholds and controls. The 16 intermediate drift rates increase drift resolution only. They leave the native Fourier spacing unchanged. The reported counts include no new exposure from reprocessing. Interpretations and historical timings are separate from the machine-generated tables.

## Extending incomplete drift checks across strips

We examine [earlier incomplete trials and the current section](bridge.csv) after the primary search. For each partial or missing propagated fit, use the next window 1,024 bins in the direction of the predicted frequency. Check observation identifiers, archive version, frequency and timing headers, both input hashes and all 777 overlapping channels per row. Repeat the same forced fit using the neighbouring slice's normalization. The new score covers the whole available interval, including any trials that were already valid. Never add the old and new counts together. Missing results are unknown. This check does not alter the peak catalogue.

To repeat this step, supply each dated section's local directory of verified scan arrays from its published manifest. The two parts of the December 14 second strip can share a directory. Only the December 19 workspace is used for new search work.

```bash
python "$o/bridge.py" "$w" \
    "2026-12-14/next=$cache14" "2026-12-14/next/remainder=$cache14" \
    "2026-12-15=$cache15" "2026-12-15/fourth=$cache15fourth" \
    "2026-12-16=$cache16" "2026-12-17=$cache17" \
    "2026-12-18=$cache18" "2026-12-19=$w/c26"
```

## Does a slope chosen early transfer to later visits?

This diagnostic was added after inspecting the full ATA contrast and its sensitivity to slope. It is exploratory. For each of 81 frequency positions, separately in each beam direction, select the slope giving the highest contrast over the first 20 visits. Ties go to the lowest slope. Apply that slope to the final 21 visits without refitting it. Compare each position's largest contrast with the other 80 positions selected in the same way. The baseline uses the original GBT slope at all positions on exactly the same 21 visits. The secondary paired comparison uses the same slope for the other beam and counts visits with greater contrast. Maximum and median ranks use conservative ties. The two directions are dependent.

Reproduce the [first](previous/transfer.csv) and [second](second/transfer.csv) tables after the robustness step. No additional measurements are required.

```bash
for f in previous second; do python "$o/transfer.py" "$w" "$f"; done
```
Run `python "$o/plot_transfer.py"` to redraw the [chronological comparison](transfer.png) from the CSV tables.

## Exploring the two strongest free fits at 7181.737666 MHz

After the free maximum remained third on deleting the strongest visit, we reconstructed each visit's best contrast near the anchor over 81 slopes using both durations, all starts and five midpoint adjustments. We verified the free maxima for both beam roles against the earlier calculation. The second-best target visit suggested a slope close to the original. We then used a tolerance of 0.10 Hz/s around −1.95 Hz/s, clipped to the original grid. The four available slopes are −2.00, −1.95, −1.90 and −1.85 Hz/s. For each of 81 positions and each beam, we compared the best and second-best visits at the fixed slope, within the narrow range and on the full grid. Each position receives the same search. The slope restriction was chosen after viewing the results. The ranks are descriptive and have no confirmatory significance.

```bash
python "$o/visit_profiles.py" "$w"
python "$o/near_slope.py" "$w" previous
python "$o/plot_visits.py"
```

## Subthreshold companion diagnostic

The strongest raw crossing had a nearby weaker maximum in another visit. We therefore inspected all 15 visit pairs within every identical window across six strips, requiring exactly one score above the unchanged threshold. We applied the original event midpoint and slope tolerances (one bin and 0.10 Hz/s). This is separate from the primary catalogue. The two fixed profiles at 7272.406612 MHz use the same start-time search and ±2-bin adjustment as the recurrence analysis. The persistence check ranks the maximum of five adjacent native powers against equivalent five-channel groups spaced 12 bins apart, separately in each integration. We also take the median over time before selecting the largest of the five channels. These rankings precede median subtraction.

Run the following before the main plot command. The first step requires the archived event tables through December 19. The second requires only the December 19 arrays.

```bash
python "$o/near_repeats.py" "$w"
python "$o/visit_pair.py" "$w"
python "$o/plot.py"
```

## Six-visit pilot

For the new rising fit, select visits 1, 9, 17, 25, 33 and 41 in chronological order. The [pilot control](pilot-control.json) lists the 35 reserved visit identifiers. The exchange script tests all 64 ways to reverse the beams independently across the six visits, preserving all positions within each visit. For each assignment compare the target minus reversed top-four count to the observed difference, first at the anchor and then at the best of 81 positions. These are sensitivity checks. The beams may have different instrumental responses and a single date gives no estimate of between-date variance.
