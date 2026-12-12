# What survived the follow-up of 45 candidate channels?

**12 December 2026 · Green Bank Telescope · 3I/ATLAS.** We followed all 45 channels from the [original candidate register](../../gbt-0013.json). No candidate met the recurring narrow-line test. The strongest lead from the original classifier, channel 514 at 2062.494278 MHz, has a measurable instrumental explanation. These are Open SETI Atlas measurements of public Breakthrough Listen observations from 18 December 2025. All 45 IDs remain available for future searches. [Results for each candidate (CSV)](candidate-summary.csv) · [Observatory release](https://seti.berkeley.edu/atlas/)

## A line that moves with the receiver grid

Channel 514 alone exceeded the original model threshold on all three target pointings and on none of the three references. We changed one model input at a time. Masking the nearby 2062.500000 MHz subband center brought the three target scores down from 0.358, 0.260 and 0.264 to 0.040, 0.038 and 0.033. The threshold was 0.259 (rounded). [Single-column experiment](neighbor.json) · [Model diagnostics plot](model-diagnostics.png)

A second receiver observed the same sky frequencies starting 76 minutes 31 seconds later. Its subband centers fall at different frequencies. We tested the six candidate neighborhoods with this same position relative to an L-band center, using six pointings per receiver. Each receiver showed persistent excess at its own centers in **36 of 36** comparisons. At the other receiver's center frequencies both yielded **0 of 36**, even allowing one neighboring channel. This supports an instrumental origin for the center lines and explains the model's dependence on one of them. The 36 measurements share one observing session. [Measurements behind the figure](receiver-centers.json) · [Instrument paper, Figure 10](https://seti.berkeley.edu/listen2019/BLdata2019.pdf)

![Measured spectra around the L and S receiver centers. Strong peaks occur along the diagonal, where the receiver and its frequency grid match.](receiver-centers.png)

## How we searched

```mermaid
flowchart TD
    A["45 original channel IDs"] --> B["Alternate target and reference pointings"]
    B --> C["Search fine spectra for drifting and curved lines"]
    B --> D["Check intensity bursts and periodic modulation"]
    B --> E["Shift normalization grid and mask individual model inputs"]
    C --> F["Reverse pointing roles and test injected tracks"]
    D --> G["Test on a later target and compare with reference events"]
    E --> H["Compare the same frequencies with the second receiver"]
    F --> I["Publish per-ID scores, controls and archive checksums"]
    G --> I
    H --> I
```

The example below illustrates how a moving line adds up when aligned along the correct drift rate. The line in this illustration was simulated.

![Synthetic demonstration of drift alignment on target and reference spectra](drift-method.png)

| Test on telescope data | Result |
|---|---|
| Constant drift from −4 to +4 Hz/s | 0 of 147,502,080 frequency/rate combinations passed in three targets with clean references. Reversing the pointing roles also yielded zero. |
| Slowly changing drift rate | 0 of 223,395,840 curved frequency tracks passed. Reversing roles also yielded zero. |
| Predict the final target/reference pair using the first four pointings | 0 of 45 passed. |
| Independent short events and periodic modulation | The strongest 24–97 s short-track score was higher in a reference (5.844) than in a target (5.428). No channel passed the periodic modulation check. |
| Second receiver, intermediate resolution | All 45 candidate frequencies were covered. No recurring target-only excess passed the drift screen. |
| Channel 514 at fine resolution, both receivers | 0 of 2,049,024 constant-drift tracks passed across all six targets and six references. [Scores and receiver-grid corrections](twelve-pointings.json) |
| Independent software check with turboSETI | 160 hit rows in the surrounding portions of the 270 excerpts. None started in the central 1024 bins under test. Hit rows may repeat a feature. |

![Measured target and reversed-pointing results for three track families](drift-screen.png)

## What the simulations tell us

A drift-aware search recovered 10 of 12 weak injected lines at amplitude 2 in measured backgrounds. A stationary-line search recovered 0 of 12. On six injected curved tracks the curved search recovered five and the straight search recovered zero. A revised classifier that masks the center bin and combines four normalization origins recovered **44 of 45** intermediate-resolution injections at 2% added power, compared with **8 of 45** for the original classifier at matched calibration percentiles. On held-out L-band reference controls it flagged one of 448 background positions, compared with three for the original. These are sensitivity checks for specified simulations. [Injection scores](injections.json) · [Classifier benchmark](patch-benchmark.json)

![Recovery rates for simulated signals added to measured backgrounds](injection-recovery.png)

Calibration mattered on the second receiver. Applying the L-band thresholds to S-band produced 44 of 45 flags after injection for the revised classifier, including three already flagged before injection. After recalibration on 640 S-band reference channels, both classifiers flagged just **1 of 45** at the same injection strength. The L-band sensitivity gain therefore needs validation on other observations. [S-band injections](second-receiver.json) · [S-band calibration](receiver-calibration.json)

## Coverage and open questions

The 45 central frequency windows cover about 128.75 kHz in a 187.5 MHz bank (0.069%). The fine data have 2.794 Hz channel spacing and 6.085 s integrations. Frequency tracks can extend into guard regions. Adjacent trials are correlated. The repeated-line screen requires a signal in all target scans. A signal outside the windows, below the tested sensitivity, or with a different time or frequency pattern can escape these tests. The measurements do not identify a message or establish an extraterrestrial source.

To contribute with any AI assistant, pick an ID from the CSV, reproduce its published baseline, then change one assumption. An example is to test intermittent drift tracks in a subset of target pointings and measure false alarms on held-out references. Submit the code, source file IDs, checksums, parameters, positive controls and per-candidate results in a linked follow-up. Keep the original result available for comparison. [Reproduction commands and method details](METHODS.md) · [Contribution guide](../../../../CONTRIBUTING.md)
