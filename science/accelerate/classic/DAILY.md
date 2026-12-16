# Additional blc26 checks in the daily search

Keep the primary survey, thresholds, pair checks and original ranking. Run
this supplement once per complete section after those outputs are safe.
Use local OpenCL on the GTX 1060. Do not start another GPU job concurrently.
A 51-block replay took about 219 seconds. Allow at least 6 seconds per new
block plus 30 seconds for setup and finalization. Reserve time for the main
report and publishing. Apply the remaining daily limit to the process.
With limited time, resume the same directory on the next run. Do not count
a partial pass as complete. Never discard an original result.

Use the project root with the local models. The section contains c26/ and
the scientific output folder contains the frozen samples.json. Use separate
working directories when inputs or the calculation change. Supply a positive
remaining budget in seconds after subtracting the publication reserve.

```bash
s=science/accelerate/classic
extra="$section/classic-v2"
export OPENBLAS_NUM_THREADS=1
test "${remaining:?}" -gt 20 &&
timeout --kill-after=3s "$((remaining - 15))s" .venv/bin/python "$s/run.py" \
    "$out/samples.json" "$section/c26" "$extra" --mode dense &&
timeout --kill-after=2s 10s .venv/bin/python "$s/model.py" "$out/samples.json" \
    "$extra" models/blc26-priority-v2.json "$extra/review.csv"
```

The scanner verifies the data hashes, all overlaps and completed per-block
files before reuse. The review CSV must be a new file. On a completed
replay compare a fresh list against the first one. Match the retained count
to the manifest. Never use a partial or mismatched list. Record failures
and missing edge coverage separately. Keep the primary results even if the
supplement is unavailable. Investigate input-integrity failures before
publishing affected measurements. Check time limits again before ranking.

The four families use additional filters on power spectra. Results are
exploratory. No new detection threshold is calibrated. Report coverage,
time and any checks on candidate recurrence. A rank cannot establish a
detection. Keep raw spectra, models and working outputs local.
