# Open SETI Atlas · Pulse (0.4.1)

![Open SETI Atlas — AI-2027 Edition](brand/open-seti-atlas-lockup.svg)

Native Linux dashboard and command-line prototype for volunteer radio-data analysis.
The dashboard shows measured on-target and off-target waterfalls, work-unit progress
and flagged frequency channels. Both interfaces use the same local queue and worker.

## Run on Linux

From the project directory, create the environment and run the pilot as shown below.
After the pilot is processed, use:

```bash
./seti-atlas gui
./seti-atlas status work/demo/queue
```

For a fresh checkout, use Python 3.12 or newer with Tk installed from your Linux
distribution. Create the environment, then launch the pilot.

```bash
uv venv --python /usr/bin/python3 .venv
uv pip install --python .venv/bin/python -r requirements.txt
./seti-atlas demo --jobs 4
./seti-atlas gui
```

The desktop **Run analysis** button starts or resumes the pilot. **Pause** suspends
its worker processes and **Stop** ends the GUI-owned run. Completed JSON files remain
available. Select a work unit to see its two waterfalls. They show power above the
local baseline, with the same color scale and frequency range. The plot is centered
on the highest-ranked flagged channel when the unit has one. Press **F11** for full screen.
The GUI can also display an existing queue that the CLI is processing.

## Command-line workflow

```bash
./seti-atlas fetch work/demo/source
./seti-atlas prepare --on target.h5 --off reference.h5 --queue work/custom --channels 2048
./seti-atlas run work/custom --jobs 4
./seti-atlas status work/custom
./seti-atlas gui --queue work/custom
./seti-atlas worker unit.npz result.json
```

Replace the example HDF5 filenames with a matched filterbank pair. Both files need
one feed, matching channel grids and sampling intervals. Re-running `run` processes
pending units. Reports are written atomically. The JSON summary includes only the 20
highest scores across the queue; each result file contains all flagged channels for
that unit.

## Pilot observations and method

The [Breakthrough Listen 3I/ATLAS release](https://seti.berkeley.edu/atlas/) provides
the 18 December 2025 Green Bank scans. The pilot uses only bank `blc21` of scans
`0013` (target) and `0014` (reference), intermediate-resolution product
`rawspec.0002.h5`. It covers about 1876.468–2063.965 MHz in 65,536 channels, each
2.861 kHz wide, with 279 time samples per scan. The source URLs, checksums and
observation start times are included in the manifests.

The worker derives five features per frequency channel from the log-power series
after subtracting a local time–frequency median. It fits a robustly scaled,
regularized principal component model to half of the usable reference channels.
The other half provides a 99.5th-percentile score cutoff. Channels above the cutoff
on target are reported with the matching reference channel score. A shared flag
indicates activity in both scans at that frequency. The cutoff is empirical and this
pilot does not establish a false-positive rate for new observations.

This is exploratory anomaly ranking on one observation pair. The product lacks the
frequency resolution for a sensitive narrowband drift search. A flag can come from
interference, instrumentation, the observation or model mismatch. The published
Breakthrough Listen analysis used higher-resolution data and reported no candidate
technosignatures localized to 3I/ATLAS.

## BOINC handoff

The coordinator creates one compressed NPZ file per frequency range and a queue
manifest recording every input SHA-256. A worker receives a single NPZ and writes a
single JSON result using only Python and NumPy. Both scans travel together, so no
worker needs access to a telescope archive or to another worker. Successful units
can be replayed independently with the `worker` command.

The [BOINC setup](boinc/README.md) provides the standalone Linux worker, signed
application deployment, two-replica job templates, and commands for the dedicated
local server and client smoke test. The results are compared by BOINC on the
server. The desktop dashboard continues to display the local analysis queue.

## Local neural models and public research

Run `./seti-atlas train --help` to fit a small model on a local reference scan.
Choose these weights with `--model` in `demo`, `prepare`, or `gui`. A BOINC work
unit freezes the selected weights, so collaborators can compare model variants
with identical input scans and replay each result.

- [Scientific protocol and reproduction](science/protocol.md)
- [Data provenance and privacy](science/data-and-privacy.md)
- [Aggregate pilot results](science/pilot-results.json)
- [Contributing](CONTRIBUTING.md)
- [Two-client BOINC verification](science/boinc-verification.json)


## Review candidates with a local model

Start Ollama locally with an installed model. Open a completed queue in the GUI
and select **Review candidates**, or run:

```bash
./seti-atlas review work/demo/queue-38a3e83622c8 --pilot-controls --model qwen3.5:0.8b
```

Replace the queue path with your analysis queue. `--pilot-controls` fetches two
additional public Green Bank off-target scans on demand and verifies their
checksums. For a different observation pair, use `--control PATH` for each
additional off-target file and `--source-dir PATH` if the original HDF5 files are
outside the default `source` directory beside the queue.

The review writes `review.json` in the queue. Open a candidate row to see the
measured contrasts, comparison scans and sources behind its label. The review
runs on the local coordinator after BOINC work completes. See the
[review method](science/candidate-review.md) and
[pilot review results](science/candidate-review-results.json).

## Optional PyTorch analysis and historical correlation

[Quiet Compute](science/ml-and-archive.md) adds an RFI CNN, an unlabeled
background autoencoder, and indexed recurrence matching. CPU is the default.
Configure the threads, batch size, duty target and optional CUDA device from
the CLI. See the [BOINC architecture](boinc/compute-architecture.md) for client
GPU deployment and weights-only federated training.

## AI-2027 Edition visualizer and contributions

`seti_screensaver.py` is a standalone procedural Pygame/NumPy display. It can
run without computation, supervise a real Atlas job in the background or start
a job only while in full screen. [Controls and runtime profiles](science/ai-2027-visualizer.md).

Use the [candidate-review master prompt](atlas/prompts/candidate-review-v1.md) and
[model card](science/model-card-template.md) to submit and evaluate compatible
local models. [Contribution workflow](CONTRIBUTING.md).
