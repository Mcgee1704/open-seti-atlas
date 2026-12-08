# Compute a 3I/ATLAS work unit

You can start contributing on a Linux computer with Python 3.12 or newer.
The first run uses one CPU worker, throttled to a 50% compute duty, and needs
about 100 MB of downloads for the public observing pair. No account, GPU or AI
service is required for this first run. Install Tk from your distribution if
you want to use the desktop dashboard.

## Try one real work unit

```bash
git clone --branch v0.5.0 https://github.com/Mcgee1704/open-seti-atlas.git
cd open-seti-atlas
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
./seti-atlas --version

./seti-atlas fetch work/demo/source
./seti-atlas prepare \
  --on work/demo/source/*_ATLAS_0013.rawspec.0002.h5 \
  --off work/demo/source/*_OFF_0014.rawspec.0002.h5 \
  --queue work/demo/queue
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 ./seti-atlas run work/demo/queue \
  --jobs 1 --duty 50 --limit 1
./seti-atlas status work/demo/queue
```

The version line should read `SETI Atlas 0.5.0 · Field Station`. The status after
the first analysis should show one completed and 31 queued units. To continue,
rerun the `run` command without `--limit 1`. Reuse the same queue on subsequent
runs. Completed results stay on disk. Use `./seti-atlas gui --queue work/demo/queue`
to inspect the measured 3D waterfall, switch between target and reference, and
select a candidate frequency.

## Try the local neural models

The first run above uses the statistical baseline. Follow the [training
instructions](science/field-station.md#train-and-run) for the primary neural model
and optional PyTorch models. The primary model is embedded in the prepared work
units, so a different primary model requires a separate queue. In the app,
**Compute profile** points to your local weights and sets CPU threads, jobs,
compute duty and optional local AI review. The [example
profile](examples/field-station.profile.json) starts with two CPU threads.
The [training report](science/field-station-training.json) records the data
checksums and separate training, calibration and evaluation observations.

## Share a reproducible result

Report your Atlas version, OS, detector, work-unit or input digest and a short
aggregate result. If a candidate recurs, include the frequency, observation
context and whether it appears in the off-target data. Use the project's
[GitHub Issues](https://github.com/Mcgee1704/open-seti-atlas/issues) or open a pull
request for a reproducible method or model change. Follow the
[contribution guide](CONTRIBUTING.md) and [data and privacy
notes](science/data-and-privacy.md) before uploading any artifacts.

## BOINC

The two-client validation uses a local BOINC server. The public GitHub repository
does not operate a BOINC scheduler or collect volunteer results automatically.
You can compute locally today using the steps above. To run your own local
coordinator and test two clients, follow the [BOINC server setup](boinc/README.md).
