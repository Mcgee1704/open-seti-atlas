# Weak lines in Green Bank power spectra and voltages

[Research guide](../../../science/README.md) · [Data and skill credits](../../../RESEARCH-CREDITS.md#astronomical-signal-hunter)

**16 December 2026 · Open SETI Atlas 0.5.0 · Daily search supplement**

Adding a coherent drift search to the original spectrum localized **1,045
of 4,096** artificial lines in a confirmation experiment, up from 61. The
combined list also flagged more simulated noise windows, **151 instead
of 95 out of 10,240**. The first-read benchmark for a checked 17-rate
export was 32.35–34.98 times faster than our NumPy implementation. The
goal of a 1,000-fold speedup for first analysis remains unmet.

[Aggregate measurements](measurements.json) · [Daily procedure](DAILY.md) ·
[Power and voltage protocol](PROTOCOL.md) · [Drift protocol](drift/PROTOCOL.md) ·
[GPU comparison plan](drift/compact/PLAN.md)

The chart uses a separate, entirely synthetic test for its upper panel.
Its lower panel shows the real-data benchmark with existing references.

![The independent simulation recovered 1,222 artificial lines with 145 noise flags. The compact GPU export took 4.34–4.40 seconds from disk.](comparison.svg)

## Two separate data products

The [Green Bank 3I/ATLAS archive](https://seti.berkeley.edu/atlas/) provides
integrated power spectra and complex voltages. These experiments use
different receiver chains, frequency bands and scans. A match between
their internal frequency indices has no astronomical meaning.

* **blc26** uses the [six-scan manifest](../../discovery/followups/2026-12-16/samples.json)
  for scans 0045–0050, blocks 13–63. The 1,632 window groups contain
  9,792 decoded power spectra with 49 time rows each.
* **blc23** uses [scan 0013](https://bldata.berkeley.edu/ATLAS/GB_ATLAS_raw/),
  channel 0, blocks 1–80 of the file pinned in [raw_channel.py](raw_channel.py).
  The 160 MiB payload contains 41,943,040 complex samples per polarization,
  with two polarizations and 8 bits per component. We skipped block zero.
  The input payload SHA-256 is
  `bb474f90b7b1a601ecae20ad32796d450ed1d7924323c01effc17ebf8e5991c4`.

### Persistent lines in the power spectra

A first test that summed the three target scans localized zero of 512
injections. A second trial on different blocks required a strong fit in
**each** target scan and penalized power in the three reference scans.
The grid covered 241 slopes from −0.30 to +0.30 Hz/s and two frequency
phases. The threshold was determined on separate simulated controls.

| Test on the second set of 512 injected tracks | Localized | Negative controls flagged out of 1,024 |
|---|---:|---:|
| Operational short-track search | 8 | 561 before interference vetting |
| Repeat statistic, standard cutoff | 267 | 21 |
| Repeat statistic, strict cutoff | 244 | 2 |
| Short tracks plus strict repeats | 244 | 561 before interference vetting |

The short-track criterion checks the ends of the fitted short segment.
Repeat localization requires agreement within one native bin at both ends
of the full sequence. All eight original localizations were also recovered
by the strict repeat test. Both strict control flags were already present
before vetting. The controls comprise 512 noise groups and 512 groups with
interference shared by target and reference. These counts do not estimate
a sky false-alarm rate. No track was recovered at the lowest amplitude
in the repeat trial (0 of 128).

On the 244 localized repeats, a finer fit reduced the median midpoint
error from 0.375 to 0.120 Hz. It made 29 estimates worse, so both
estimates remain available. On unmodified observations the strict rule
marked 12 groups. Each received a stationary reference-channel check.
No flag establishes an extraterrestrial source.

### Frequency resolution and drift in the voltages

Using the full 14.31656 seconds coherently changed the bin spacing from
2.79397 to **0.069849 Hz**, a factor of 40 at equal exposure. The longer
transform resolved two artificial stationary tones 0.69849 Hz apart.
The bin spacing alone cannot establish the resolution for arbitrary weak
sources. Integrated blc26 spectra cannot recover this phase information.

Each of the 17 phase corrections covers the full band. Rates range from
−0.078063 to +0.078063 Hz/s in complex baseband. The uncorrected plane
remains available separately. In each of 10,240 windows we divide the
largest power by its uncorrected window mean. Cutoffs for the original
and extra search are calibrated separately in the same 2,048 windows.
The priority rule tightens only the added threshold.

| Test with 4,096 off-grid lines each | No drift correction | Priority union | Full union |
|---|---:|---:|---:|
| First injections in recorded voltages | 276 | Not tested | 1,362 |
| New injections in other windows of the same recording | 61 | 145 | 1,045 |
| Independent synthetic channel | 141 | 214 | 1,222 |
| Noise flags for confirmation, out of 10,240 | 95 | 95 | 151 |
| Noise flags for the synthetic channel, out of 10,240 | 91 | 91 | 145 |

A successful localization requires agreement within one bin at both time
boundaries. In the confirmation trial the drift search alone would have
lost 21 original localizations. Its recovery fraction minus that of the
uncorrected search was +23.51 percentage points, with a descriptive 95%
bootstrap interval of +15.09 to +31.37 points across 16 shared drift
and offset groups. The combined list keeps both estimates. At 0.03% of
RMS voltage it localized only 9 of 1,024 confirmation injections and
16 of 1,024 synthetic injections. An independent observing day and
real interference controls are still needed.

The original recording gave 137 uncorrected flags, 218 combined flags
and 138 priority flags. A diagnostic subtraction of the constant voltage
term reduced the additional priority peak near DC by 43.9 dB. This
suggests an instrumental effect. The original measurements remain intact.

## Runtime and coverage

Tests used one i7-6700K, 32 GB RAM, a GTX 1060 with 6 GB and a rotating
SATA disk. The GPU computes every bin and returns the full uncorrected
spectrum, plus window summaries and every numerical crossing for the other
16 rates. This cut the return payload from 2,852,126,720 to 170,571,572
bytes. A near-threshold ambiguity or buffer overflow triggers a full
return. A third trial implementation failed the cutoff check and was
excluded.

| First read, seconds | NumPy CPU | Full GPU return | Compact GPU return |
|---|---:|---:|---:|
| Single spectrum, CPU first | 9.275 | 2.369 | — |
| Single spectrum, GPU first | 9.926 | 2.345 | — |
| 17 rates and checked export, CPU first | 140.381 | 9.264 | 4.340 |
| 17 rates and checked export, CPU last | 154.038 | 8.743 | 4.403 |

The single-spectrum timer ends with all powers in RAM. The export includes
input checks, OpenCL setup where applicable, verification against stored
references, both lists and a numerical summary. Network transfer, external
compilation and building the independent reference are excluded. Each run
started with zero input pages resident, checked with Linux mincore.
Firmware and metadata caches could remain warm. Two runs per method
give a limited view of variation. In the aggregate file, first_read.cold_s
lists CPU, GPU, GPU, CPU for the single spectrum, then CPU, full GPU,
compact GPU, compact GPU, full GPU, CPU for the checked export.

The GPU exports were byte-identical for both CSVs. The 3,499 numerical
crossings include all 191 from the original plane. These are positions
above ten times the respective mean power, not independent sources.
All 174,080 maximum positions and all review decisions agreed with the
CPU. All 1,044,480 window maxima on six additional validation inputs
matched the full GPU return. These checks cover the tested inputs and
thresholds. They cannot guarantee lossless detection for all observations.

With filesystem caching allowed, the compact export was 2.78–2.85 times
faster than the previous GPU export. With empty input page cache the
gain was 1.99–2.13 times. Neither factor can be multiplied by the
single-transform speedup. At 6.0 Gbit/s even the ideal transfer of
168,345,600 input bytes including headers takes 224.46 ms. A 1,000-fold
gain on the measured cold CPU times would allow at most 9.93 ms for a
single spectrum or 154.04 ms for the export. Lossless Zstandard storage
reduced the ideal read floor to 202.65 ms. Preparing the compressed copy
cost 4.18 s. The measured savings would repay that cost after about six
uncached reads. The bounds apply to these files on this one connection.

## What runs daily

The [daily procedure](DAILY.md) keeps the primary analysis and
[four-family survey](../classic/README.md) unchanged. It adds the strict
repeat list per eligible blc26 section and advances one blc23 voltage
channel per run when time permits. The integration replay reproduced all
1,632 groups and both reference diagnostics and review files in 64.63 s.
The channel-zero installation check took 16.87 s including compilation,
a fresh full GPU comparison and a fresh zero-drift CPU transform.
These replay times include different checks from the paired benchmark.
No new channel is counted for the installation test. No ranking model
filters these lists. The measurements do not compare runtime against
the historical SETI@home client.

## Reproduction

The [power and voltage instructions](REPRODUCE.md), [drift instructions](drift/README.md)
and [GPU export instructions](drift/compact/README.md) describe successive
experiments. Use the same input versions and completed local study folders.
After the three audits, regenerate the tables from the local artifacts.
The chart command works in a clean checkout with only the published
measurements and the Python standard library. The aggregation command
requires the private outputs.

```bash
s=science/accelerate/weak
python3 "$s/drift/compact/plot.py" "$s"
python3 "$s/aggregate.py" work/weak20261216 \
    work/weak20261216/integration/repeat work/weak-survey-v1/channel-00 \
    > work/recomputed-measurements.json
```

For the integration replay use the archived six-scan manifest and cache
with repeat_daily.py and the first call of daily_voltage.py in a fresh
state directory without the download flag. Timing values vary across runs.
Only source, aggregate tables and the evaluation are published here.
The raw files, individual review records, spectra and trained weights
stay local.
