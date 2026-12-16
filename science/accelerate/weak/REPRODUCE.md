# Local experiments with weak lines and raw voltages

Use the [experimental protocol](PROTOCOL.md) and the [scientific evaluation](README.md) together.
The scripts operate on two separate data products. The blc26 study uses an
archived set of six power scans. The blc23 study uses a bounded segment of
a public GUPPI RAW channel. A frequency match between the two experiments
would have no physical significance.

## Reproduce the local run

Run from the project root using Bash. The recorded machine had an i7-6700K,
32 GB RAM, a GTX 1060 with 6 GB, NVIDIA driver series 580, OpenCL 1.2 kernels,
GCC 16.2.1, Python 3.14.10 and NumPy 2.5.5. The build looks for CL headers
in the system include paths and /opt/cuda/include and links libOpenCL.
Use one process per GPU experiment. The scripts use the first GPU and compile
their shared libraries in the output tree. Allow extra time for compilation.
Use a fresh destination every time. Keep all working files local.
For a first full replication set study=work/weak20261216 before the block
below. With the temporary default use the printed directory as the base
of all later commands instead. The voltage-only steps through spectrum.py
can run without the blc26 cache. To run the daily installation control
alone, only raw_channel.py and the [daily instructions](DAILY.md) are needed.

The local baseline requires the exact samples.json, NPY cache and archived
C26 block JSON, the previously verified batch.so, reference.so and
accelerator.json, the original dense 51-block survey and both complete
ranking CSVs. See [the accelerator notes](../README.md) and the
[classic survey](../classic/README.md). Never substitute a different
observation into the recorded threshold or timing comparisons.

```bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE
s=science/accelerate/weak
py=.venv/bin/python
m=science/discovery/followups/2026-12-16/samples.json
a=work/search-20261216
c="$a/c26"
p=work/daily-full/published
mkdir -p work
w=${study:-$(mktemp -d work/weak-replay-XXXXXXXX)}
mkdir -p "$w"
printf '%s\n' "$w"
"$py" -m unittest discover -s "$s"

# Use the original local voltage files if present. Otherwise fetch one
# channel from Berkeley via validated byte ranges, about 161 MiB total.
if test -f "$w/voltage/index.json"; then
    echo "Using the existing voltage index"
elif test -f work/weak20261216/voltage/index.json; then
    ln -s "$PWD/work/weak20261216/voltage" "$w/voltage"
else
    "$py" "$s/raw_channel.py" "$w/voltage"
fi
"$py" "$s/voltage.py" "$w/voltage" "$w/frequency"
"$py" "$s/fft_bench.py" "$w/voltage" "$w/fft"
"$py" "$s/overlap.py" "$w/voltage" "$w/fft"
"$py" "$s/spectrum.py" "$w/voltage" "$w/export" --verify

"$py" "$s/pilot.py" "$m" "$c" "$w/pilot"
"$py" "$s/pilot.py" "$m" "$c" "$w/repeat" --repeat
"$py" "$s/primary.py" "$m" "$c" "$w/repeat" "$p" "$w/primary-controls.json" --controls
"$py" "$s/refine.py" trial "$m" "$c" "$w/repeat" "$w/precision.json"
"$py" "$s/refine.py" scan "$m" "$c" "$w/repeat" "$w/review.csv" > "$w/review.json"
"$py" "$s/recheck.py" "$m" "$c" "$w/review.csv" "$w/recheck.json"
"$py" "$s/plot.py" "$w"

for part in primary-check replica; do
    dest="$w/$part"
    mkdir "$dest"
    ln -s "$PWD/$c" "$dest/c26"
    log="$dest"
    if test "$part" = primary-check; then log="$w"; fi
    "$py" "$s/../daily.py" batch "$p" --section "$dest" --manifest "$m" \
        --blocks 48 49 50 51 > "$log/gpu.json"
    "$py" "$s/../single/reference.py" "$p/reference.so" "$dest" \
        --source "$a" --blocks 48 49 50 51 > "$log/cpu.log"
    for b in 48 49 50 51; do cmp "$a/C26-$b.json" "$dest/C26-$b.json"; done
done
"$py" "$s/refine.py" scan "$m" "$c" "$w/repeat" "$w/replica/review.csv" > "$w/replica/review.json"
cmp "$w/review.csv" "$w/replica/review.csv"

for mode in original centered balanced; do
    "$py" "$s/dense.py" "$m" "$c" work/classic/survey "$w/dense" "$mode" --blocks 13
done
for mode in original balanced balanced original; do
    "$py" "$s/dense.py" "$m" "$c" work/classic/survey "$w/dense" "$mode" --blocks 48 49 50 51
done
"$py" "$s/dense.py" "$m" "$c" work/classic/survey "$w/dense" balanced --blocks {13..63}
"$py" "$s/verify.py" "$w" "$m" "$a" work/daily-full/fit/priority.csv work/classic/review.csv
```

For a read-only check on the completed campaign run the final command with
`w=work/weak20261216` and the same project variables. The check recomputes
the recovery statistics from frozen scores, verifies the two CSV passes,
the archived primary results, voltage inputs and saved power array. It
also inspects the recorded dense comparisons and FFT checks. It does not
recompute the full GPU experiments. The stored spectrum uses unshifted
baseband bins. Read spectrum.json for units, sampling frequency and checksum.
The optional --verify runs an entire CPU transform and replaces the GPU
output with the reference if the numerical comparison fails. Without it
only input integrity and finite output are checked. Do not equate that
mode with an independently verified result.

## Use and limits

Keep the primary and four-family searches, lists and thresholds intact.
The [daily procedure](DAILY.md) runs separate exploratory checks.
The repeat detector needs persistent narrow lines in all three target scans.
Transient signals still require the other searches. Existing scores and the
added estimates must remain available side by side. A complete repeat CSV
requires the same 512 original pilot fits, all input hashes and all window
IDs. The first invalid development output is isolated under rejected/ and
is never an input. On mismatch, preserve the original outputs and diagnose
the affected comparison in a new directory. No candidate can be vetoed on
the basis of this score.

Before extending to a new observation, freeze a new manifest, thresholds
and controls. Check the combined lists before and after independent
interference vetting. Compare the candidate coordinates as well as window
IDs. Include short, intermittent, rapidly drifting and off-grid tones.
Revalidate CPU and GPU agreement for the actual decision rule, including
threshold ties. Test an independent observing day before changing the primary search.
The initial single-transform benchmark excludes acquisition, file output, CPU cross-check
and a drift search. Compare equal time spans, output bins and input checks.
Never multiply the acceleration ratios of different tasks.
