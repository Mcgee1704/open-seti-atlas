# Open SETI Atlas

![Open SETI Atlas](brand/open-seti-atlas-lockup.svg)

We study public radio observations of the interstellar comet **3I/ATLAS**.
Volunteers can recheck a signal, compare it with a reference pointing or
test a search method on artificial signals with known frequencies.

**[Explore the sky atlas](https://mcgee1704.github.io/open-seti-atlas/)** ·
[Research results](science/README.md) · [Data and skill credits](RESEARCH-CREDITS.md)

## Choose a starting point

| I want to… | Start here |
| --- | --- |
| Understand a candidate | [Discovery register](science/discovery/README.md) and [an example of receiver interference](science/discovery/followups/2026-12-12/README.md#a-line-that-moves-with-the-receiver-grid) |
| Try a real observation | [Run one work unit](VOLUNTEER.md) on Linux with Python 3.12+, one CPU worker and about 100 MB of downloads |
| Reproduce an experiment | [Research guide](science/README.md) with controls, measurements and limitations |
| Understand the role of AI | [Training and review](science/field-tests/2026-12-17/training.md) and [the seven research skills](RESEARCH-CREDITS.md#research-skills) |
| Work on the software | [Field Station guide](GUIDE.md), [application code](atlas/), [tests](tests/) and [contribution guide](CONTRIBUTING.md) |

## What has been observed?

The [Green Bank pilot](science/discovery/README.md) left 45 frequency
channels for follow-up. Several channels may share a cause. The
[17 December 2026 follow-up](science/discovery/followups/2026-12-17/README.md)
found a drifting feature in one target scan. It did not repeat in the other
two target visits. **There is no independent confirmation of an extraterrestrial source.**

The [44.74-second test](science/field-tests/2026-12-18/README.md) recovered
115 of 1,024 very weak artificial lines on a recorded background, up from
26. A [paired analysis](science/field-tests/2026-12-18/math/README.md)
explains the earlier measurements and their uncertainty. See the
[research guide](science/README.md#three-different-questions) for the distinction
between detection, speed and review order.

## Participate

[Recheck a case](CONTRIBUTING.md#recheck-an-open-case) ·
[Credit a source or share a finding](CONTRIBUTING.md#credit-sources-and-share-findings) ·
[Report a security issue](SECURITY.md)

[Field Station v0.5.0](https://github.com/Mcgee1704/open-seti-atlas/releases/tag/v0.5.0)
is the tagged software release. Dated research reports on the main branch
can use newer experimental code. Cite the [software](CITATION.cff), the
[original datasets and methods](RESEARCH-CREDITS.md) and the revision used.
[License](LICENSE) · [Data and privacy](science/data-and-privacy.md)

## Field Station reference

<a name="run-on-linux"></a>
<a name="command-line-workflow"></a>
<a name="pilot-observations-and-method"></a>
<a name="boinc-handoff"></a>
<a name="local-neural-models-and-public-research"></a>
<a name="review-candidates-with-a-local-model"></a>
<a name="optional-pytorch-analysis-and-historical-correlation"></a>
<a name="ai-2027-edition-visualizer-and-contributions"></a>
<a name="field-station"></a>

[Linux setup](GUIDE.md#run-on-linux) · [CLI](GUIDE.md#command-line-workflow) ·
[BOINC](GUIDE.md#boinc-handoff) · [Local models](GUIDE.md#local-neural-models-and-public-research) ·
[Dashboard](GUIDE.md#field-station) · [Full guide](GUIDE.md)

<a name="research-goal"></a>
<a name="milestone--16-december-2026--faster-searches-across-six-scans"></a>
<a name="weak-lines-and-coherent-frequency-drift"></a>
<a name="four-signal-families-and-wider-drift-coverage"></a>
<a name="six-scan-review-order-and-checked-gpu-search"></a>

[Research goal](GUIDE.md#research-goal) · [Six scans](science/accelerate/README.md) ·
[Weak lines](GUIDE.md#weak-lines-and-coherent-frequency-drift) ·
[Four signal families](GUIDE.md#four-signal-families-and-wider-drift-coverage) ·
[Review order](GUIDE.md#six-scan-review-order-and-checked-gpu-search)
