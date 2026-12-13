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

## Reproduce the extensions

The commands below assume the environment and variables from the first example. Some programs regenerate checked-in derived files next to their sources. Run in a fresh clone if you want to compare changes with Git. The original C/X manifests and sample digests are validated on archive retrieval. A local standard-HDF5 versus sparse-reader comparison checks exact equality at both telescope archives. The sparse reader can traverse compressed groups from either end of a chunk. It accepts a reverse boundary only when exactly one preceding group length reaches it, and falls back to forward decoding if needed. [Bitwise validation](sparse-validation.json)

```bash
python "$p/sparse_verify.py" --output "$w/tables/sparse-validation.json"
python "$p/s_headers.py" --output "$w/tables/s-headers.json"
python "$p/s_repeat.py" --cache "$w/s-cubes" --library "$w/matched.so" --output "$w/s-complete.json"
python "$p/murriyang.py" --cache "$w/pks" --library "$w/matched.so" --output "$w/pks-complete.json"
python "$p/repeat_tables.py" --root "$w"
python "$p/survey.py" --root "$w/survey" --library "$w/matched.so" --output-dir "$p"
python "$p/exchange.py" --root "$w" --events "$p/survey-events.csv" --anchors "$p/survey-exchange.csv" --output "$p/survey-exchange.json"
python "$p/recurrence.py" --root "$w" --events "$p/survey-events.csv" --output "$p/survey-recurrence.csv"
python "$p/masks.py" --dir "$p"
python "$p/ledger.py" --dir "$p"
python "$p/x_controls.py" --dir "$p" --root "$w"
python "$p/ledger.py" --dir "$p"
python "$p/physical.py" --dir "$p"
g++ -O3 -std=c++17 -fPIC -shared "$p/gaps.cpp" -o "$w/gaps.so"
python "$p/gaps.py" --root "$w/survey" --work "$w/gaps" --shape "$w/matched.so" --gaps "$w/gaps.so"
python "$p/gaps_verify.py" --root "$w" --shape "$w/matched.so" --gaps "$w/gaps.so" --output "$w/tables/gaps-verification.json"
python "$p/gaps_follow.py" --root "$w" --dir "$p"
python "$p/ata.py" --cache "$w/ata" --output-dir "$p"
python "$p/ata_prediction.py" --output "$w/tables/ata-ephemeris.json"
python "$p/ata_comet.py" --cache "$w/ata-comet" --output-dir "$p"
python "$p/ata_radial.py" --cache "$w/ata-comet" --dir "$p"
python "$p/ata_low.py" --cache "$w/ata-low" --dir "$p"
python "$p/survey_external.py" --root "$w" --cache "$w/survey-ata" --dir "$p"
python "$p/external_figures.py" --dir "$p"
python "$p/x_figures.py" --dir "$p"
```

The S receiver is the same GBT telescope and observing night. Murriyang and the ATA are different observatories and earlier epochs. The P-frame labels are `Pf` (fixed received frequency) and `Pc` (constant emitted frequency in the comet frame, first-order Doppler mapping). `cross-observatory.csv` refits the highest L target shape track of each ID in the other scans, allowing ±2 fine bins at the event midpoint and choosing the available duration nearest the original length in seconds. A cross-frame fit is descriptive, especially where native time resolution differs. `repeat-coverage.json` distinguishes complete cadences from individual recorded windows. The repeat summary fits its own reference thresholds using only windows with all six scans in the corresponding frame. Every S/October input slice has a digest in its evidence file. The archived [JPL request and velocities](../2026-12-12/ephemeris.json) set the Green Bank and Murriyang frame mapping.

For ATA experiments beam 0 is on the comet and beam 1 is offset. The independent study describes this dual-beam mode and the archive headers show the distinct declinations at equal time and right ascension. At every proposed event, compare the two beams in identical rows and frequency bins; the score is target minus the positive part of the offset-beam score. Each 81-frequency rank includes the chosen anchor and 80 adjacent control anchors. These ranks share measured spectra and are descriptive. All input observations, native dimensions, beam positions, timestamps and spectrum digests accompany each test. The July beam integration is 16.777216 s and the channel spacing is 1.9073486328125 Hz. The July comet prediction uses the ATA site published by the SETI Institute; the Horizons response is preserved. [ATA study, Section II](https://arxiv.org/html/2512.18142v2#S2) · [JPL ephemeris and exact request](ata-ephemeris.json)

The modified eight-row detector is assessed separately. Each independent-window comparison uses the same injected realization for the complete shape fit, the contiguous broadened fit and the six-of-eight broadened fit. Conditions share backgrounds. `gaps-injections.csv` specifies random seeds, missing rows, width, injection and fitted trajectory. `gaps-leads.csv` preserves actual threshold crossings by both specialized filters. `new-leads.csv` covers the full seven-duration shape filter in the two in-band datasets and their blind extensions. A raw threshold crossing, repeated crossing and final post-carrier assessment have distinct fields. The persistent-carrier check uses time medians before temporal subtraction, robust frequency-domain scaling from the central 1024 bins, triangular three-bin smoothing and tolerance ±2 bins. Its controls are the 81 fixed positions from −480 to +480 relative to the window center in steps of 12, dropping the closest to the candidate and then inserting the candidate itself.

## Candidate-directed checks

The extended C maximum and the two original L crossings have different follow-up selection histories. Read the corresponding protocols before interpreting their ranks. The held-out ATA experiment uses the remaining July scans after the six-scan pilot. The September experiment uses channel 28162 and a separate Murriyang epoch. These commands continue the extension workflow above.

```bash
python "$p/ata_holdout.py" --cache "$w/ata-holdout" --dir "$p"
python "$p/september.py" --root "$w" --dir "$p"
python "$p/recorder_phase.py" --root "$w" --dir "$p"
python "$p/inventory.py" --dir "$p"
python "$p/finish_report.py" --dir "$p"
```

The six-versus-35 July split was frozen after the pilot and before examining the reserved scans. Neither phase establishes an extraterrestrial origin. [Pilot selection](survey-ata-protocol.md) · [Reserved-scan protocol](survey-ata-holdout-protocol.md) · [September protocol](september-protocol.md)

For the S and Murriyang cadence-wide comparisons replace the input to `exchange.py` and `recurrence.py` in the commands above with `repeat-events.csv`; this yields `repeat-exchange.json`, `repeat-exchange.csv` and `repeat-recurrence.csv`. The [software versions](versions.json) identify the environment and previous analysis revision.

Regenerate the two-panel pilot-versus-holdout diagram from the two public event tables using `python "$p/holdout_figure.py" --dir "$p"`. Within each panel the maximum is taken over only that panel's scans; each frequency is given the same number of trials.
