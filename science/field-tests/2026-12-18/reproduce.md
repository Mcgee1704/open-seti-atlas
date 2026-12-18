# Reproduce the comparisons

[Study](README.md) · [Storage](storage.md) · [Data sources and skills](../../../RESEARCH-CREDITS.md)

Run from the repository root. The aggregate checks require Python and
NumPy. We used Python 3.14 and NumPy 2.5.5. The second command also
recomputes the earlier catalogue comparisons.

```bash
r=science/field-tests/2026-12-18
f=science/field-tests/2026-12-17
python "$r/verify.py"
python "$r/math/verify_math.py"
(cd "$r" && sha256sum --check SHA256SUMS)
```

The previous half-bin verifier checked the seed list and stored summaries.
A temporary test changed one band's numerator from 34 to 65 out of 64
and the earlier verifier still passed. We added an independent check of
each band's denominator and reconstructed all totals from the original
eight trials. The valid totals agreed. Given the earlier
[replay file](../2026-12-17/halfstep/README.md#reproduction), run
`python "$r/check_groups.py" "$tmp/counts.json"` in addition to that
study's checks. The new verifier rejects the altered example.

## Synthetic checks

Use a C++17 compiler and single-precision FFTW with its development
headers. Storage tests also require Python 3.14 with compression.zstd.
The simulations use one CPU thread. Start with an empty local output
directory. The band replay can take many minutes.

```bash
q=science/accelerate/weak
c="$q/drift/compact"
j="$c/double_duration"
p="$c/packed"
x="$c/longer"
export OPENBLAS_NUM_THREADS=1
export PYTHONPATH="$j:$p:$c/halfstep:$c/streamed:$x:$c/tiled:$c:$q/drift:$q"
d=$(mktemp -d)
python -m unittest discover -s "$j"
python -m unittest discover -s "$p"
python "$j/blind250.py" "$f" "$d/blind"
```

Compare `$d/blind/complete.json` with [the published counts](blind.json).
The checks use synthetic tones and a known Gaussian noise process.
No learned weights are required.

## Public observation replay

Use the [original equipment and runtime notes](../2026-12-17/README.md#reproduction).
These commands download the selected channel from public files. They
require several hundred MB of local space, HTTPS access and byte range
support. Only the final command needs the earlier OpenCL environment.
The first two folders can be reused if they pass all manifest checks.

```bash
python "$q/raw_channel.py" "$d/first"
python "$x/acquire.py" "$d/first" "$d/more"
python "$j/acquire_tail.py" "$d/more" "$d/tail"
python "$j/pairs250.py" "$d/first" "$d/more" "$d/tail" "$r" "$d/pair.json"
python "$j/replay250.py" "$d/first" "$d/more" "$d/tail" "$f" "$r"
```

The published results used the previously checked short and long banks
and computed the 250-block stage on CPU. The portable wrapper recomputes
the initial banks from scratch, including the third control. Recompiling
on another platform can change close ties. Compare the results before
considering any change to the operational search.

## Storage and full passes

Use the [Linux disk test requirements](../2026-12-17/controls/README.md#reproduction)
and allow at least 1 GB of additional space. These experiments evict
clean pages of the selected inputs and scratch archives. No system-wide
cache operation is needed. Use one GPU experiment at a time.

```bash
python "$p/prepare.py" "$d/first" "$d/packs"
python "$p/compare_input.py" "$d/first" "$d/packs"
python "$p/integrity.py" "$d/first" "$d/packs" "$d/integrity.json"
python "$p/full_input.py" "$d/first" "$d/packs/zstd.bin" "$d/gpu.json"
```

The first GPU series compared the original local exporter with
[the grouped implementation](../../accelerate/weak/drift/compact/halfstep/columns.py).
The public full-input comparison uses the grouped implementation on both
arms. The optional [single-thread CPU run](../../accelerate/weak/drift/compact/packed/pass33.py)
takes the first input directory, the original CPU reference export directory
and a new destination. That comparison requires the archived CPU tables.
The [aggregate audit](verify.py) needs none of those private tables.

The small simulations, numerical checks and aggregate verifiers ran on
the study system. We have not repeated the entire acquisition and GPU
wrapper from a new checkout. Independent replication is welcome.
