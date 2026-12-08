# AI-2027 Edition visualizer

The single-file Pygame and NumPy application starts as a normal window.
The FAST/Kepler waterfall, Starlink callout, federation line and performance
counters are simulated. The separate **Actual Atlas worker** line reports the
configured local process and real queue progress.

```bash
pip install pygame numpy
python seti_screensaver.py
python seti_screensaver.py --screensaver
```

**F11** switches between windowed and full-screen operation. **Space** injects a
gold anomaly, **R** injects a red sweep, **C** starts or stops the configured
worker and **Esc** exits. A default installation displays the simulation only.

## Run real jobs concurrently

Optional computation uses the adjacent `seti-atlas` launcher. It can start at
program launch (`--compute background`) and outlive the display, or run only
during full-screen sessions (`--compute screensaver`). In the second mode,
F11 or Esc sends the owned process a stop signal. Completed atomic job
results remain in the queue. An operating-system idle launcher can invoke
the command below; Atlas itself does not monitor global keyboard or mouse use.

```bash
python seti_screensaver.py --screensaver --compute screensaver \
  --queue work/demo/queue-38a3e83622c8 --task run --jobs 1 --threads 2 --duty 40
```

The classic worker resumes pending packages. The first 3I/ATLAS pilot queue
may already be complete. To run optional PyTorch inference on it, choose
`--task ml-score` and supply `--rfi PATH`, `--anomaly PATH`, or both. It writes
`hud-ml.json`. To review existing flags using a language model, use
`--task review` with `--llm-model`, `--provider`, `--endpoint` and optionally
`--prompt`. The output is `review.json`. See the [analysis CLI reference](ml-and-archive.md).

Choose `--fps` and `--mesh` to change display load. Choose `--jobs`,
`--threads`, `--batch-size` and `--duty` for the worker. Ollama placement
follows `--device`; compatibility-server limits are configured at that server.
On Linux, spawned jobs run with lowered scheduling priority. A per-queue
lock prevents this interface from starting two workers on the same queue.
The log is `hud-worker.log` beside `manifest.json`.

## Load a profile

Save a JSON profile and pass `--settings PATH`. Use underscores in key names
and paths relative to your launch directory or absolute paths. CLI options
override profile values.

```json
{
  "screensaver": true,
  "compute": "screensaver",
  "task": "ml-score",
  "queue": "work/demo/queue-38a3e83622c8",
  "anomaly": "work/ml/atlas-anomaly.pt",
  "threads": 2,
  "batch_size": 16,
  "device": "cpu",
  "duty": 40,
  "fps": 24,
  "mesh": 48
}
```
