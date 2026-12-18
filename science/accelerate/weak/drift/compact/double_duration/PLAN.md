# A second coherent interval on the same scan

Exploratory plan, fixed before scoring the longer series. Append 125 checked
blocks from the same coarse channel of the same observation. Require contiguous
packet positions, matching acquisition parameters and byte-identical prefixes
for the recording, three quantized Gaussian controls and two injection trials.
Preserve all earlier flags, tracks and priorities. The daily search is unchanged.

Double the coherent time from 125 to 250 blocks. Use unpadded Fourier
transforms. As a resolution check, add two equal stationary complex tones to
the first polarization of the recording, separated by two new bins (one old
bin), at four relative phases spaced by 90 degrees. Place the lower tone at
one eighth of the sampling rate, with amplitude 0.01 times the prefix RMS
per tone. Use floating addition to isolate the Fourier response, separate
from requantized blind injections. Require two local maxima and an intervening
bin at least 6 dB below the weaker peak. Compare both lengths on the same
prefix and report failures. This tests that spacing and those phases only.

Seed each of 10,240 windows with both earlier maxima (native and shifted)
from the 81-rate, 125-block search, even below threshold. Project a midpoint
bin k and rate r to 2k + r and 4r in the new coordinates. Search offsets
from -3 to 3 on both axes at each seed, restricted to the original window
and rates -160 through 160. Use a single transform per polarization,
unit-energy, truncated chirp convolutions of radii 512 and 1024, and the
unshifted zero-rate mean power of each 12,800-bin window. Accept only
matching winners and take the smaller score. Count disagreements. Check
selected sky estimates with direct time-domain sums. This local refinement
cannot establish completeness over the full grid.

An additional flag must pass a strict ideal white-noise union bound of
0.01 over the whole 321-rate family, with cutoff rounded up to eight
decimal places. Include both truncations through the requirement that both
pass. Also evaluate a separate fit in originally flagged short windows.
Report changes in control counts, recording counts and off-target counts.
Compare retained estimates against the augmented set on the same 4,096
tracks per trial and the same 1,024 weakest tracks. Require one estimate
to match both endpoints to within a bin at each scoring horizon (80, 125
or 250 blocks). Report descriptive 95% resampling intervals over the 16
signal groups. These reused injections cannot establish independent power.
Do not promote a change automatically or attribute the signal origin.
Keep raw samples, weights and individual tracks local. Measure additional
processing costs separately from the original 33-rate benchmark.
