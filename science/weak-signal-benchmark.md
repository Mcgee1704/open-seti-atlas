# Weak-signal recovery at a fixed compute budget

**Research goal.** Test whether an AI-assisted search can recover more weak
signals and produce fewer false alarms than a classical drift search on the
same observations. This is a proposed experiment. The [pilot](protocol.md)
and [discovery register](discovery/README.md) provide development examples.

## Before the test

1. Reserve whole observing days for final evaluation. Exclude them from training,
   threshold calibration and method selection. Keep the same target and
   reference scans, bandwidth, time coverage and drift range for both methods.
2. Record the baseline and model versions, sample size, weak-signal amplitude
   range, drift rates, durations, detection thresholds, matching tolerances and
   duplicate handling in a dated protocol. Define the primary comparison and
   uncertainty calculation before inspecting test results.
3. Inject simulated signals into copies of real observations. Hide the injection
   positions and labels from both searches until their outputs are frozen.
   Include matched negative controls with known ground truth, covering noise
   and modeled terrestrial interference. Preserve the original observations.
4. Give both methods the same hardware, concurrency and elapsed-time limit.
   Include loading, preprocessing, inference and candidate selection. Record
   training cost separately. Report timeouts and missing coverage. A run that
   skips required data cannot establish an improvement.

## Measurements and decision

| Measure | Report for each method |
|---|---|
| Recovery | Correctly localized injections divided by all injections, by strength, drift and duration |
| False alarms | False detections per 1,000 known-negative windows after duplicate handling |
| Compute | End-to-end time, hardware, parallelism and fraction of scheduled data processed |

Compare paired outcomes on identical inputs. Report both differences with
uncertainty intervals that account for dependence within observing days.
Claim success only if both intervals support improvement for the predefined
weak-signal test and negative controls within budget. Report trade-offs and
inconclusive results explicitly. Count flags in unmodified real scans separately.
An unexplained feature remains open until its origin can be established.

## Reproducibility

Publish the dated protocol, archive links, checksums, data split, source and
model revisions, seeds, injection truth after unblinding, commands, timings and
results in the repository, including ties and regressions. Follow the
[contribution guide](../CONTRIBUTING.md) and [data policy](data-and-privacy.md).
Recovery of simulated signals alone cannot establish an extraterrestrial origin.
