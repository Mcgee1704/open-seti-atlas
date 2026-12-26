# A blind search for repeated modulation in Green Bank voltages

26 December 2026 · Experimental measurement, no detection claim

The two pointing groups showed **three filtered crossings each in 240 frames**. We found no excess in the first group. Equal counts cannot establish a common source. This test supports running a complementary diagnostic. It does not justify an automatic candidate alert.

| Provisional pair | Frames per direction | Raw first / control | Filtered first / control | Recovered injections |
| --- | ---: | ---: | ---: | ---: |
| 13 / 14 | 120 | 1 / 3 | 2 / 2 | 120 / 120 |
| 15 / 16 | 120 | 0 / 1 | 1 / 1 | 120 / 120 |
| Combined | 240 | 1 / 4 | 3 / 3 | 240 / 240 |

The control fraction is 1.25%. A descriptive 95% Wilson interval assuming independent frames is approximately 0.43–3.61%. Adjacent frames and simultaneous channels can be correlated. Only two pointing pairs were tested. The point estimate passes the predeclared 2% gate, but the true rate may exceed it. The raw and filtered cutoffs differ. The raw and filtered counts are separate diagnostics.

## Measurement

[Breakthrough Listen GBT archive](https://bldata.berkeley.edu/ATLAS/GB_ATLAS_raw/) · blc23 · MJD 61027 · file 0000 of scans 13–16 · zero-based block 1. Block 0 reported 16,383 packets instead of 16,384. The first and second pointing coordinates in degrees were (162.742, 6.6859) and (162.733, 7.1956), then (162.722, 6.6811) and (163.735, 6.6944). They are sequential, not simultaneous. The names ON and OFF in code denote order and control role. No ephemeris association was verified. The recorded subband is centered at 1595.21484375 MHz. Adjacent coarse channels 1 and 2 have signed bandwidth −2.9296875 MHz each.

Each channel provides simultaneous signed 8-bit components interpreted as Xr, Xi, Yr, Yi. At 2,929,687.5 samples/s, 8,192 samples span 2.796 ms. Delays 1–4,096 span approximately 0.341–1,398.101 microseconds. The two observables are log(1 + X + Y) and (X − Y)/(X + Y), where X and Y are feed powers. The second is sensitive to receiver imbalance and is not calibrated sky polarization.

```mermaid
flowchart LR
 A[Two pointings] --> B[Verify headers and byte ranges]
 B --> C[Raw samples]
 B --> D[16-tap predictor from control]
 D --> E[Filter both streams]
 C --> F[Two observables]
 E --> F
 F --> G[All linear delays via padded FFT]
 G --> H[Compare peaks and controls]
 H --> I[Keep for independent review]
```

Mean-center each series. Divide each overlapping dot product by population variance times the square root of the overlap length. Keep signed scores and compare absolute maxima. The predictor uses pooled component autocovariances. Residuals are rounded and clipped to signed bytes. No pair exceeded the exploratory 0.10 covariance mismatch gate. Mild mismatches can pass this check. Shared interference and receiver structure can mimic repetition. The control direction also supplies the predictor, so it is not an independent validation of the filter. A separate epoch, a different station and interference checks remain necessary. No narrowband drift or DC-origin test was performed here.

The gain injection copies a 2,048-sample binary sequence at lag 3,072, with opposing ±55% changes in feed power. All 240 strong injections were recovered at the exact lag. Recovery at this strength does not measure sensitivity to weak transmitters. The [synthetic controls](synthetic/validation.json) include a complete failure under a severe transfer mismatch. See [Harp et al.](https://arxiv.org/abs/1506.00055) for prior SETI autocorrelation work.

## Reproduce the test

Use Linux with NumPy, Python 3, g++, OpenMP and [FFTW](https://github.com/FFTW/fftw3) double and thread development libraries. Keep the work directory private. The download checks archive versions and ranges. The analysis verifies all 12 input digests against [pins.json](pins.json).

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
bash build.sh build
export DELAY_LIB="$PWD/build/delay.so"
python -m unittest discover -s . -v
python archive.py build/frames
python real.py build "$DELAY_LIB" > build/summary.json
diff -u out.json build/summary.json
gcc -O3 -fopenmp-simd edge.c -lm -o build/edge
for f in build/*.raw; do build/edge 8192 < "$f" > "${f%.raw}.bin"; done
python confirm.py build
```

The audit used a separate low-power x86-64 host for the last loop. Its direct sums and packed complex FFT agreed with the PC FFTW reference at all 262,144 checked values, with maximum absolute error 5.64e-14 and matching peak positions. This covers the first frame of each pair and channel on both pointings, before and after filtering. It does not cover every lag in every frame. For cross-builds targeting the older CPU, use gcc with -nostartfiles -march=x86-64 -mtune=silvermont and include start.S before edge.c on Linux x86-64 with glibc.

[Acceptance protocol](PROTOCOL.md) · [Counts](out.json) · [Score comparison](confirmed.json) · [Worker replay](replay.json) · [Interpretation](interpretation.json)

The background worker runs one paired block per invocation with no injection. It checks system health, reduces its duty cycle when busy, and saves local peaks and provenance atomically. The first scheduled scope covers blocks 1–127 and channels 1–63 in the same four files. Only channels 1 and 2 in block 1 were validated in the pilot. Later results are exploratory. Existing drift rankings remain unchanged. The worker expects a local health adapter named probe with stats() and health() in milliseconds, a mounted data volume, and an edge executable beside survey.py. Raw recordings, individual scores, system configuration and live service metrics stay private.

The [synthetic benchmark](synthetic/n21.json) compared one direct pass with five FFT timings on 2,097,152 synthetic samples. Its 1,438× ratio applies only to that calculation. No such speedup was measured on the sky survey.

For the independent replay, run `python verify_worker.py WORKER_JSON build/private.json` with the worker output from pair 13/14, channel 1, block 1. Its four input hashes and all 240 peak magnitudes and positions matched the PC within tolerance. The worker keeps only the winning peak of each joint diagnostic per frame. The pilot used 15-minute intervals after each completed invocation, with randomized delay and resource checks.
