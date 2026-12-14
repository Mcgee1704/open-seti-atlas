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

For the second strip use the following commands. Its own subdirectory contains both the results and the slice manifest, and its raw arrays go into a distinct cache.

```bash
python "$d/observe.py" "$w" --next
python "$d/rank.py" "$w" --next
python "$d/labels.py" "$w" --next
```
