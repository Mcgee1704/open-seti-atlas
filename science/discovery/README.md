# Discovery register

[Research guide](../README.md) · [Data and skill credits](../../RESEARCH-CREDITS.md#observations-and-reference-data)

Use this register to search for previously unrecognized features and revisit unexplained observations with new methods. Each record links to the telescope data and retains the original model assessment. Add dated follow-ups under the same candidate ID so others can see which hypotheses have been tested.

## Green Bank 3I/ATLAS · 2025-12-18

The [machine-readable register](gbt-0013.json) contains all 45 channels left unresolved by the [Field Station pilot](../field-station.md). The detector flagged 319 channels in target scan 0013. Its review classified 274 as possible interference. Each ID identifies one frequency channel in one data product. Adjacent channels can share a physical cause. Scores describe detector output and carry no calibrated probability of astronomical origin.

**Six-scan follow-up, 2026-12-12.** We tested each of the 45 channels in all three target pointings (0013, 0015, 0017) and all three reference pointings (0014, 0016, 0018). In **0 of 45 channels** did any scan meet the fixed-frequency persistence threshold. We reproduced the original four scans' recorded measurements and added 90 measurements from the two other target pointings. The six-scan check yielded no persistent exact-channel candidate. Transient features and tracks moving between channels remain open questions.

The test compares each channel's log power to neighboring channels 3–16 bins away in each time sample. Persistence requires robust contrast of at least six in at least 60% of valid samples. Channel spacing is about 2.86 kHz. The JSON includes per-scan measurements, archive URLs, SHA-256 digests, start times (MJD), original detector scores and the model identifiers. The detector field is its model SHA-256. The review label records the original assessment.

Breakthrough Listen reports no artificial emission localized to 3I/ATLAS. That published result provides the observing context. The 45 channel labels and the follow-up measurements are Open SETI Atlas results. [Observatory release and Green Bank study](https://seti.berkeley.edu/atlas/)

**Short-drift search, 2026-12-13.** Compare short-line recovery, reference false alarms and repeat observations with the published per-window fits. [Research report](followups/2026-12-13/README.md) · [Deutsch](followups/2026-12-13/DE.md) · [Machine-readable measurements](followups/2026-12-13/summary.json)

**One-hour discovery run, 2026-12-12.** Fine-resolution drift searches and a second receiver covered all 45 channels. The strongest original classifier response depends on a nearby receiver subband center. Murriyang observations from September and October provide checks of the same frequencies at another telescope. The report includes measured spectra, a visual guide to drift alignment, injection tests and a table with all 45 IDs. [Results and figures](followups/2026-12-12/README.md) · [Candidate table](followups/2026-12-12/candidate-summary.csv)

### Reproduce the check

From the repository root, install the base requirements and download the six original HDF5 files listed under `scans` in the register into one directory. The command checks each file digest and verifies every stored measurement.

```bash
PYTHONPATH=. .venv/bin/python science/discovery/recheck.py /path/to/observations
```

### Investigate a possible discovery

Pick a candidate ID and test a specific open question. For example, use the higher-frequency-resolution product to look for a drifting track near that channel, compare all target and reference pointings, and measure recovery on injected tracks. Record the frequency and time window searched, sensitivity, and plausible interference or instrumental explanations. Link the original data and relevant literature, and state precisely which conclusion each source supports.

Publish a dated follow-up through an issue or pull request with the ID, data digests, code or model revision, reproduction command, results and remaining uncertainty. Preserve negative results and earlier assessments. For a discovery claim, document the search for prior reports and seek independent reproduction and observational confirmation.

**2026-12-15 · Additional blc26 coverage.** Across 2,080 new windows, 536 target and 498 reference maxima crossed the search threshold. No target crossing repeated above threshold with fixed duration and slope. The one-integration detector recovered 75 of 512 weak injections versus 22 for the short filter. [Report and figures](followups/2026-12-15/README.md) · [Measurements](followups/2026-12-15/inventory.json) · [Machine-readable interpretation](followups/2026-12-15/interpretation.json)

**2026-12-16 · Fourth blc26 section complete.** The [follow-up](followups/2026-12-16/README.md) adds 1,632 windows in all six scans. The earlier target excess did not recur (433 target and 443 reference crossings). Two stationary lines appear in both directions. A 73-second track at 7164.236009 MHz remains unconfirmed. [Measurements](followups/2026-12-16/events.csv) · [Machine-readable assessment](followups/2026-12-16/interpretation.json) · [Wiki](https://github.com/Mcgee1704/open-seti-atlas/wiki/Driftspuren-2026-12-16)

**[17 December 2026 · Short drift search](followups/2026-12-17/README.md)** adds 832 windows in the fifth strip and tests the previous lead in 35 held-out ATA pairs. No new matching pair or independent confirmation was found. [Measurements](followups/2026-12-17/events.csv) · [Next blocks](followups/2026-12-17/inventory.json)

**[18 December 2026 · Completion of strip five](followups/2026-12-18/README.md)** adds 1,216 windows. Neither prior long track showed a target excess at the second telescope. [Measurements](followups/2026-12-18/events.csv) · [Interpretation](followups/2026-12-18/interpretation.json)

**[19 December 2026 · Sixth strip](followups/2026-12-19/README.md)** adds 2,048 windows and completes 14 truncated comparisons. A rising fit at 7181.664372 MHz awaits a held-out check. [Measurements](followups/2026-12-19/events.csv) · [Interpretation](followups/2026-12-19/interpretation.json)

**[20 December 2026 · Seventh strip](followups/2026-12-20/README.md)** tests 35 reserved ATA visits. The planned comparison did not confirm the rising track. An exploratory median difference warrants a new observing date. [Measurements](followups/2026-12-20/events.csv) · [Interpretation](followups/2026-12-20/interpretation.json)

**[26 December 2026 · Strip 9 complete](followups/2026-12-26/README.md)** compares 507 target crossings with 509 reference crossings across all 64 blocks and checks two short tracks at the Allen Telescope Array. [Measurements](followups/2026-12-26/events.csv) · [Assessment](followups/2026-12-26/interpretation.json)

**[23 December 2026 · Ninth strip](followups/2026-12-23/README.md)** tests short drifts, checks four receiver settings and revisits the frequency and timing sensitivity of two previous candidates. [Measurements](followups/2026-12-23/events.csv) · [Interpretation](followups/2026-12-23/interpretation.json)

**[22 December 2026 · Eighth strip complete](followups/2026-12-22/README.md)** adds the last six blocks and two reserved ATA comparisons. Four lines predicted from a spacing of about 54.253 kHz also appear in every Green Bank reference scan. [Predictions](followups/2026-12-22/prediction.csv) · [Measurements](followups/2026-12-22/events.csv) · [Interpretation](followups/2026-12-22/interpretation.json)

**[21 December 2026 · Eighth strip](followups/2026-12-21/README.md)** tests two fixed profiles at 35 reserved ATA visits each. Neither showed more top-four visits in the target beam. The July 30 session does not cover these frequencies. [Measurements](followups/2026-12-21/events.csv) · [Interpretation](followups/2026-12-21/interpretation.json)
