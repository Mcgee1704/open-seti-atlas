# Data, research skills and shared findings

[Project home](README.md) · [Research guide](science/README.md) ·
[How AI is used](science/field-tests/2026-12-17/training.md) ·
[Detailed field notes](science/field-tests/2026-12-17/contributions.md)

## Observations and reference data

We thank the observing teams, archive maintainers and software authors.
Please cite the original releases alongside the [Atlas software](CITATION.cff).

| Source | How we used it | What we gave back or documented |
| --- | --- | --- |
| [Breakthrough Listen · Green Bank](https://seti.berkeley.edu/atlas/) | [Paired target and reference scans](science/discovery/README.md) and [raw voltage tests](science/field-tests/2026-12-17/README.md) | [Question about the first packet count · #20](https://github.com/UCBerkeleySETI/breakthrough/issues/20). A counter difference alone cannot establish sample loss. |
| [Allen Telescope Array](https://bldata.berkeley.edu/ATLAS/ATA_ATLAS/) | [Dual-beam controls](science/research/README.md) | [Remove duplicate evaluations and report both beam directions](science/field-tests/2026-12-17/contributions.md#allen-telescope-array-controls) |
| [Murriyang · Breakthrough Listen](https://seti.berkeley.edu/atlas/) | [Follow-up](science/discovery/followups/2026-12-12/README.md) · [Source files](science/discovery/followups/2026-12-12/parkes-sources.json) | [Results for two frequency frames](science/field-tests/2026-12-17/contributions.md#murriyang-and-jpl-horizons) |
| [NASA/JPL Horizons](https://ssd.jpl.nasa.gov/horizons/) | [Range rates and exact queries](science/discovery/followups/2026-12-12/ephemeris.json) | [Frame assumptions and limits](science/field-tests/2026-12-17/contributions.md#murriyang-and-jpl-horizons) |

## Research skills

Our local **Open SETI Atlas Research** workflow combines seven external
skills from six repositories. The links below identify the exact revisions
used as sources. Radio Astronomer and OpenCL matched the originals byte
for byte. The other five local copies adapted astronomy cross-references,
GPU precision guidance, a wavelet example or the statistics environment.
The skills guided checks and experiments. Their contribution to
detection rates has not been measured separately. See the [training
record](science/field-tests/2026-12-17/training.md#from-voltages-to-review)
for how local models learn and how people review results.

[Astronomical Signal Hunter](#astronomical-signal-hunter) · [Astronomy Review](#astronomy-review) · [Radio Astronomer](#radio-astronomer) · [Spectral Analysis](#spectral-analysis) · [GPU Optimization](#gpu-optimization) · [OpenCL](#opencl) · [Statistical Analysis](#statistical-analysis)

The six linked skill reports and the separate Green Bank question were
open on 18 December 2026. A report records a finding or suggestion.
Only the upstream maintainers can confirm adoption.

## Astronomical Signal Hunter

[Alhwyn/astronomer-skills · astronomical-signal-hunter](https://github.com/Alhwyn/astronomer-skills/blob/c44c9abb7c9ed63f6448cbe1a8d2f1a5979b6dec/astronomical-signal-hunter/SKILL.md) · `c44c9abb`

Compare a candidate across visits and reference pointings. In a [two-tone check](science/field-tests/2026-12-17/README.md#two-lines-and-four-phases), changing the relative phase exposed two failures of the shorter transform.

[Worked example shared with both astronomy skills · #1](https://github.com/Alhwyn/astronomer-skills/issues/1)

**Related checks** · [Spectral Analysis](#spectral-analysis) · [Astronomy Review](#astronomy-review) · [All skills](#research-skills)

## Astronomy Review

[Alhwyn/astronomer-skills · thermo-nuclear-astronomy-review](https://github.com/Alhwyn/astronomer-skills/blob/c44c9abb7c9ed63f6448cbe1a8d2f1a5979b6dec/thermo-nuclear-astronomy-review/SKILL.md) · `c44c9abb`

Challenge a proposed explanation. Separate the measurement, its physical origin and any claim of novelty. The [example with combined noise flags](science/field-tests/2026-12-17/contributions.md#astronomical-signal-hunter-and-astronomy-review) shows why the final union needs its own control.

[Same worked example, counted once · #1](https://github.com/Alhwyn/astronomer-skills/issues/1)

**Related checks** · [Astronomical Signal Hunter](#astronomical-signal-hunter) · [Radio Astronomer](#radio-astronomer) · [Statistical Analysis](#statistical-analysis) · [All skills](#research-skills)

## Radio Astronomer

[K-Dense-AI/scientific-agents · radio-astronomer](https://github.com/K-Dense-AI/scientific-agents/blob/98c7fae46648724e1a43a1f2b207b0c82fcc462e/scientific-agents/radio-astronomer/skills/radio-astronomer/SKILL.md) · `98c7fae4`

Check the receiver grid, reference scans and other epochs. The [receiver-center comparison](science/discovery/followups/2026-12-12/README.md#a-line-that-moves-with-the-receiver-grid) illustrates such a control. Our separate documentation suggestion concerns limits on using dispersion to classify a burst at finite resolution.

[Dispersion guidance · #12](https://github.com/K-Dense-AI/scientific-agents/issues/12)

**Related checks** · [Astronomy Review](#astronomy-review) · [Spectral Analysis](#spectral-analysis) · [All skills](#research-skills)

## Spectral Analysis

[synthetic-sciences/openscience · spectral-analysis](https://github.com/synthetic-sciences/openscience/blob/7980b3352c619f65aba767b175031f6330567c01/backend/cli/skills/physics/spectral-analysis/SKILL.md) · `7980b335`

Distinguish native frequency spacing from [extra grid samples](science/field-tests/2026-12-17/halfstep/README.md). Separately, we tested a PyWavelets replacement for an obsolete SciPy example. The two normalizations differ.

[Wavelet example and reproduction · #1203](https://github.com/synthetic-sciences/openscience/issues/1203)

**Related checks** · [Radio Astronomer](#radio-astronomer) · [Astronomical Signal Hunter](#astronomical-signal-hunter) · [All skills](#research-skills)

## GPU Optimization

[ProkopHapala/SimpleSimulationEngine · gpu-optimize](https://github.com/ProkopHapala/SimpleSimulationEngine/blob/8c5d11a7890a88c2b9f2cd882486fbec4c3f07ed/doc/AGENTs/skills/gpu-optimize/SKILL.md) · `8c5d11a7`

Check each numerical change against a reference, including intermediate maxima. [A near tie](science/field-tests/2026-12-17/halfstep/README.md#which-results-agreed) illustrates why checking the final count alone can miss a difference.

[Floating-point precision and device capabilities · #1](https://github.com/ProkopHapala/SimpleSimulationEngine/issues/1)

**Related checks** · [OpenCL](#opencl) · [Statistical Analysis](#statistical-analysis) · [All skills](#research-skills)

## OpenCL

[datathings/marketplace · opencl](https://github.com/datathings/marketplace/blob/3c093bf5cf886ce1af6cd767733cfe89b357664d/plugins/opencl/skills/opencl/SKILL.md) · `3c093bf5`

Review host and device code separately. Our [kernel comparison](science/field-tests/2026-12-17/halfstep/README.md) concerns Atlas. The example we shared with the skill project checks only whether its C host code passes a syntax check.

[Minimal host example · #2](https://github.com/datathings/marketplace/issues/2)

**Related checks** · [GPU Optimization](#gpu-optimization) · [All skills](#research-skills)

## Statistical Analysis

[K-Dense-AI/scientific-agent-skills · statistical-analysis](https://github.com/K-Dense-AI/scientific-agent-skills/blob/157fc7be3a4b6784821be0b58fa19d69b26990e0/skills/statistical-analysis/SKILL.md) · `157fc7be`

Pair cases by a stable identifier before evaluating gains and losses. See our [paired controls](science/field-tests/2026-12-17/controls/README.md). In a separate four-row example, pairing two Series by position reversed the sign of a correlation.

[Example with reordered indices · #401](https://github.com/K-Dense-AI/scientific-agent-skills/issues/401)

Two proposals address that example. [#402](https://github.com/K-Dense-AI/scientific-agent-skills/pull/402)
pairs values by label. [#409](https://github.com/K-Dense-AI/scientific-agent-skills/pull/409)
rejects mismatched indices. Both were open on 18 December 2026.
Both accept identical duplicate indices. A repeated label alone cannot
identify which observation belongs to which partner. The [group audit](science/field-tests/2026-12-18/math/README.md)
uses matched windows before pooling results.

**Related checks** · [Astronomy Review](#astronomy-review) · [GPU Optimization](#gpu-optimization) · [All skills](#research-skills)

## Reproducing the latest study

[Breakthrough Listen observations](https://seti.berkeley.edu/atlas/) supplied
the [voltage samples](science/field-tests/2026-12-18/README.md#observation-and-controls).
[Signal Hunter](#astronomical-signal-hunter), [Astronomy Review](#astronomy-review),
[Radio Astronomer](#radio-astronomer) and [Spectral Analysis](#spectral-analysis)
informed the [phase and offset test](science/field-tests/2026-12-18/README.md#two-closely-spaced-tones).
[GPU Optimization](#gpu-optimization) and [OpenCL](#opencl) informed the
earlier 33-rate benchmark. The new [CPU check](science/field-tests/2026-12-18/storage.md)
uses [FFTW](https://www.fftw.org/). [Statistical Analysis](#statistical-analysis)
informed the paired comparisons and controls.

## Editorial and verification tools

The local Masterskilla workflow organized independent arithmetic, software,
provenance and interface reviews. Its design checklist credits
[Impeccable](https://github.com/pbakaus/impeccable). Masterskilla has no
verified public upstream link. The local instruction file had SHA-256
`d060fa0d9b7694b9bf20462234660885452b51f727275764f1a3857a8a14ad4d`.
The [Unslop design review](https://github.com/heydamir/unslop/blob/7a24aaad3911593cea606ad73a798eb9907d14f8/skills/unslop/SKILL.md)
by [Damir Sokolovsky](https://heydamir.design/unslop) is licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). It helped check
the local navigation preview on desktop and narrow screens. These tools
did not select radio signals or contribute training data. Local editorial
checks covered English publication and data boundaries. Local timekeeping
and private project notes remain outside the research dataset.

## Share a new finding

1. Link the exact skill revision, observation release or software version from the relevant experiment. Add a link back here from that report.
2. Show what changed with a small, reproducible example. Include controls, losses, uncertainty and negative results when applicable. Distinguish an Atlas result from a problem in an upstream example.
3. Check project guidelines and existing public discussions. Put a verified, useful finding in the relevant issue, discussion or proposed change. Reuse an existing thread for the same finding. Record the link and status here. Keep results with no actionable upstream change in the Atlas report.
4. Distinguish proposals from merged changes. Cite the accepted revision when available. Keep raw observations, model weights, candidate records and private logs local.

[Contribution guide](CONTRIBUTING.md#credit-sources-and-share-findings) · [Data and privacy](science/data-and-privacy.md)
