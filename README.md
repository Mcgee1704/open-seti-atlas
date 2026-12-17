# Open SETI Atlas · Field Station (0.5.0)

![Open SETI Atlas — AI-2027 Edition](brand/open-seti-atlas-lockup.svg)

Open SETI Atlas is an **open citizen science project**. GitHub is where
volunteers share questions, compare analyses and discuss the evidence.
Anyone can [recheck an unresolved observation](CONTRIBUTING.md#recheck-an-open-case)
independently, with or without an AI assistant. No team membership is required.

The project provides a native Linux dashboard and a command-line prototype for radio-data analysis.
The dashboard shows measured on-target and off-target waterfalls, work-unit progress
and flagged frequency channels. Both interfaces use the same local queue and worker.

Start with the [volunteer computing guide](VOLUNTEER.md) to process one real
3I/ATLAS work unit and share a reproducible result.

[Open the interactive sky atlas](https://mcgee1704.github.io/open-seti-atlas/) to explore Green Bank and Allen Telescope Array pointings, compare target and control measurements and inspect recovery tests. The [daily experiment report](science/research/README.md) explains the results and their limits.

Explore the [discovery register](science/discovery/README.md) for source-checked results, unresolved candidates and reproducible follow-up analyses. The first illustrated follow-up tracks 45 candidate frequencies across Green Bank and Murriyang. [English report](science/discovery/followups/2026-12-12/README.md) · [Deutscher Bericht](science/discovery/followups/2026-12-12/DE.md)

Read the [paired weak-line experiment](science/field-tests/2026-12-17/README.md), [local AI training and limitations](science/field-tests/2026-12-17/training.md) and [findings shared with contributors](science/field-tests/2026-12-17/contributions.md).

## Research goal

Can an AI-assisted search recover more weak radio signals **and** produce fewer
false alarms than a classical search under the same compute budget? Our
[weak-signal benchmark plan](science/weak-signal-benchmark.md) defines how to
test both claims on independent observing days and report negative results.

## Milestone · 16 December 2026 · Faster searches across six scans

Comparing **49,152 prepared spectral peaks** took **2.11–2.19 ms** with a
frequency index, down from **13.58–13.79 s** with our NumPy loop. Both methods
returned the same 51 matches in this stress test. The 6,301–6,425× speedup
applies to the prepared query. Including index construction from loaded rows
gave 213–288×. Searching the original spectral windows on a separate validation
block improved by 2.15–2.21×.

[Reproduce the benchmark](science/accelerate/README.md) to check the standard
query, all 81 tolerance settings and the full catalogue. These tests measure
speed and agreement. The weak-signal recovery goal remains open.

## Weak lines and coherent frequency drift

The [weak-line study](science/accelerate/weak/README.md) adds two checks to the
[daily procedure](science/accelerate/weak/DAILY.md). In a confirmation trial on recorded
voltages, the combined search localized 1,045 of 4,096 injected lines,
up from 61. Noise flags rose from 95 to 151 out of 10,240. The compact
GPU export reproduced both review lists in 4.34–4.40 seconds from disk
using stored references. The report separates these timings from the
additional checks on new channels.

## Four signal families and wider drift coverage

The [four-family experiment](science/accelerate/classic/README.md) adds spikes,
Gaussian profiles, triplets and periodic pulses. It covers drift rates
up to ±50 Hz/s. In a controlled test it localized 180 of 288 injected
patterns within the correct scan and family. The supplemental pass
took 218.35 seconds for 9,792 decoded spectra. The original search and
all of its results remain available.

## Six-scan review order and checked GPU search

A [local ranking pilot](science/accelerate/ranking/README.md) placed 70.61% of target-only
injections in the first third of the review queue, compared with 65.44%
for the simple target-minus-reference score. The pilot covers one
observation. It retains every window and leaves detection thresholds
unchanged. A separate GPU replay reproduced all 51 result files for
9,792 decoded spectra in 16.83 seconds. The report includes the
exhaustive training protocol, limitations and a comparison with
SETI@home Classic.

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

## Field Station

The desktop dashboard plots measured work-unit overviews in 3D. Switch between
target and reference, select a work unit, or select a flagged frequency to locate
it in the current overview. Frequency and time profiles use the same stored bins.
The separate Pygame display still supports its interactive telemetry simulation.

Open **Compute profile** to choose your neural model, RFI CNN, autoencoder, local
language model, device, thread count and compute duty. When the dashboard is
opened on the pilot, changing its primary model selects a separate queue. An
existing custom queue keeps the primary weights embedded in its work units.
The **Score ML** and **Local AI review** actions store independent reports.
PyTorch-only flags are shown in the table and are separate from the primary
candidates reviewed against reference scans.

```bash
./seti-atlas gui --profile examples/field-station.profile.json
./seti-atlas workflow work/demo/queue --task status --profile examples/field-station.profile.json
./seti-atlas assist work/demo/queue --provider export
./seti-atlas assist work/demo/queue --provider local --output work/proposal.json
./seti-atlas workflow work/demo/queue --apply work/proposal.json
```

The example profile uses two CPU threads and a 50 percent compute duty. Add local
checkpoint paths before running `--task score`. Relative paths are resolved
against the profile file. The default profile for the pilot is
`work/demo/compute-profile.json`. The Pygame display accepts that same file via
`--compute-profile` when running a worker:

```bash
python seti_screensaver.py --screensaver --compute screensaver --task ml-score \
  --queue work/demo/queue --compute-profile examples/field-station.profile.json
```

The [operating prompt](atlas/prompts/field-station-v1.md) defines the assistant
contract. Use `--provider codex` or `--provider gemini` with the corresponding
CLI installed and authenticated. [Codex CLI](https://learn.chatgpt.com/docs/non-interactive-mode) · [Gemini CLI](https://geminicli.com/docs/cli/headless/)

A hosted assistant is given aggregate counts
and stage availability. Its structured response is a proposal, and the chosen
action runs through Atlas using the operator's local settings. Use
`--provider export` to supply the summary to another assistant manually.

See [Field Station training and verification](science/field-station.md) for
local model training, observations, and the limits of the evaluation.

You can use the screen saver's actual desktop state independently of the 3D
visualizer. Check support with `./seti-atlas idle --probe`, then run:

```bash
./seti-atlas idle work/demo/queue --task score --profile examples/field-station.profile.json
```

The scheduler runs in the logged-in Linux session and uses a compatible D-Bus
screen saver service. It pauses its worker when that service deactivates and
resumes it at the next activation. Press Ctrl-C to stop the scheduler. KDE's
freedesktop service was probed on the development machine.
