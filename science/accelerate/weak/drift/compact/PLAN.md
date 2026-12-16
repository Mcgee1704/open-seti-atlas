# GPU reduction and complete review export, 16 December 2026

Primary endpoint is elapsed time from reading the first raw bytes to a
verified review export with the same two CSV files and per-window maxima.
Preserve the previous raw FFT and 17-plane timings as separate endpoints.
Retain the complete uncorrected 41,943,040-bin spectrum, all 17 complex
drift calculations, both polarizations, and every prior window. No archive
network traffic, no reused spectra in computing the results. Baseline
is drift/review.py running the checked 17-plane implementation. Original
input is the same pinned 80-block acquisition. Use the same CPU reference,
the independently archived zero plane and all input checks. Record time
from input through peak extraction separately from verification and writing.
Keep the original full 17-plane option. Reducing the return payload does
not constitute the original full-array speed target.

Test three variants in order. First, compute maxima, sums and all threshold
positions on the GPU. Next, combine input conversion with the first radix
16 stage and tile its writes. Last, fuse the final radix five with power
accumulation. Require the previous CSV checksums, exact peak values and
locations, all original zero power bins and all strict threshold indices.
If arithmetic near a cutoff is ambiguous, or the sparse buffer overflows,
replay using the full GPU return. Never release partial results. Exercise
ties, overflow, threshold proximity and changed data. Use the original
injected and noise datasets and one independent synthetic channel for
acceptance, including full-rate checks. Compare outputs before reporting
time. Select by median time of three interleaved full-input runs. Repeat
the original method twice around two fresh runs of the fastest passing
method in reverse order. Time I/O, digest, setup, computation, readback,
cross-checks and output consistently. Exclude external compiler, archival
preparation, and final independent audit from both. Record first setup
separately. No automatic daily promotion. Up to 20 minutes for this local
study, at most three device variants, no external charges or new raw inputs.

## Acceptance inputs

Use the original and confirmation injections and controls unchanged.
For the independent synthetic channel use seed 6102923 for noise, 6102924
for an independent injection design. Reapply the same 0.00030 to 0.00060
voltage fractions and the ordinary and cautious real-data thresholds from
the confirmation study. Use all 10,240 noise windows for negative counts
and both time boundaries within one bin on 4,096 injected windows. No
recalibration. Compare each new channel to an independent run of the
unchanged full matrix method. Check all window maxima, indices, and
threshold crossings for all six copies. Require identical zero powers on
the new channel as well. Run the existing evaluators on the new summaries.

## Supplemental first-read benchmark

The local voltage files reside on one rotating SATA disk. Bandwidth is
material for a first read. The previous timing allowed filesystem caching.
Test both the original full single spectrum and the 17-rate survey with
all 80 voltage files absent from the file page cache at start. Use
per-file POSIX_FADV_DONTNEED only for these clean inputs, with mincore
before the timed operation. Discard a run as a cold measurement if any
input page remains resident. Never flush the system cache. Log process
read bytes and block-device sector deltas. The hardware drive cache,
metadata and the small index may remain warm.

Before independent cold confirmation, compare the selected compact mode
against four past controls and two newly synthesized inputs. Run two
cold paired single transforms in reverse order. Then run one CPU survey,
a full GPU review and a compact review followed by the reverse order.
For the CPU time the full search through all-window statistics and CSV,
with the same independent review of candidate positions and decisions.
Record the transform alone separately. The CPU and GPU may have slightly
different numerical scores. Require exact agreement on all selected IDs
and frequencies. No multiplication of unrelated ratios. Stop after two
CPU banks, four GPU banks and four single transforms or 10 minutes for
the cold checks. Only the exact pinned local voltage files are eligible.

## Storage follow-up

Three uncached storage hypotheses use the unchanged single-spectrum
transform. Read the original 80 files using four workers, or read a
sequential temporary file with length-prefixed raw blocks, or the same
layout with Zstandard level 1 on each block. Preserve headers and check
each decoded block against the pinned acquisition, with a round-trip
test and a full power hash. Compare to the original single-file-at-a-time
reader. Record preparation including local reading and fsync separately.
Measure each twice in reverse order with empty input page cache before
each run. Exclude preparation from the read benchmark but include it
in any claim about converting an existing dataset. No external storage.
Limit to two temporary local copies and three minutes. This tests the
remaining storage bottleneck. It does not change the GPU variants.
