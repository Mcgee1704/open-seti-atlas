# Reproduce the short-track experiment

Run from the root of a clone of Open SETI Atlas. Requirements include the pinned Python dependencies, a C++17 compiler and matplotlib for drawing. Use a separate cache for each receiver bank. Original powers stay at Berkeley. The manifests list archive URLs, sizes, ETags, sample geometry and SHA-256 hashes of the contiguous little-endian float32 cutouts. The diagonal track slope is in received Hz/s. Signed frequency spacing is preserved. The epoch of the fitted offset is the scan midpoint. A row is one native time integration. Scores are dimensionless search statistics.

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt matplotlib
export PYTHONPATH="$PWD" OPENBLAS_NUM_THREADS=1
p=science/discovery/followups/2026-12-13
w=work/reproduce-short-drift
mkdir -p "$w/results" "$w/shapes" "$w/tables"
g++ -O3 -fopenmp-simd -std=c++17 -fPIC -shared "$p/matched.cpp" -o "$w/matched.so"
python "$p/search.py" L --work "$w/results"
python "$p/l_shape.py" --work "$w/shapes" --library "$w/matched.so"
for band in C X Ci Xi; do
  cache="$w/data-${band,,}"
  [[ "$band" == C ]] && cache="$w/data"
  python "$p/fetch.py" "$cache" --band "$band" --manifest "$w/manifest-$band.json"
  python "$p/search.py" "$band" --cache "$cache" --work "$w/results"
  python "$p/matched.py" "$band" --cache "$cache" --work "$w/shapes" --library "$w/matched.so"
done
python "$p/summarize.py" --work "$w/results" --shapes "$w/shapes" --output "$w/tables"
python "$p/operating_points.py" --dir "$w/tables"
python "$p/profile.py" --root "$w" --library "$w/matched.so" --summary "$w/tables/summary.json" --output "$w/tables/profile.csv"
python "$p/recurrence.py" --root "$w" --events "$w/tables/events.csv" --output "$w/tables/recurrence.csv"
python "$p/exchange.py" --root "$w" --events "$w/tables/events.csv" --anchors "$w/tables/exchange.csv" --output "$w/tables/exchange.json"
python "$p/verify.py" --root "$w" --library "$w/matched.so" --output "$w/tables/verification.json"
python "$p/waterfall.py" --root "$w" --dir "$w/tables"
python "$p/figures.py" --dir "$w/tables"
```

All calibrated comparisons apply strict greater-than thresholds to the maximum over drift, frequency, duration and start within one window/pointing. Shape templates also test two channel phases. The signal is first normalized in log power by robust per-row scatter, clipped, and each frequency's time median is removed. This can attenuate slow, lasting signals. A maximum in an OFF window is counted as a false alarm for this target-localization task. A maximum in an ON window can also arise from noise or interference. The first OFF is the calibration fold, and the two later OFF pointings are the validation fold. Wilson intervals in the summary describe window-level counts without accounting for same-pointing correlations. Paired block intervals resample eight frequency blocks; systematic uncertainty across other nights is unknown.

The [primary protocol](protocol.md), [shape extension](extension-protocol.md), [bandpass scope](bandpass-amendment.md), [different-profile challenge](profile-protocol.md) and [recurrence protocol](exchange-protocol.md) document the sequence of choices. The [archive cross-check](verification.json) compares standard HDF5 reads against the optimized decoder at three rows of one window per C/X bank, and an independent NumPy accumulation against the compiled filter for each of those windows. The baseline regression compares all 45 × 6 earlier L fits with [the prior records](../2026-12-12/short-tracks.json).

`events.csv` contains all fitted window maxima, `recurrence.csv` the same-frequency and continuous-drift fits for each ON threshold crossing (out-of-coverage rows are explicit). `exchange.csv` includes the six time-ordered forced scores at every shape anchor, with the six scans identified in `summary.json`. `injections.csv` records injection truth and fitted parameters. The 12 conditions in each window reuse one measured background, and strengths of each duration share a trajectory. `profile.csv` uses the middle OFF with a Gaussian profile, optionally dropping two rows. `operating-points.csv` includes both a retrospective equal-false-count comparison and calibration rotated to the middle OFF. The waterfall is rounded normalized power derived from the archive, with the exact reference frequency and fitted track in its compressed JSON. Full telescope files stay in the original archive.
