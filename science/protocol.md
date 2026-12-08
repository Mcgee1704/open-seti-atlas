# 3I/ATLAS pilot protocol

## Research question and experiment

Can a small locally trainable neural network prioritize frequency bins containing
persistent or transient narrow tracks in paired Green Bank spectrograms, and can
two BOINC clients reproduce the same ranked output from one frozen work unit?

The pilot uses Green Bank bank `blc21` of scans `0013` (target) and `0014`
(reference), acquired on 2025-12-18. Each scan has 279 integrations near 1.074 s.
The 65,536 channels span approximately 1876.468 to 2063.965 MHz, at 2.861 kHz
per channel. Each of 32 work units contains 2,048 frequency channels from both
scans. These intermediate-resolution data support a pipeline demonstration.
A sensitive search for Hz-wide emission needs a high-resolution product and a
dedrift comparison.

## Preprocessing and network

Take the natural logarithm of positive power. Subtract the median over each
32-channel block within each time integration. A channel with fewer than 90%
valid integrations is ineligible. Average the residuals into 12 time blocks and
take a 9-channel patch around each frequency. The network consumes the 108
values after scaling and clipping. One 48-unit ReLU layer and a sigmoid
produce each score. The model weights are fitted on CPU with minibatch gradient
descent and binary cross-entropy, using seed 42. A model file pins weights,
threshold and provenance. Each neural work unit embeds that model and its SHA-256.

Sample 256 channels from each 2,048-channel reference block. Exclude four
boundary channels on either side. Use block indices modulo five: 0–2 for
training, 3 for threshold calibration, 4 for evaluation. This holds out
frequency regions of the reference scan. Adjacent sampled patches within a
split can overlap.

Positive examples add synthetic narrow tracks to real reference backgrounds.
The injection changes one bin per time block over a total drift from −5 to +5
bins, at amplitudes between 0.06 and 0.26 natural-log power units. Most are
persistent; the remainder are intermittent. Unmodified reference patches act
as negatives. Set the threshold at the 99.5th percentile of scores from the
calibration backgrounds. Report evaluation injection recovery and reference
flag rate at that one threshold.

Score the target and comparison scans independently with the archived weights.
Flag target channels above the threshold and label same-frequency comparison
channels above the threshold. The score is a ranking statistic for the
injection task. The unmodified reference controls may contain interference or
astronomical emission.

## Reproduction

```bash
./seti-atlas fetch work/demo/source
OPENBLAS_NUM_THREADS=1 ./seti-atlas train \
  --reference work/demo/source/blc21_guppi_61027_17543_DIAG_3I_ATLAS_OFF_0014.rawspec.0002.h5 \
  --output work/demo/local-model.json
OPENBLAS_NUM_THREADS=1 ./seti-atlas demo --model work/demo/local-model.json --jobs 4
./seti-atlas gui --model work/demo/local-model.json
```

The [pilot results](pilot-results.json) report one seed. The full flagged-channel
tables are available for the [neural model](neural-flags.csv) and the
[exploratory PCA baseline](pca-baseline-flags.csv). The methods rank different
features and use separate score scales. The test injects artificial
patterns from the same family as training. Its recovery rate does not estimate
real-world sensitivity. Frequency blocks share a receiver and observing session,
and scores from nearby channels can be correlated. The next comparison needs
separate observing epochs, a classical dedrift baseline, systematic injection
over amplitude and drift, and a sensitivity analysis on high-resolution data.
The [original team analysis](https://seti.berkeley.edu/atlas/) reported no
candidate technosignature localized to 3I/ATLAS.
