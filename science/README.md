# Research guide

[Home](../README.md) · [Interactive atlas](https://mcgee1704.github.io/open-seti-atlas/) ·
[Data and skill credits](../RESEARCH-CREDITS.md) · [Field Station](../GUIDE.md)

## Follow an observation

Start with the [discovery register](discovery/README.md). Each candidate ID
links an observation to its history. Follow the dated checks to see how
receiver effects, reference scans and observations at another telescope
change an interpretation. A flag is a request for review.

- [Green Bank and Murriyang](discovery/followups/2026-12-12/README.md) · Why the receiver grid matters.
- [Allen Telescope Array](research/README.md) · Compare the nominal and reversed beams.
- [Dated follow-ups](discovery/followups/) · Find a particular report and its measurements.

## Latest method test

The [18 December experiment](field-tests/2026-12-18/README.md) doubles the
coherent duration and tests what a short list of frequencies can miss.
[Check the earlier arithmetic](field-tests/2026-12-18/math/README.md)
or [inspect the speed limit](field-tests/2026-12-18/storage.md) for a single disk.

## Three different questions

| Question | Example and scope | Reproduction |
| --- | --- | --- |
| Can we recover weaker lines? | With a longer integration and a shifted grid, the weakest group went from 20 to 26 recoveries on a recorded background and stayed at 19 on a synthetic one, each out of 1,024. The comparison starts at the earlier long search. | [Injected lines](field-tests/2026-12-17/halfstep/README.md#recovery-of-planted-lines) · [Noise controls](field-tests/2026-12-17/controls/README.md) |
| How fast is the first analysis? | On one checked Green Bank channel, 33 rates took 4.132 seconds from disk, 56.49 times faster than a single CPU reference. Searching a prepared peak index measures a separate task. | [Raw voltage timings](field-tests/2026-12-17/halfstep/speed.json) · [Peak index](accelerate/README.md) |
| Which windows should we inspect first? | The six-scan trial compared two review orders at a fixed budget. Every flagged window remained available. | [Ranking experiment](accelerate/ranking/README.md) · [Local AI training](field-tests/2026-12-17/training.md) |

The [benchmark plan](weak-signal-benchmark.md) asks whether sensitivity
and false alarms improve together on independent observations at equal cost.
A single recording cannot settle that question.

## Reproduce a method

| Method | Protocol and evidence | Skills and project feedback |
| --- | --- | --- |
| Signal search and review | [Four signal families](accelerate/classic/README.md) · [Weak lines](accelerate/weak/README.md) | [Signal hunting](../RESEARCH-CREDITS.md#astronomical-signal-hunter) · [Review](../RESEARCH-CREDITS.md#astronomy-review) |
| Frequency resolution and drift | [Two-tone experiment](field-tests/2026-12-17/README.md#two-lines-and-four-phases) · [Drift search](accelerate/weak/drift/README.md) | [Spectra](../RESEARCH-CREDITS.md#spectral-analysis) · [Radio astronomy](../RESEARCH-CREDITS.md#radio-astronomer) |
| Hardware and numerical checks | [GPU replay](accelerate/weak/drift/compact/README.md) · [Agreement checks](field-tests/2026-12-17/halfstep/README.md#which-results-agreed) | [GPU optimization](../RESEARCH-CREDITS.md#gpu-optimization) · [OpenCL](../RESEARCH-CREDITS.md#opencl) |
| Controls and uncertainty | [Experimental protocol](research/PROTOCOL.md) · [Field experiments](field-tests/) | [Statistical analysis](../RESEARCH-CREDITS.md#statistical-analysis) |

## Run and report

[Daily procedure](research/DAILY.md) · [Weak-line supplement](accelerate/weak/DAILY.md) ·
[Signal families](accelerate/classic/DAILY.md) · [Contribution guide](../CONTRIBUTING.md)

For a new study, record the observation date, analysis date, code revision,
input product, controls and limits. Link the original source and the relevant
[skill entry](../RESEARCH-CREDITS.md#research-skills). Keep raw data and fitted weights local.
