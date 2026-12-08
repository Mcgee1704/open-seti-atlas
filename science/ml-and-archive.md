# Quiet Compute · Machine learning and archive correlation

Install the optional CPU PyTorch backend in the Atlas environment:

```bash
uv pip install --python .venv/bin/python --extra-index-url https://download.pytorch.org/whl/cpu -r requirements-ml.txt
```

The PyTorch CLI defaults to CPU, 2 threads, 32 patches per batch and a 50% compute
duty target. Adjust `--threads`, `--batch-size` and `--duty`. The process sleeps
between model batches to approach the requested duty. Disk reads, preprocessing
and OS activity can cause short spikes. This is a cooperative setting; it does
not enforce an operating-system utilization ceiling. Training examples are
loaded into memory. For low-memory systems, train in a deliberately scoped
dataset and reduce the inference batch size. Use `--device cuda` with a
PyTorch build that supports the client GPU, or choose `--device auto` to allow
CUDA when available. `--stride` trades frequency coverage for runtime.

## RFI and unlabeled background

The RFI CNN emits a score per 16×32 time-frequency patch. Fit it with expert or
instrument-log labels, including known RFI and representative non-RFI examples
such as clean background and verified astronomical signals. Class 1 is RFI;
class 0 covers the non-RFI class. Synthetic checkpoints are labeled as such
and their flags remain advisory. Inference writes reviewable flags without
excising samples. A flag cannot assign a specific transmitter. Published
[RFI CNN research](https://doi.org/10.1093/mnras/stac570) discusses why
instrument-specific data and evaluation matter.

The denoising autoencoder takes unlabeled off-target background patches. It
learns a low-dimensional reconstruction with random input masking. It scores
a patch by the mean of its largest residuals. The spike shape is not defined by
an injection template. Separate calibration patches yield an empirical
99th-percentile cutoff. Artifacts, interference, receiver changes or an
unfamiliar astronomical source can all cause elevated reconstruction error.
Frequency-block splits from one scan are appropriate for a smoke test; field
validation should hold out entire observing sessions and instruments.

The training NPZ format is `atlas-logpatch-1`: `x` contains finite float32
patches in `[-8,8]` with shape `N×16×32`, `format` is a scalar string and
`group` contains one split-group ID per row. RFI examples add integer `y`.
Atlas subtracts a local time–frequency median from log power, averages into
16 time slices, scales by 20 and clips. Use the same preprocessing for
external examples. Training and validation group IDs must be disjoint.
Inference skips centers without full frequency context at package boundaries.
Input checksums for queue packages and checkpoint checksums appear in the run
provenance.

```bash
queue=work/demo/queue-38a3e83622c8
./seti-atlas ml-background "$queue" work/ml/train.npz --split train
./seti-atlas ml-background "$queue" work/ml/validation.npz --split validation
./seti-atlas ml-train anomaly --train work/ml/train.npz --validation work/ml/validation.npz \
  --output work/ml/anomaly.pt --provenance observational --threads 2 --duty 40
./seti-atlas ml-score "$queue" --anomaly work/ml/anomaly.pt \
  --output work/ml/scores.json --threads 2 --batch-size 16 --duty 40 --stride 8
```

To add RFI inference, train with `ml-train rfi` on your labeled NPZ files and
pass that checkpoint via `ml-score --rfi`. Classifier and anomaly scores are
reported separately.

## Historical recurrences

`archive-import` streams a candidate catalog into SQLite. A spherical R-tree
indexes ICRS sky positions and a second index covers frequency frame, frequency,
and epoch. `archive-match` searches around an anchor in those dimensions,
checks exact angular separation, excludes flagged RFI from ranking and counts
at most one detection per observation and minimum separation interval.
Root-sum-square S/N is a ranking heuristic for comparable inputs. It does not
imply a detection probability.

The CSV columns are `candidate_id,observation_id,site,ra_deg,dec_deg,mjd,
frequency_hz,frequency_frame,snr,rfi`. Supply MJD UTC and mark known RFI with
`1`. Frequencies must share a declared frame. Topocentric matches are restricted
to the same site, and require a physically appropriate time/frequency window.
For cross-site comparisons, supply barycentrically corrected frequencies.
This index matches a fixed celestial direction; for a moving target, correct
pointings to an agreed ephemeris before interpreting recurrence.

```bash
./seti-atlas archive-import work/history.sqlite history.csv
./seti-atlas archive-match work/history.sqlite detection-001 \
  --radius-deg 0.1 --tolerance-hz 5 --min-gap-days 0.04 --window-days 365
```

## Local model connectors

```bash
./seti-atlas review "$queue" --model qwen3.5:0.8b --llm-threads 2 --llm-device cpu
./seti-atlas review "$queue" --provider openai-compatible \
  --endpoint http://127.0.0.1:1234 --model YOUR_LOCAL_MODEL_ID
```

The first command sets Ollama's placement and CPU threads. The compatibility
connector sends the same structured evidence to a loopback
[`/v1/chat/completions` server](https://lmstudio.ai/docs/developer/openai-compat/structured-output).
Configure thread count and GPU offload in that server. The connector requires
structured JSON support and cannot independently verify where a server runs
its model. Use a server configured to perform inference locally.
