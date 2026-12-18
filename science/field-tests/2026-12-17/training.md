# What the AI learns and who makes the decision

[Research guide](../../../science/README.md) · [Data and skill credits](../../../RESEARCH-CREDITS.md#research-skills)

**Open SETI Atlas · 17 December 2026** · [Field experiment](README.md)

A review score answers a practical question. If an observer can look at
one third of a list today, which entries should come first? The observer
can still inspect every entry. The score is uncalibrated. A score of 0.9,
for example, does not mean a 90% chance of an astronomical source.

## From voltages to review

1. **Check the observation.** Validate file version, dimensions, sample
   clock, packet continuity and digests. Preserve the baseline results.
2. **Measure signals.** CPU and GPU code correct a grid of frequency drifts,
   transform samples, add polarization powers and record threshold crossings
   or window maxima as specified for each search. Longer integration
   changes the measurements. The paired 80/125-block experiment contains
   no model inference or training.
3. **Order the queue.** Separate local models learn from artificial signals
   on recorded backgrounds. They can prioritize windows. They have no
   authority to remove earlier flags or certify a source.
4. **Review the evidence.** Compare target (ON) and reference (OFF) scans,
   check the band center and known interference, examine other epochs and
   reproduce borderline results at higher numerical precision. Keep
   disagreements and unresolved cases visible. Confirmation requires
   independent observations and scientific review.

Codex helped design tests, write code, run comparisons, check the literature
and prepare this report. The research skills provide instructions and
checks. They do not train themselves on telescope data. A separate local
language model was used in an earlier review pilot. Its text labels have
no role in the numerical comparison or the thresholds in this report.

## Exhaustive training of the six-scan ranker

The [six-scan experiment](../../accelerate/ranking/README.md) uses integrated
power spectra from Green Bank recorder blc26. Scans 0045, 0047 and 0049 are
ON. Scans 0046, 0048 and 0050 are OFF. These inputs differ from the
blc23 voltages used in the [resolution study](README.md).

- Start with 1,632 window groups. Make three cases per group by keeping
  its original background, adding a drifting line to ON scans only, and
  adding the same line to ON and one or more OFF scans. The comparison
  teaches preference for target-only injections. Unmodified backgrounds
  are unlabeled, and real interference can appear only in ON scans.
- Use [eight features](../../accelerate/ranking/rank.py) comprising three
  ranked ON peaks, two OFF peaks, the best ON pair alignment, the best
  ON–OFF alignment and the number of OFF crossings.
- Keep related cases together in a frequency-block split. On 832 training
  groups, [score all 390,624 nonzero integer vectors](../../accelerate/ranking/train.py)
  in the range −2 through 2 for eight weights. Each vector receives
  3,328 pairwise comparisons. Select from the best 64 on 256 validation
  groups. Freeze the choice before evaluating the remaining 544 groups
  in 17 frequency blocks. No fitted vector is included here.
- Compare the first 544 of 1,632 held-out cases with the strongest ON
  minus strongest OFF baseline. Award fractional credit to ties at the
  boundary. The local model brought 70.61% of target-only cases into the
  budget versus 65.44% for the baseline. The gain was 5.17 percentage
  points, with a descriptive 95% interval of 3.99–6.95 from 2,000 paired
  resamples of the 17 blocks.

**Where it failed.** At the weakest injected level, only 25.72% reached
the first third. The model promoted more original backgrounds than the
baseline (104.85 vs 30 expected slots). In a direct comparison of a
target-only example against its contaminated counterpart the simple
baseline did slightly better, 86.67% vs 85.20%. Neither ordering is safe
as a veto.

**Cost.** On the same workstation the original pilot took 58.67 s for
generation and search, 4.10 s to fit from saved results and 0.156 s to
read, order and write all 1,632 original groups. Training can be reused.
These times measure different operations. We did not measure electricity,
API charges or human review time saved. The practical benefit demonstrated
here is the order of the review queue. There is no measured AI speedup for
a first read of the raw file.

## Four signal shapes and the historical comparison

The [second ranker](../../accelerate/classic/README.md) uses target peaks and
nearby reference support for spikes, Gaussian envelopes, triplets and
periodic pulses. Its [training code](../../accelerate/classic/learn.py)
estimates background scales from training data and again evaluates
390,624 vectors with 64 finalists. It uses 432 target examples for training
(blocks 13–18), 144 for selection (19–20) and 288 for evaluation (47–50).

The model put 70.49% of target-only cases in the top third, compared with
65.69% for the same-fit baseline. The search localized 180 of 288 cases
within the supplied scan and family, including 36 of 144 weaker and 144
of 144 stronger cases. A high rank may arise from another background
feature. Ranking and localization answer different questions.

The [historical SETI@home description](https://setiathome.berkeley.edu/sah_papers/cacm.php)
motivated the four families. Our integrated-spectrum search uses 15
smoothing widths and drift paths up to ±50 Hz/s. Integrated spectra cannot
recover all phase information or reproduce the historical FFT resolutions.
The separate coherent voltage test covers a much narrower drift range.
Neither comparison establishes equivalent sky coverage, sensitivity or
a speed ratio relative to SETI@home.

## Earlier neural experiments and retraining criteria

The [Field Station pilot](../../field-station.md) trained a local interference
classifier and an autoencoder on OFF 0014, calibrated on OFF 0016 and
tested on OFF 0018. Their respective flag rates on injected interference
were 99.85% and 5.74%, with 0.87% and 0.73% on original backgrounds.
A separate small primary neural detector used frequency splits within OFF
0016. The earlier local Qwen review classified 274 of 319 primary flags
as possible interference and left 45 unresolved. These are review labels.
They are unsuitable as training truth without independent adjudication.

Before adopting a new model, freeze the data split, baseline, scoring
tolerance, control budget and model version. Reserve new dates and receiver
conditions for evaluation. Log gains and losses by signal type and strength,
control counts, runtime and near ties. Compare against a simple baseline
and retain the old outputs for rollback. Repeated evaluation on the same
day cannot establish generalization. [Training commands and measurements](../../accelerate/ranking/README.md#reproduction)
allow independent local retraining. Raw data and learned weights stay local.

## Daily interference model and generated templates

The [six-stage study](../../research/README.md) addresses a different task.
Can three ON measurements predict whether **any** of the three OFF scans
crosses threshold in that group? This is a proxy for interference. A
crossing in the same window might come from an unrelated frequency.

The [regularized logistic regression](../../research/interference.py)
uses three sorted ON peaks, minimum absolute drift, the strongest
event's absolute drift and duration, log-transformed minimum frequency
separation, and the number of ON marks. The implementation standardizes
the features with training statistics, clips them to ±5 and fits an
intercept and eight coefficients. Recorder blocks divisible by five
were reserved for evaluation. In the first release, 6,528 groups trained
the model. Of 1,664 held-out groups, 331 had a reference crossing.

The Brier score averages squared probability errors. Lower is better.
The model scored **0.160826**, slightly worse than **0.160490** for
always predicting the training prevalence. This sample provides no
evidence of an advantage. The model runs for evaluation only and leaves
selection and priorities unchanged.

A [separate deterministic search](../../research/evolve.py) tested 27
template variants over two generations. Its criterion rewards added
recoveries and penalizes added control marks. The selected burst shape
added five recoveries and eleven control marks on evaluation. Across
the experimental stages, cumulative recoveries rose from 44 to 81 out
of 144, while flags on unchanged controls rose from 5 to 25 out of 144.
The later comparisons are exploratory. The original 876 marks across
9,792 windows remained intact. The method cannot install a new detector
or promote its own output. These counts concern recorded powers, separate
from the voltage tests above.
