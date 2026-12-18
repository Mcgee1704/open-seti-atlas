# An independent streaming CPU pass on the original raw input

Run all 33 rates on the original, uncached 80 files using the physical
read scheduler, a single low-priority thread for the two polarizations
and the grouped exporter. Retain the complete zero spectrum, every
17-plane event and all 33 sets of window maxima and locations. For one
plane at a time use in-place single precision FFTW and a double precision
phase recurrence reset every 4096 samples. Count first read, checking,
planning, computation, reduction and writing, excluding compilation,
post-run comparison and durable sync. Use the existing CPU reference and
the earlier GPU median separately. This trial runs alongside other work.

Reject replacement if any crossing, flag, priority, selected location,
rank or calibrated decision differs. Report every intermediate location
disagreement, including those outside the flagged list. Test the recurrence
and normalization on deterministic small integer signals against a direct
double precision transform before using the full bank. This measures a
CPU option for occupied GPUs. Report a slower run as such. Never combine
isolated speed factors or make this a fallback without new validation.
