# A lossless input test for the 33-rate task

The reference is the checked 80 blocks of blc23, scan 0013, channel 0.
Keep the existing 233.4343852 s CPU reference and 233.4343852 ms target.
Budget 600,000,000 bytes/s on a single SATA link before protocol overhead.
The target includes all downstream work. Measure what remains even with
zero time assigned to decoding, transforms and export. Do not infer a
general lower bound on data compression from empirical byte histograms.

An initial look at block 1 suggested weak lag correlations, with a marginal
byte entropy near 7.18 bits. Fit four separate causal linear predictors
with eight past values per component on blocks 1 to 8. Freeze coefficients
as integers with 12 fractional bits before examining blocks 9 to 80.
Predict independently within each block. Copy the first eight samples and
use modular 8-bit residuals thereafter. A wrong prediction cannot discard
a value. Every header, quantized complex component and block must round
trip exactly. Reject any malformed length, trailing frame, reordered record,
header or hash discrepancy. Store parameters only in the local test pack.

Compare three new single-file representations with identical framing and
the original headers. Use verbatim bytes, independent Zstandard level-1
frames, and the predictor followed by the same compressor. Keep the
original input unchanged. Report the 72 unseen blocks separately and
the entire archive including model and framing. Report preparation apart
from first analysis. Compare actual file sizes and zero-order empirical
entropy of each stream with and without prediction. This tests a specific
model on one recording. The contiguous holdout is not an independent sky.

Screen three cold checked reads per representation with rotated order.
Use bounded decoding, a validated manifest and the reference SHA-256 of
the assembled channel. Compare the fastest valid median to the existing
extent-ordered original reader in six fresh alternating pairs. Require
all file pages nonresident at start and sufficient process and partition
byte counters. Do not clear any global caches. Include decoding, opening,
integrity checks and chronological reconstruction. Record read statistics,
failed trials and concurrent load. No GPU or end-to-end speed claim from
the read times. Keep all raw, transformed and per-block data local.
