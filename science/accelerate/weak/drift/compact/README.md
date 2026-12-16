# GPU review of coherent drift spectra

Read the [study design](PLAN.md) and [scientific evaluation](../../README.md).
This experimental path runs all 17 coherent voltage transforms in the
[drift study](../README.md) and returns an unabridged zero-drift power
spectrum. On the other 16 planes it returns every window maximum and its
position, every crossing of the numerical comparison threshold and the
window sums needed for the cutoff. See [the daily procedure](../../DAILY.md)
for continuing to other channels. Use the existing full path for all
individual off-zero power values. The original speed target is unchanged.

## Run a verified export

Use Bash in the project root and the same machine and local artifacts as
the parent experiment. It requires the checked archive index, the 80 local
channel files, the previous spectrum and CPU reference, and the original
two review lists. Only the local reference comparison reads those earlier
results. Spectrum computation always starts from the original voltages.
Build with g++ and OpenCL headers. Use a fresh destination and run a single
process per GPU. The working folder contains the shared library.

```bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE
c=science/accelerate/weak/drift/compact
py=.venv/bin/python
w=work/weak20261216/drift
v=work/weak20261216/voltage
dest=$(mktemp -d "$w/single-export-XXXXXXXX")
"$py" "$c/preflight.py" "$v" "$dest"
"$py" "$c/search.py" "$v" "$w" "$dest/checked" --variant 1
```

The measured winner is variant 1. Variant 0 keeps the previous input and
FFT staging. Variant 2 was rejected on a short segment due to numerical
differences in the first cutoff. It is not a search CLI option. Examine
preflight.json before use on a changed device. A valid export has a final
complete.json. The two CSVs must exactly match their archived checksums.
A mismatch stops the export. Never substitute a partial directory for the
previous results. The zero-drift powers are returned in RAM and checked
against the previous full spectrum. They are not written twice.

The device computes the maximum and sum of every non-overlapping 4,096-bin
window. The earlier bin wins a tie. The sums use double precision. For
positive terms in double precision, the conservative sequential relative
rounding bound per 41,943,040-element sum is approximately 4.66e−9. A
guard of 2e−8 on both sides of the comparison threshold plus outward
float rounding covers differences between the summation orders. An
ambiguous bin or more than 8,192 crossings on any one plane triggers
a full replay. No entry is truncated. Each crossing list is sorted before
comparison. Nonfinite values and hash mismatches stop processing. The
drift calculation still uses float arithmetic. The guard protects the
reduction step, not every possible CPU versus GPU FFT discrepancy. The
CPU reference and unmatched-window checks remain mandatory in this replay.

## Reproduce the comparison

Use the shell setup above. Each run writes an independent tree.
Set comparison="$w/compact" for the first replication of the aggregate report.
On this machine the original input data are on one SATA disk.
The additional cold-read tests are Linux specific. They use read-only
file descriptors and advise the kernel to release clean pages for the
80 named inputs and temporary test files only. No global cache operation
is performed. Every run checks residency, logged process read bytes and
partition sector counters. Firmware cache and unrelated partition I/O
are outside this control. The storage comparison needs Python 3.14 with
compression.zstd and under 400 MiB of temporary local storage. Its two
temporary files are removed by the context manager.

```bash
z=${comparison:-$(mktemp -d "$w/compact-replay-XXXXXXXX")}
mkdir -p "$z"
"$py" -m unittest discover -s "$c"
timeout 55 "$py" "$c/preflight.py" "$v" "$z"
timeout 205 "$py" "$c/bench.py" "$v" "$w" "$z"
timeout 330 "$py" "$c/accept.py" "$v" "$w" "$z"
timeout 595 "$py" "$c/first_read.py" "$v" "$w" "$z"
timeout 180 "$py" "$c/storage.py" "$v" "$w" "$z"
"$py" "$c/audit.py" "$w" "$z" > "$z/audit.json"
"$py" "$c/plot.py" "$z"
```

For the recorded data run the audit with `z=work/weak20261216/drift/compact`.
The audit rereads the trial ledger, code hashes, CSVs and saved numerical
summaries. It compares all crossing indices, peak values, coordinates and
review decisions, and recomputes the original and new synthetic evaluations.
This is separate from replaying the GPU transformations. The audit checks
the measured 6.0 Gbps link before deriving the ideal read limit. On other
hardware establish a new storage bound. No implicit deployment or publication.

The recorded benchmark's selection file pins the six original device
and benchmark source files. The later acceptance, storage and reporting
scripts are outside that initial manifest. The first launch of the
acceptance script stopped during Python imports. The parent module path
was fixed before running the six comparisons. No measurement from the
failed launch entered the report.
