# Reproduction and scope

Start at the repository root on Linux with Python, the project's NumPy, h5py and hdf5plugin requirements, Matplotlib, and g++. Use an empty local cache. The scripts use the [archived GBT spectra](https://bldata.berkeley.edu/ATLAS/GB_ATLAS/), and the [ATA two-beam observations](https://bldata.berkeley.edu/ATLAS/ATA_ATLAS/). The [protocol](protocol.md) fixes the choices. Array hashes cover uncompressed little-endian float32 powers in C order. Archive ETags identify the files used for range reads.

```bash
export PYTHONPATH="$PWD"
export OPENBLAS_NUM_THREADS=1
p=science/discovery/followups/2026-12-13
d=science/discovery/followups/2026-12-14
w=$(mktemp -d)
g++ -O3 -shared -fPIC "$p/matched.cpp" -o "$w/matched.so"
python "$p/s_repeat.py" --cache "$w/s-cubes" --library "$w/matched.so" --output "$w/s.json"
python "$d/complete_s.py" "$w/s-cubes"
python "$d/observe.py" "$w"
python "$d/rank.py" "$w"
python "$d/independent.py" "$w"
python "$d/profile.py" "$w"
python "$d/plot.py"
```

The live run resumed the 256 prior S slices. A clean run retrieves all 270. Compare the 24 samples of the four affected candidates in [s-samples.json](s-samples.json) and the [prior 41 complete sequences](../2026-12-13/s-evidence.json). For each candidate take the strongest L target shape fit, use its midpoint frequency and slope, choose the closest available duration and vary onset and frequency by up to two bins. [s-check.csv](s-check.csv) contains those forced scores. Its threshold is the previously frozen S search threshold. This conservative comparison has a smaller trial space than a free search.

## Processing

```mermaid
flowchart LR
  A[Archive ranges] --> B[Verify ETag and slice hash]
  B --> C[Log power and robust scaling]
  C --> D[Subtract temporal median per channel]
  D --> E[Fit drifting line over seven durations]
  E --> F[Compare with fixed threshold]
  F --> G[Retest in other pointings]
  B --> H[Check persistent lines before subtraction]
  H --> I[Rank target candidates]
  G --> I
  I --> J[Compare two simultaneous ATA beams]
```

Each C window tests 1,024 origins with two phases, slopes from −2 to +2 Hz/s in 0.05 Hz/s steps and 2, 3, 4, 6, 8, 12 or 16 integrations. The fitted slope grid is a search setting, not a measurement error. C-band event maxima use the same [15-tap template](../2026-12-13/matched.py) and [time sums](../2026-12-13/matched.cpp) as the prior survey. Overlapping margins support the drift fit. Only the cores count toward coverage. Scores are dimensionless search statistics. Correlated trials and terrestrial lines prevent a direct Gaussian significance interpretation. A blank comparison means the projected track left the available samples. Positive drift means increasing received frequency.

The [GBT study](https://seti.berkeley.edu/atlas/Breakthrough_Listen_Observations_of_3I_Atlas_with_the_GBT.pdf) provides observation context. Our transient windows and control comparisons have different selection rules and cannot be equated to its full-survey sensitivity. Fixed observed frequency across telescopes tests only one hypothesis. The relative line-of-sight motion may shift an astrophysical signal.

## Supplemental checks

For each label allocation, score a source maximum by the smaller of its score and the best other target score minus the strongest nonnegative reference score. Repeat for all maxima including below-threshold ones, retain the largest contrast, and rank the observed assignment against all 20 three-of-six assignments and eight within-pair swaps. Unequal interference conditions can violate exchangeability. Use the ranks descriptively.

```bash
python "$d/labels.py" "$w"
python "$d/observe.py" "$w" --extend
python "$d/rank.py" "$w" --extend
python "$d/labels.py" "$w" --extend
sed 's/std::array<int, 7> durations = {2, 3, 4, 6, 8, 12, 16}/std::array<int, 3> durations = {1, 2, 3}/' "$p/matched.cpp" > "$w/short.cpp"
g++ -O3 -shared -fPIC "$w/short.cpp" -o "$w/short.so"
python "$d/short.py" "$w"
```

The first set of 16 blocks and the other 48 blocks use separate output directories and the same cache, keyed by scan and block. The supplementary short-bank experiment uses only the first 16. The short events use the same spectral-shape kernel as the main study. For each injected trial the seed and amplitude reconstruct the exact synthetic power profile with [inject](../2026-12-13/search.py). A recovery requires strict threshold crossing, temporal intersection over union of at least one half and a maximum frequency error of two bins during the overlap. At equal scores the first template wins. For a single integration, neither a slope sign nor a sub-integration duration can be inferred from this fit.

## Supplemental replay

The archive slowed during the second and third strips. To reproduce the actual subsets, run the following commands. The coverage files describe the snapshot used for each selection. For a fresh replay use a clean working copy and cache, preserving the published JSON files. The replay compares freshly downloaded arrays and header metadata with the published manifests.

```bash
for strip in --next --third; do
    python "$d/partial.py" "$w" "$strip" --replay
    python "$d/rank.py" "$w" "$strip"
    python "$d/labels.py" "$w" "$strip"
    python "$d/independent.py" "$w" "$strip"
done
python "$d/short.py" "$w" --next
python "$d/uncertainty.py"
python "$d/independent.py" "$w" --extend
python "$d/edges.py" "$w"
python "$d/edges.py" "$w" --extend
python "$d/fast.py" "$w"
python "$d/fast.py" "$w" --extend
```

The same-day validation uses the subset of original block numbers available in the second strip. A paired bootstrap resamples whole recorder blocks 10,000 times and reports the 2.5th and 97.5th percentiles of the difference in detection fractions. This describes variation across sampled blocks, not across nights or observatories. The two higher-slope runs use the same seven durations as the main study and their own common threshold. Their coverage overlaps the main study in frequency.

## Candidate checks and interpretation

After the first 41 second-strip blocks, process the outstanding blocks separately. The replay of the pair uses the two preselected fits. The CSV gives one template-weighted normalized residual per integration and pointing. Sum each source segment and divide by the square root of its length to recover the original score. The source frequencies refer to the middle of each individual fitted segment. A grid coincidence is limited by the native 2.794 Hz bins and model choice.

```bash
for script in observe rank labels; do
    python "$d/$script.py" "$w" --next --remainder
done
python "$d/pairs.py" "$w"
python "$d/pair_profile.py" "$w" --next
python "$d/plot_pair.py"
python "$d/phase.py" "$w" --next
python "$d/doppler.py" "$w" --next
python "$d/independent.py" "$w" --next --pair
```

The pair search compares the strongest above-threshold peaks within the same 1,024-bin window, so a nearby pair straddling a boundary could be missed. The frequency and slope tolerances were chosen **after** inspection. Both events were selected from the same observation sequence. The split between targets and references is evaluated by reassigning whole scans. The Doppler comparison uses [archived JPL Horizons range rates](../2026-12-12/ephemeris.json) interpolated in time at the Green Bank site. Anchor the first-order radial Doppler factor to the fitted 0047 midpoint, hold the emitted frequency constant, and fit both durations along a local linear approximation for each scan. This model tests a specific trajectory and emission hypothesis. The recorder check reuses the 41 blocks of the second-strip snapshot. The ATA comparison uses the 0049 apparent receiver frequency and drift.

## Sensitivity checks and inventory

```bash
python "$d/independent.py" "$w" --next --remainder
python "$d/robustness.py" "$w" --next
python "$d/ata_shape.py" "$w" --next
python "$d/ata_trials.py" "$w" --next
python "$d/surrogate.py" "$w"
python "$d/summary_plot.py"
python "$d/coverage.py" "$w"
python "$d/inventory.py"
```

The rotations shift the 32 peak positions within each recorder block and strip by an independent random integer per scan, preserving within-window offsets and slopes. This conditional control asks how often the observed peaks align after relabeling windows. There are only 32 possible relative shifts for an individual pair. The chosen frequency, slope and coincidence rules were informed by the observations, so the resulting fraction is descriptive and cannot establish a global false-alarm probability.

For the July 8 ATA check compare all 41 scans, both beams, the entire permitted onset range and the two bracketing integration counts. Use positive simultaneous reference power in the normalized matched statistic as a penalty. Remove the scan with maximum target contrast and rerank against all 80 control positions. The additional sweep maximizes over 81 slopes for the candidate and every control, in both beam assignments. It reuses the same samples. The representative header survey covers one scan per filterbank day and one subband in each tuning, not the entirety of the public telescope archive.

The initial 16-block protocol was committed at ae63d40709f1548e72c42162c10baac77ffc63a2. The subsequent frequency extensions, secondary fits, pair checks and short-duration validation are exploratory. Each subset has its own sample manifest and per-scan scores. Reproduction starts with the dated code in this directory and the unchanged helper modules under 2026-12-13 and 2026-12-12 from repository revision 8e35d66682f3605607d52772c575ae3bd5a5b574. Use the same repository commit as the report when executing the complete recipe.

## Supplement after the pair comparison

Run the following last. The third-strip remainder flag restricts this supplement to blocks 9 through 11. The original pair controls retain their original scope.

```bash
for script in observe rank labels; do
    python "$d/$script.py" "$w" --third --remainder
done
python "$d/independent.py" "$w" --third --remainder --pilot
python "$d/inventory.py"
```
