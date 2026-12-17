# First pass on unchanged channel data, 17 December 2026

Use the original 80 blc23 scan 0013 files and their signed-byte samples,
the same two polarizations, all 33 rates and the unchanged threshold logic.
Freeze the earlier CPU denominator at 233.4343852 s, with separate times
for disk access, analysis and export. Keep the 17-rate task separate.
The primary comparison is against a fresh matched GPU run using mode 3.
No precomputed spectra or trained model can supply a result.

1. Screen sequential verified input, overlapped integrity checks, file
   extent ordering and bounded parallel reads. Use per-file clean eviction,
   mincore, process byte counts and partition sectors. Require every
   header and SHA-256, with a second hash on the assembled channel. Use
   three rotating trials per variant. Include sorting time and file opens.
   Never access devices directly or modify any source file.
2. Screen an explicitly rounded fused power step and a combined radix
   8 by 5 transform. Reject altered arithmetic. Compare complete
   zero spectra, maxima, sums, positions, every event and all decisions.
   Preserve the overflow and threshold guard replay. After agreement on
   the source, repeat on previously checked simulated and injected inputs.
   Use unmerged powers for full-plane verification of the chosen variant.
   Measure device setup, transfers and reduction as in the earlier tests.
3. Pick the fastest valid median and confirm in three reversed or
   alternating pairs against the previous GPU end-to-end pass. Retain
   all three CSV exports, the window archive, and the zero plane in
   memory. Check input digest within timing. Audit all result files
   before accepting any speed ratio. Report both successes and failures
   on finite controls. Do not change the daily job or archive.
