# Coherent drift search on a verified Green Bank voltage segment

Local supplement to the [power and voltage experiments](../README.md).
See the [trial plan](PROTOCOL.md) and [scientific evaluation](../README.md).
See [daily checks](../DAILY.md) for the additional search.

## Procedure

Use Bash from the project root, on the same local setup as the previous
experiment. The input is the exact previous 80-block acquisition of blc23
channel zero. The powers in the previous export directory provide a frozen
regression check only. No timing reuses computed spectra. A replay writes
a fresh sibling directory within work/weak20261216 so the relative check
paths work. CPU reference arrays require several GiB of available RAM.
Keep the runs sequential. No network access is needed.
Set bank=work/weak20261216/drift for a first replication. If using a
temporary output directory, pass it as the drift root to later stages.

```bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE
s=science/accelerate/weak/drift
py=.venv/bin/python
v=work/weak20261216/voltage
w=${bank:-$(mktemp -d work/weak20261216/drift-replay-XXXXXXXX)}
mkdir -p "$w"
printf '%s\n' "$w"
"$py" -m unittest discover -s "$s"
timeout 360 "$py" "$s/reference.py" "$v" "$w/cpu-a"
timeout 45 "$py" "$s/gpu.py" "$v" "$w" dev
timeout 125 "$py" "$s/gpu.py" "$v" "$w" first
timeout 30 "$py" "$s/gpu.py" "$v" "$w" single
timeout 210 "$py" "$s/experiment.py" "$v" "$w"
"$py" "$s/detection.py" "$w"
timeout 125 "$py" "$s/gpu.py" "$v" "$w" reverse
timeout 115 "$py" "$s/scheduled.py" "$v" "$w"
timeout 360 "$py" "$s/reference.py" "$v" "$w/cpu-b"
timeout 200 "$py" "$s/confirm.py" "$v" "$w"
timeout 85 "$py" "$s/review.py" "$v" "$w" "$w/review"
"$py" "$s/dc_check.py" "$v" "$w" > "$w/dc.json"
"$py" "$s/plot.py" "$w"
"$py" "$s/audit.py" "$v" "$w" > "$w/audit.json"
```

For the recorded campaign the short device development check occurred
during the first reference run. Their elapsed times may have been affected
by concurrent CPU usage. The reverse-order comparison ran separately.
The original reference script snapshot is archived under cpu-a/source.py.
The second reference follows import and formatting cleanup. Compare full
output hashes as well as all per-window results. Use the same commands with
`w=work/weak20261216/drift` for the final offline audit, or run review.py
with a new destination to recompute the full drift scan on the archived
data. Do not write to the existing results. The audit regenerates CSVs in
a temporary subdirectory. It checks recorded comparisons and recomputes
statistics, while the reference and GPU commands recompute the transforms.

## Interpreting the files

The FFT uses the two complex polarizations and the original time ordering.
Each step multiplies the integer baseband samples by exp(−iπku²), where
u is sample time relative to the midpoint divided by the full duration T,
and k is a signed even integer from −16 through 16. The reported rate is
k/T² in Hz/s. Frequencies are unshifted FFT indices. The signed offsets
wrap at the Nyquist boundary. They refer to the complex baseband.
The sky-frequency sign and receiver-center mapping need separate checks.

* reference.py independently computes phase in double precision, rounds
  the phasor to complex64 and sums the two power spectra into float64.
  Each result includes a full-array checksum, all positions above the
  numerical threshold, per-window peaks and the uncorrected window means.
* bank.cl fuses adjacent radix-four stages. The unmerged and fused GPU
  modes transfer the original input once and return every power from each
  drift. scheduled.py tests concurrent OpenCL initialization and file
  verification. This timing variant never releases unverified data.
* review.py checks the full zero plane against the archived export, checks
  threshold positions and maxima against the CPU, and compares the two
  priority decisions for every window. review/complete.json is written last.
  Ignore any incomplete export. review/crossings.csv includes every crossing
  above ten times the reference mean, starting with the original plane.
  This is a numerical comparison threshold. review/windows.csv preserves
  both frequency estimates and both selections, even if they refer to
  different peaks. review/all_windows.npz contains all 17 per-window maxima.
  The two union columns represent how to schedule follow-up. Neither is
  allowed to delete an original candidate.
* dc_check.py decomposes the single extra high-priority peak near DC by
  direct complex projection. The constant voltage term and the residual
  are coherent contributions, so their two powers need not sum to the
  observed power. This diagnostic leaves every list and threshold intact.
* detection.json and confirm/results.json describe simulated sources
  inserted in copies of the voltage stream. Score normalization uses the
  zero-plane mean per window. The independent null is synthetic. The
  stricter cutoff applies to the extra bank only. All controls, including
  those with additional flags, remain in the denominator.

Keep the segment, simulated data, original powers and candidate-level files
local. This benchmark only accepts the archived voltage index. New observations
need a separate integrity manifest, threshold calibration, drift validation
and a fresh CPU reference. In particular these 17 rates do not validate
a full ±50 Hz/s search. The primary survey remains separate.
