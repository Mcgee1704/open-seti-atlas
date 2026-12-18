# Findings for the projects behind this work

[Research guide](../../../science/README.md) · [Data and skill credits](../../../RESEARCH-CREDITS.md#observations-and-reference-data)

[Experiment](README.md) · [AI and training](training.md) · [Measurements](measurements.json)

We thank the observing teams and the authors of all seven skills. Links below
identify the source revisions used for review. These are independent field
reports and suggestions. Inclusion here implies no endorsement. Each issue
records a check or a question. Only the maintainers can decide whether to
adopt a change.

## Breakthrough Listen and Green Bank

The [GBT recording](https://seti.berkeley.edu/atlas/) let us compare two
integration lengths on the same voltage prefix. In file 0000 of blc23
scan 0013 the first header reports NPKT = 16,383 while NDROP and DROPBLK
are zero. The next 125 headers show 16,384 each. The nominal ratio of
134,217,728 payload bytes to 8,192 packet bytes is 16,384. Our conservative
choice was to start at block 1. The [format and timing guides](https://github.com/UCBerkeleySETI/breakthrough/tree/master/doc)
could help readers by explaining the startup counter convention. We cannot
infer payload damage from those values alone. We asked about the
[startup convention in issue #20](https://github.com/UCBerkeleySETI/breakthrough/issues/20).

To reproduce the first two checks, read 7,168 bytes at offsets 0 and
134,224,896 of the [source file](https://bldata.berkeley.edu/ATLAS/GB_ATLAS_raw/blc23_guppi_61027_17226_DIAG_3I_ATLAS_0013.0000.raw)
with HTTP Range. Check status 206, Content-Range and ETag
`"69438761-4000e0000"`. Parse 80-byte ASCII cards through END. There is
no need to transfer the whole file or publish its header.

## Astronomical Signal Hunter and Astronomy Review

The [search guidance](https://github.com/Alhwyn/astronomer-skills/blob/c44c9abb7c9ed63f6448cbe1a8d2f1a5979b6dec/astronomical-signal-hunter/SKILL.md) and
[review guidance](https://github.com/Alhwyn/astronomer-skills/blob/c44c9abb7c9ed63f6448cbe1a8d2f1a5979b6dec/thermo-nuclear-astronomy-review/SKILL.md) motivate a worked case on resolution and
controls. Our initial pair of tones passed both transforms. Changing only
the relative phase exposed two failures in the short transform. Test
several phases and vary the offset from a bin center when assessing a
resolution claim. Include the number of noise flags after combining
searches. In this example, calibrating standalone searches to 135 pilot
flags each still produced 276 union flags versus 159 short flags on one
new control. We shared this [worked radio example](https://github.com/Alhwyn/astronomer-skills/issues/1)
with the authors of both skills. We found no defect in either skill.

- **Measurement** The phase dependence was reproduced on a CPU.
- **Origin** The added tones are artificial. The origin of the additional
  flags on unmodified data remains unresolved.
- **Novelty** This illustrates a validation method. It establishes no new
  astronomical source.

## Radio astronomy, computation and statistical checks

| Source | Reproducible finding or suggestion | Public discussion |
| --- | --- | --- |
| [Radio Astronomer](https://github.com/K-Dense-AI/scientific-agents/blob/98c7fae46648724e1a43a1f2b207b0c82fcc462e/scientific-agents/radio-astronomer/skills/radio-astronomer/SKILL.md) | Qualify the dispersion criterion at finite resolution. Terrestrial sweeps can approximate the expected delay. Check residuals, beams and interference. This follows the [literature on burst verification](https://academic.oup.com/mnras/article/481/2/2612/5090173). | [Profile correction](https://github.com/K-Dense-AI/scientific-agents/issues/12) |
| [GPU optimization](https://github.com/ProkopHapala/SimpleSimulationEngine/blob/8c5d11a7890a88c2b9f2cd882486fbec4c3f07ed/doc/AGENTs/skills/gpu-optimize/SKILL.md) | Distinguish the FP32 convention from device support. Test both intermediate maxima and final thresholds. One near tie moved in our pipeline. | [Precision check](https://github.com/ProkopHapala/SimpleSimulationEngine/issues/1) |
| [OpenCL](https://github.com/datathings/marketplace/blob/3c093bf5cf886ce1af6cd767733cfe89b357664d/plugins/opencl/skills/opencl/SKILL.md) | Supplying the vector addition kernel as a C string corrected the host syntax error caused by a placeholder. This was a GCC syntax check only. | [Minimal example](https://github.com/datathings/marketplace/issues/2) |
| [Statistical Analysis](https://github.com/K-Dense-AI/scientific-agent-skills/blob/157fc7be3a4b6784821be0b58fa19d69b26990e0/skills/statistical-analysis/SKILL.md) | Check the indices of paired Series before converting to arrays. A four-row example flips Pearson correlation from +1 to −1 under positional pairing. | [Reproduction](https://github.com/K-Dense-AI/scientific-agent-skills/issues/401) |
| [Spectral Analysis](https://github.com/synthetic-sciences/openscience/blob/7980b3352c619f65aba767b175031f6330567c01/backend/cli/skills/physics/spectral-analysis/SKILL.md) | The wavelet example imports functions removed in SciPy 1.15. PyWavelets reproduced peaks near 49 and 118 Hz on separate 50 and 120 Hz tones. Wavelet normalization differs. | [Replacement example](https://github.com/synthetic-sciences/openscience/issues/1203) |

The examples above concern source guidance, numerical checks or instructional
code. They cannot establish that installing a skill caused a detection gain.
The [field experiment](README.md) tests changes to the signal processing.
The [model evaluation](training.md) tests the review order separately.

## How to contribute another check

Name the upstream revision and the smallest input that reproduces the issue.
Record the baseline, the proposed change, lost and gained cases, null controls
and limitations. Search for prior reports. Share a small example through
the project's documented channel when it could change a decision. Record
null results here when there is no actionable change. Cite prior work and
separate submitted suggestions from accepted changes. Keep raw observations,
trained parameters and individual review records local.

## Allen Telescope Array controls

We also thank the Allen Telescope Array team for the [July 2025 dual-beam
observations](https://bldata.berkeley.edu/ATLAS/ATA_ATLAS/). The
[observing atlas study](../../research/README.md) compared 346 candidate–scan
pairs covering 41 scans, excluding 78 repeated beam evaluations. At each
anchor the analysis used 80 offset frequencies and swapped the beams.
The nominal beam placed in the top four 21 times and the reverse beam 10
times. These selected, correlated measurements at different observing
epochs cannot confirm a source. The reusable check is to deduplicate beam
evaluations and publish the reverse-beam result alongside the nominal
one. We have no evidence of an archive defect from this comparison.

## Murriyang and JPL Horizons

The [earlier multi-telescope follow-up](../../discovery/followups/2026-12-12/README.md)
used Murriyang observations from September and October 2025 and
[JPL Horizons range rates](https://ssd.jpl.nasa.gov/horizons/) to test
45 Green Bank frequencies. The October comparison covered 300 one-second
integrations per pointing. Neither the telescope-frame nor the predicted
comet-frame frequencies produced a recurring target-only excess. The two
hypotheses and the September sample lengths are documented separately in
that report. A useful negative result is to publish both frame assumptions,
the observation dates and the exact range-rate query. This test provides
no evidence of an error in the archive or ephemeris service.
