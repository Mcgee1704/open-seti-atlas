# Methods and reproduction

## Observations

The input list was frozen before this run. It contains all 45 unresolved channels from the Field Station review of scan 0013. All six pointings come from the same Green Bank observing session on 18 December 2025. Measurements in different resolutions share the original observation. The final target/reference pair tests predictions within this session. Confirmation at another epoch or observatory would supply independent evidence. [Original register](../../gbt-0013.json) · [Observatory release](https://seti.berkeley.edu/atlas/)

| Scan | Pointing | UTC start |
|---|---|---|
| 0013 | Target | 04:47:06 |
| 0014 | Reference | 04:52:23 |
| 0015 | Target | 04:57:41 |
| 0016 | Reference | 05:02:59 |
| 0017 | Target | 05:08:17 |
| 0018 | Reference | 05:13:34 |

The intermediate product (`0002`) has 279 integrations per scan at 1.07374 s and channels of 2861.02 Hz. The fine product (`0000`) has 49 integrations per scan at 6.08454 s and 2.79397 Hz channel spacing. Each fine scan spans 298.14 s. The first-to-last coverage including gaps is 1886.14 s. Frequency decreases with array index. Frequencies and drift rates refer to the telescope frame. Spectral powers do not preserve the phase of the radio-frequency electric field.

The six fine HDF5 objects total 63.65 GB. HTTP range requests used each object's ETag and returned content range to locate the relevant compressed chunks. The archived results give the original URL, header parameters and SHA-256 of the precise samples used. The digest covers contiguous little-endian float32 power in scan, time, frequency order. The online verifier decodes complete bitshuffle/LZ4 groups through HDF5. The local-file verifier reads the archive's original HDF5 datasets directly. The observatory's description explains both the file structure and the filterbank's center-bin spike. [Archive methods, Figure 10 and Table 3](https://seti.berkeley.edu/listen2019/BLdata2019.pdf)

## Coarse-channel diagnostics

The original classifier reads a nine-channel patch over time. Its background normalization uses adjacent blocks of 32 channels. We reproduced the original scan 0013 and 0014 model scores, shifted the normalization origin by 8, 16 and 24 channels and evaluated the same physical frequencies. In patches containing a subband center, a second score sets its normalized input column to the local baseline. The underlying telescope data stay intact. The ch514 experiment repeats this operation individually for all nine columns. These are tests of **model dependence**. [Four grid origins](coarse.json) · [Single-column experiment](neighbor.json)

The experimental ranking takes the median of the four scores after masking the center bin when present. Its threshold and the original model's comparison threshold were set separately at the 99.5th percentile of the same 448 controls in OFF 0014. These cover all 64 receiver subbands at the seven positions occupied by the candidates. We evaluated on OFF 0018. Simulated lines were injected into its 45 candidate positions, one at a time, before preprocessing. They vary in sub-channel position, drift and duration. Amplitude is the fractional added power relative to the local median. The statistic is recovery at a known channel. Unmodified reference scans may contain real interference. Selecting these phases from a prior pilot limits generalization to other frequencies and receivers. [Calibration, evaluation and injection scores](patch-benchmark.json)

A separate short-burst test compared each channel's log power to neighbors 3–16 channels away on either side. After removing the scan median and scaling by temporal median absolute deviation (MAD), we summed excesses over 1, 4 and 16 integrations. Each scan's best window was ranked against the best windows at the same receiver phase across the 64 subbands. This comparison accounts for the tested durations in both the candidate and the controls. [Burst ranks and times](bursts.json)

## Recurring fine-resolution tracks

Each candidate covers 1024 possible line frequencies at the central epoch, MJD 61027.21029017542. A hypothesis specifies the frequency there and a constant drift rate. The expected bin in each integration uses its midpoint timestamp and the signed channel spacing. The drift grid spans −4 to +4 Hz/s in steps of 0.0025 Hz/s. All 3201 rates and all 1024 offsets were tested in each of 45 windows. Adjacent templates are correlated.

1. For each integration take log power, subtract the median over the extracted frequency window and divide by 1.4826 times its MAD, with a scale floor of 0.000001. Clip to ±12.
2. Up to ±0.5 Hz/s, follow one fine bin through the scan in a 1801-bin extraction. Beyond that range, use a 4609-bin extraction and average an odd number of bins spanning the expected smear during an integration. The fast search uses widths 3, 5, 7 and 9.
3. At each drift rate add aligned samples within each scan. Center and scale those sums against the trial frequencies in the same scan using median and MAD. These scores are empirical contrasts.
4. A template passes if its score reaches six in **each of the three targets** and stays at or below three in **all references**, including the immediately adjacent bins. Rank by the weakest target minus any positive reference peak. Repeat with all target/reference roles swapped, and separately with zero drift as a baseline.

The normalized scoring window changes between the two drift ranges. A response close to their boundary merits rechecking in both windows. The screen assumes a linear track throughout the cadence. It has limited sensitivity to curved trajectories, intermittent emitters, lines wider than the tested templates and signals outside the selected frequency windows. [Slow tracks and baseline](lines.json) · [Fast tracks](fast-lines.json)

### Frozen prediction and short events

A separate test fits the best slow track using only scans 0013–0016. It freezes the frequency and rate before scoring 0017 against 0018. Triage requires both training targets and the validation target to score at least four, with all reference peaks at most three. For context, we shifted the validation frequency cyclically by the same 0–1023 bins in every candidate and compared the maximum validation contrast across the 45 windows. These shifts form a local comparison distribution whose interpretation depends on spectral structure. [Frozen predictions and shifted maxima](prediction.json)

The short-track search removes each fine bin's temporal median. Within each pointing it sums tracks over 4, 8 and 16 consecutive integrations, with drift from −2 to +2 Hz/s in steps of 0.05 Hz/s. It records the largest sum divided by the square root of the integration count. Each target scan can produce an event independently. The largest reference events provide a comparison for this exploratory screen. [Short-track measurements](short-tracks.json)

### Periodic intensity modulation

At each of the 45 intermediate-resolution channels we tested 2415 sinusoidal modulation frequencies corresponding to approximately 3–75 s periods. We removed the local spectral background, median-centered each scan, scaled by its temporal MAD and clipped to ±8. A joint sine/cosine fit to the first two targets fixed the period and phase. A free-phase fit in each reference provided a conservative interference comparison. The final target had to match the predicted phase. The same 4/3 screening thresholds and reversed pointing roles were evaluated. This test assumes stable modulation of the measured intensity in the selected channel. [Period fits and simulations](periodicity.json)

## Sensitivity checks

Narrow-line injections add a simulated sinc-squared response to real fine-resolution spectral power, integrated over five substeps in each time bin. Power scales with the robust scatter in that integration. We inject at off-grid frequencies and recover the highest-ranked passing track blind. To count as recovered, it must stay within two bins of the injected track throughout the sampled cadence. Every fourth candidate in increasing channel order was used for the slower-rate challenge (12 windows), and every eighth for the faster-rate challenge (six). A control injects the slow track at all six pointings. A 12-integration subset per scan tests how much the shorter observation reduces recovery. The tests reuse measured backgrounds and have small denominators. They describe the specified simulations. [Full slow-track challenges](injections.json) · [Temporal subsample](temporal-subsample.json) · [Fast-track challenges](fast-injections.json)

The periodicity test injected different stable periods and phases into all 45 candidate positions of the target scans. A recovery had to pass the screen and recover frequency to within two trial steps. We also injected the strongest modulation at all pointings to test the reference veto. [Modulation checks](periodicity.json)

## Reproduce

Run from the repository root with its pinned base requirements installed. The following example verifies all measured input samples and the slow-track result for one candidate using only the required archive ranges.

```bash
run=science/discovery/followups/2026-12-12
id=GBT-61027-blc21-0013-0002-ch6207
.venv/bin/python "$run/verify_lines.py" --archive --candidate "$id" --experiment slow
```

With the six original fine-resolution files in one directory, use `--directory /path/to/data` instead of `--archive`. Omit `--candidate` to verify every candidate in the selected experiment. Run `--help` for the experiment list.

For the intermediate product, download the six `0002.h5` files listed in the [register](../../gbt-0013.json) into the same local directory. These commands recreate the detector digest on the pilot setup and write fresh result tables.

```bash
run=science/discovery/followups/2026-12-12
data=work/demo/source
out=work/reproduce-2026-12-12
mkdir -p "$out"
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1
./seti-atlas train --reference "$data"/*OFF_0016*.h5 --output "$out/model.json"
for script in coarse neighbor patch-benchmark; do
  .venv/bin/python "$run/$script.py" "$data" "$out/model.json" "$out/$script.json"
done
for script in bursts periodicity; do
  .venv/bin/python "$run/$script.py" "$data" "$out/$script.json"
done
```

The [figure script](figures.py) renders the published PNGs from their JSON tables with NumPy and Matplotlib. The drift-method illustration uses synthetic data with a fixed seed.

## Additional searches and cross-checks

The curved-track search uses 48 nonzero second derivatives from −0.00012 to +0.00012 Hz/s² in steps of 0.000005. At the common epoch it tests 101 initial rates from −0.25 to +0.25 Hz/s, in 1024 frequency bins. The linear search and the curved search use the same target/reference score thresholds. The synthetic challenge integrates curved tracks across the time samples. [Curved measurements](curves.json) · [Implementation](curvature.py)

The second Green Bank cadence (S receiver, scans 0029–0034) overlaps all 45 physical frequencies across two recorder banks. For intermediate-resolution spectra we test 81 constant drift rates at nine starting offsets and require persistent excess above six robust units in at least 60% of integrations in every target, with reference vetoes detailed in the code. A distinct experiment measures spectra at the centers of both receiver grids. In each receiver we measure the closest bin and check both neighboring bins as a frequency-tolerance control. [Archive URLs, digests and scores](second-receiver.json) · [Persistence thresholds and code](second_receiver.py) · [Cross-grid measurement code](receiver_centers.py) · [Receiver-specific model calibration on S references](receiver-calibration.json)

For an independent software comparison we ran turboSETI 2.3.2 at S/N threshold 10 on 4096-bin local excerpts from each original candidate and pointing. We kept the artificial crop center unmasked. The central 1024 bins correspond to the candidate window. Search outputs near the crop edges, duplicate hits and guard-region hits must be interpreted in the context of these excerpts. There is a bright injected positive control. A separate benchmark uses the same twelve real backgrounds as the slow-track challenge, matching target hits to the injected track and checking references. [All reported hits and software versions](turboseti.json) · [Matched injections](turboseti-injections.json) · [Software authors](https://github.com/UCBerkeleySETI/turbo_seti)

Use the original six intermediate-resolution L files and the twelve S files listed in the JSON manifests. The model path below points to the one generated in the preceding example.

```bash
PYTHONPATH=. .venv/bin/python "$run/second_receiver.py" /path/to/s-files "$out/model.json" "$out/second-receiver.json"
PYTHONPATH=. .venv/bin/python "$run/receiver_centers.py" "$data" /path/to/s-files "$out/receiver-centers.json"
PYTHONPATH=. .venv/bin/python "$run/receiver_calibration.py" /path/to/s-files "$out/model.json" "$out/receiver-calibration.json"
.venv/bin/python "$run/verify_lines.py" --archive --candidate "$id" --experiment curvature
python "$run/catalog.py"
```

For channel 514 the twelve-pointing fine-resolution screen combines both receiver cadences at a single frequency epoch. It corrects the S receiver's fractional-bin offset (−0.559 Hz), tests 2001 rates from −0.5 to +0.5 Hz/s, and requires excess in each of six targets with all six reference vetoes. Retrieve and reproduce it with the following command. [Input archive and compressed chunk locations](second-zoom-sources.json) · [Result and extracted S-window digest](twelve-pointings.json)

```bash
.venv/bin/python "$run/twelve_pointings.py" --output "$out/twelve-pointings.json"
```

## Intermittent lines

A two-of-three screen relaxes the recurring-track rule. For each of 401 slow drift rates and 1024 frequency offsets the second-highest target score must reach six. Every reference veto (including adjacent bins) must stay at or below three. Repeat for all 20 ways to select three pointings from six. The genuine target assignment is 135, with the six scans numbered in time order. Reassignments are descriptive controls because time ordering and interference can break exchangeability. [Measurements](intermittent.json) · [Code](intermittent.py)

```bash
.venv/bin/python "$run/intermittent.py" --workers 2 --output "$out/intermittent.json"
```

## Moving-source prediction and the second observatory

We interpolated five-minute JPL Horizons observer range rates (quantity 20, km/s) to the integration midpoints using site coordinates. For a stable emitter moving with 3I/ATLAS, the first-order prediction is `f_other = f_GBT × (1 − v_other/c) / (1 − v_GBT/c)`. Positive range rates are receding. The JPL solution and exact requests are in the ephemeris snapshot. This is a coarse-frequency hypothesis across epochs, subject to emitter motion relative to the comet, changes of emitted frequency, model error and instrumental resolution. [Horizons API](https://ssd-api.jpl.nasa.gov/doc/horizons.html) · [Green Bank coordinates](https://greenbankobservatory.org/about/telescopes/gbt/) · [Australia Telescope National Facility coordinates](https://www.narrabri.atnf.csiro.au/ods/ODS_API_doc.pdf)

At Green Bank we sum standardized fine-resolution power along the single predicted drift for each frequency hypothesis. We record the maximum mean-target minus mean-reference contrast for each of the 20 choices of three target labels. Each maximum includes all 45 × 1024 frequencies, so the control receives the same search opportunity as the observed assignment. The label rank is descriptive.

For Parkes we read spectrum plane zero of the intermediate HDF5 product (four stored planes, channel spacing 2 kHz, integration 1 s). We measure the original frequency and the predicted one with three integer-bin offsets, −1, 0 and +1. For each time row we compare log power with neighboring bins 3–16 channels away on both sides. A passing track requires excess of at least six robust units in 60% of valid integrations in all targets at one consistent offset, and no persistent reference excess at any tested offset. We also reverse the pointing roles. The sample mode reads rows 0–15, 144–159 and 272–287 of each 300-row pointing. Each window has its own SHA-256 digest. Program outputs identify URLs, banks, times, row indices and frequency predictions. This comparison does not provide an absolute flux limit.

```bash
PYTHONPATH=. .venv/bin/python "$run/parkes.py" --workers 3 --output "$out/parkes-sample.json"
PYTHONPATH=. .venv/bin/python "$run/parkes.py" --workers 3 --all-rows --output "$out/parkes-full.json"
.venv/bin/python "$run/comet_track.py" --output "$out/comet-track.json"
```

For the 12 September Murriyang session pass `--sources "$run/parkes-september-sources.json"`. We selected the six consecutive alternating target/reference pointings ending at scan start MJD 60930 + 20594/86400. Earlier setup exposures are outside this comparison. [September input list](parkes-september-sources.json)

For input verification we independently retrieved all 45 wide Green Bank spectral windows and decoded the relevant samples using the standard HDF5 filter. All 45 matched both the wide and narrow SHA-256 values from the initial extraction. Across the nine published modes of `verify_lines.py` a rerun matched 300 candidate/experiment outputs. [Verification record](verification.json)

For the independent software check, create a Python 3.11 environment with turboSETI 2.3.2 and blimpy 2.1.4. The example uses the `uv` package manager. Both scripts fetch the candidate windows from the Berkeley archive. An existing verified 4609-bin NPY cache can be passed via `--cube-dir`.

```bash
uv venv --python 3.11 "$out/turbo-env"
uv pip install --python "$out/turbo-env/bin/python" turbo-seti==2.3.2 blimpy==2.1.4 numpy==1.26.4 scipy==1.13.1 'pandas<3' 'setuptools<81' hdf5plugin
"$out/turbo-env/bin/python" "$run/turbo_baseline.py" --headers "$data" --scratch "$out/turbo-work" --output "$out/turboseti.json"
"$out/turbo-env/bin/python" "$run/turbo_challenge.py" --headers "$data" --scratch "$out/turbo-work" --output "$out/turboseti-injections.json"
```

For either epoch, run `parkes_summary.py --input INPUT.json --output SUMMARY.json` on the per-pointing output. The October image and summary use all 300 one-second samples. September has a separate source list and candidate table. The `rows` field in every measurement records its actual sampling.
