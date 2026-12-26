# Reproducing strip nine

The two analysis dates refer to parts of the same Green Bank observation. The primary search retained the previous threshold and the six pointings. The July beam check uses a different telescope, observing epoch and geometry.

```mermaid
flowchart TD
    A[6 Green Bank scans] --> B[Verify headers, hashes and window overlaps]
    B --> C[Fit 81 drift rates and 7 durations]
    C --> D{CPU reference agrees?}
    D -->|No| E[Repeat block with reference implementation]
    D -->|Yes| F[Keep every window maximum]
    E --> F
    F --> G[Compare target and reference pointings]
    G --> H[Combine 51 earlier and 13 new blocks]
    G --> I[Check recurrence, adjacent windows and recorder offsets]
    I --> J[Compare simultaneous ATA beams at 81 frequencies]
    J --> K[Report 6 pilot and 35 reserved visits separately]
```

## Input and analysis

[Green Bank archive](https://bldata.berkeley.edu/ATLAS/) · [Direct inputs](sources.json) · [Window hashes](samples.json) · [Previous inventory](../2026-12-23/inventory.json)
Scans 0045, 0047 and 0049 point at 3I/ATLAS. Scans 0046, 0048 and 0050 are offset references. Each array has 49 rows at 6.084537 s and 1,801 channels with signed spacing −2.793968 Hz. Only the inner 1,024 channels count toward the searched bandwidth. They anchor the track at scan midpoint. The intervals are disjoint across recorder blocks. Additional bins protect the fits near boundaries.

The form filter uses robustly standardized log power with the per-channel median removed. It accounts for frequency smearing within one integration. The search uses two phases per channel, slopes from −2 to +2 Hz/s in 0.05 Hz/s steps, durations of 2, 3, 4, 6, 8, 12 and 16 rows and all allowed start rows. A score above 5.359151704977687 triggers review. This is an empirical threshold. It does not give a probability of extraterrestrial origin. The [batch implementation](../../../accelerate/batch.py) compares normalized data with the CPU and checks a full original fit per scan per block. A worker mismatch requires the reference path. Input inconsistencies stop the section.

[Recurrence tests](recurrence.csv) hold the original duration and slope fixed while allowing different start times and a ±2-channel adjustment. One test fixes the event midpoint frequency, the other propagates drift across scans. [Adjacent slices](adjacent.csv) restore truncated searches where possible. Missing trials are unknown. [Lead ranking](leads.csv) first requires three available fixed OFF tests below threshold and fewer than two prominent OFF median lines. It then favours fixed-profile repeats and high scores. Local machine rankings cannot change this selection. The [receiver check](instrument.csv) uses the same relative position in other blocks. [Time contributions](contributions.csv) remove the largest contribution without refitting. This statistic has no separately calibrated threshold.


[Strip reconciliation](strip.py) checks for duplicate or missing scan and window identifiers, checks the threshold against each score and uses only disjoint blocks. Each of the 64 blocks contributes 32 windows to each scan. The differences use the same three target and three reference scans across the band. The central 95% interval uses 20,000 resamples of whole blocks with seed 20261226. It describes variation across this observation. It cannot measure day-to-day uncertainty. We count allocations at least as favorable as the actual labels under all 20 three-of-six assignments and eight within-pair swaps. Both controls have few independent label choices.

The primary pair search allows one channel in frequency and 0.1 Hz/s in drift. Midpoint and propagated tests may count the same pair twice. The search compared 1,589,205 pairs per mode involving the new section. The 81 alternative tolerance settings are exploratory. Each returned count includes older matches.

The [July 8 ATA archive](https://bldata.berkeley.edu/ATLAS/ATA_ATLAS/2025-07-08-04:52:40/) supplies two simultaneous beams per visit. Each test holds received frequency, drift and duration at the selected Green Bank fit, within the resolution of the ATA pipeline. The comparison uses 81 positions spaced 12 ATA channels apart, with the central position fixed before reading the reserved visits. A position counts when its best margin is among the four largest in that visit. We subtract the count with beam roles reversed. Ranks count all positions at least as high as the central score. A large difference confined to a single visit is weak evidence. [Frozen split](../2026-12-23/pilot-control.json) · [Analysis](heldout.py) · [Beam verification](check_ata.py)

## Reproduction

Use an isolated checkout of this report revision, Linux, the repository dependencies, NumPy, h5py, Matplotlib, a C++ compiler and the accelerator requirements. Run from the repository root. Check the original hashes first. The replay writes derived files in the checkout. The archive must supply the recorded input versions.

```bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE PYTHONPATH="$PWD"
d=science/discovery/followups
tag=2026-12-26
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
for s in rank pairs profile compare contributions adjacent instrument pulses labels stability replicas boundary compare_peaks strip; do
    python "$o/$s.py" "$w"
done
python "$o/independent.py" "$w" --pilot
python "$o/independent.py" "$w" --previous
python "$o/pilot_review.py" "$w"
python "$o/independent.py" "$w" --second
for s in check_ata heldout inventory plot; do
    python "$o/$s.py" "$w"
done
```

For a smaller audit without downloads, run `python "$o/strip.py"`, `python "$o/heldout.py"` and `python "$o/plot.py"` on the checked-in tables after setting the paths above. Rendering can vary by font and Matplotlib version. Numerical results and reported coverage are the comparison targets. The optional [classic filters](../../../accelerate/classic/DAILY.md), [weak-signal tests](../../../accelerate/weak/DAILY.md) and [research lab](../../../research/DAILY.md) are separate from the primary replay. Only aggregate outputs from those checks are public.

## Whole-strip recorder control

For each candidate, refit the profile at its original fine-frequency offset in all 64 recorder blocks and six scans. The 63 other blocks give 378 controls per candidate. The same six recordings supply all of them. These checks test a repeated recorder pattern, while intermittent interference remains possible. To replay from scratch, obtain the earlier blocks too. Use the same checkout and shell variables as above.

```bash
prior=$(mktemp -d)
python "$d/2026-12-23/replay.py" "$prior"
python "$o/recorder.py" "$w" "$prior"
```

[Recorder fits](recorder.csv) · [Summary](recorder.json)

The lab snapshot predates the second reserved comparison at 7154.952928 MHz. It describes 803 candidate and visit combinations. The additional 35 checks use the same visits as the 7160.853442 MHz test at a different frequency. Treat them as paired measurements within the July observation. They do not add a new observation date.
