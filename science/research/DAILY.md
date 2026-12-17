# Daily operation

Run the auxiliary pipeline **after** all primary results and routine controls have been saved. Use the existing absolute deadline and keep the reporting reserve. It reads completed blc26 sections for GBT scans 0045 through 0050 and their paired ATA checks. The host needs Linux, Python 3.12 or newer and NumPy as pinned in the project requirements. No extra download, GPU allocation or network service is required.

From the project root, let `d` point to the working copy of the dated follow-up archive, `out` to a completed section inside it and `section/c26` to its local read-only NumPy files. Pass all new complete sections in one invocation by repeating the two arguments after each `--add`. On days with no new section omit all `--add` options to retry pending work. If only ATA inputs changed, submit the latest matching complete section again. Use the same state directory across days.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python science/research/daily.py \
  --followups "$d" --state work/research-lab/state \
  --deadline-epoch "$deadline_epoch" --reserve-s "$reserve_s" \
  --add "$out" "$section/c26"
```

The driver queues work before checking remaining time, lowers the CPU priority, limits numerical libraries to one thread and caps the entire auxiliary batch at seven minutes. An elapsed deadline, unavailable data or failed check leaves the affected ticket pending. Exit code 75 means incomplete work. Keep the matching cache and inspect errors before retrying. Never extend the primary run, modify a primary threshold, treat a retry as new coverage or substitute the experiment for the primary search.

The driver verifies SHA-256 digests for every measured array on first processing, checks archive checksums where supplied and reads each complete group of six. Older sections without an archive checksum require trusted source files. A previously verified snapshot can be reused by its source manifest, event digests and engine version without rereading the raw cache. Each run compares the primary flags by identifier and checks that every previously archived row remains present. Input changes during a run, missing controls and conflicting repeat reductions block promotion. New geometries require a reviewed extension. A section with too few disjoint blocks retains its local pattern scores without a calibrated trial or a generated template.

## Local and public boundaries

The private directory contains pending jobs, cumulative SQLite snapshots, model parameters, individual scores, injected-case statistics and runtime logs. The `CURRENT` pointer changes only after verification and rendering. Leave all snapshots and raw caches outside version control. The historical counts are cumulative. The injection trial and auxiliary counts in a report describe the specific section processed. A rerun with identical inputs adds no coverage.

Each successful job prints an absolute local snapshot directory and a separate public directory. For the most recent complete section, verify the input date, aggregate totals, primary retention, control counts and English labels. Review only the three generated files named `index.html`, `preview.svg` and `summary.json` for publication under `science/research/public/`. Keep previous releases in Git. Never copy a complete state directory or a log. Publish only verified aggregate outputs and reviewed English source changes. The worker itself has no Git or network operations.

## Offline checks

```bash
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m unittest discover -s science/research
```

For an end-to-end check, run the daily command twice on one complete section, compare aggregate digests and inspect the local flag comparison. A second call without new or pending jobs should return immediately. Test the exported HTML in a browser and select each telescope, both roles and Reset. Compare the table with the JSON data.
