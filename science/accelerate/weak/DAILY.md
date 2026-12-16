# Supplemental weak-line search

Run from the local project root. Keep the primary survey, both rankings,
the global pairs and the four-family scan intact. The two additions below
use different input products. Neither can veto an earlier result. Use one
GPU process at a time with the primary survey already saved. Run within
the existing daily limit. Never reset its deadline on restart.

Use the existing absolute deadline as a Unix timestamp in `deadline_epoch`
and set `reserve_s` to the remaining time reserved for saving, reporting
and publication. Recalculate the allowance before each command. A timeout,
missing OpenCL support or incomplete data leaves the affected item pending.
Record the section or channel and reason in the local daily log. Do not
substitute a previous day's results or claim unsearched coverage.

```bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE
weak=science/accelerate/weak
py=.venv/bin/python
run_weak_step() {
    local minimum=$1 maximum=$2 budget
    shift 2
    budget=$((${deadline_epoch:?} - $(date +%s) - ${reserve_s:?} - 5))
    if (( budget < minimum )); then echo 'Pending due to daily limit' >&2; return 75; fi
    if (( budget > maximum )); then budget=$maximum; fi
    timeout --kill-after=3s "${budget}s" "$py" "$@"
}
```

## blc26 power spectra

After each complete section of the same six scans (0045–0050), use its
checked manifest in `out` and matching local NPY slices in `section/c26`.
Resume any unfinished section before starting another. Use a distinct
section directory per manifest. The entry point validates the scan headers,
window geometry and individual hashes before accepting new measurements.

```bash
run_weak_step 120 180 "$weak/repeat_daily.py" "$out/samples.json" \
    "$section/c26" "$section/weak-repeat-v1"
```

The measured replay of 51 blocks took 64.63 seconds including the fixed
OFF diagnostics. Each row retains the original fit. Added refinements apply
only above the frozen exploratory threshold. Each GPU winner is rescored
on the CPU and each flag checked against stationary OFF channels. Keep
review.csv, off.json and complete.json together. The final directory appears
only on success. A restart reruns a partial section. A verified existing
result returns `reused=true` and adds no new coverage. A changed header,
checksum or list requires investigation. Do not carry the threshold over
to another observation.

## blc23 complex voltages

Use the persistent local state below once per day, independently of whether
new blc26 sections are available. Reserve time for one channel. The archived
basis consists of the 80 verified channel-zero blocks from scan 0013. If a
new installation lacks the basis, first follow [the acquisition steps](README.md)
within the same budget. Never supply integrated power data here.

```bash
run_weak_step 150 300 "$weak/drift/compact/daily_voltage.py" \
    work/weak20261216/voltage work/weak-survey-v1 --fetch
```

Channel 0 is an installation control. It must reproduce the archived
spectrum and both CSV hashes, and contributes zero new channels. The next
call starts channel 1. Each call advances at most one channel of the same
file through channel 63, retaining blocks 1–80. A completed queue returns
`exhausted`. Record the next observation as pending separate validation.
Do not reset this queue to create apparent new coverage.

The reader checks the channel-zero headers, packet sequence, file version,
exact archive ranges and lengths. It saves only fully received 2 MiB pieces
with a local hash bound to the range and version. A restart checks them and
resumes at the first missing piece. The download flag allows reads from the
pinned Berkeley archive only. Omit it for an offline replay. Allow about
320 MiB per additional completed channel for local voltage and power data,
plus working space. The end-to-end runtime includes verification of prior
outputs, which grows as the queue fills.

Variant 1 retains every window, every numerical threshold crossing and
the entire zero-drift power spectrum. Capacity or rounding ambiguity
triggers the full GPU return. For every new channel the daily run also
checks all reductions against a fresh full GPU calculation and the zero
plane against a CPU transform. Each channel uses its own 2,048 calibration
windows with the same cutoff rules. Other channels lack the independent
17-plane CPU reference available for the control. This validation time,
compilation, downloads and disk output are additional to the speed benchmark.

Keep channel directories local. Compare completed counts, input hashes
and both review lists before scientific use. A failed comparison stops the
supplement and leaves the channel pending. Inspect possible DC leakage
and terrestrial interference before interpreting flags. Do not infer sky
frequency, independent confirmation or a discovery from baseband peaks.

## Publication boundary

Report fresh coverage, controls, runtime, any fallbacks and incomplete
work separately for both streams. Publish only reviewed English source,
the scientific evaluation and aggregate measurements for these additions.
Never stage the working tree wholesale. Keep raw data, decoded samples,
spectra, individual fits, candidate lists, compiled libraries, model weights
and logs in local storage. Do not publish a replay as a new observation.
