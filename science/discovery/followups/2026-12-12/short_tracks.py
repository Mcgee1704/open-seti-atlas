"""Find short drifting excesses in each pointing, including non-repeating events."""

import numpy as np
from lines import MID, OFFSETS, normalize

RATES = np.arange(-40, 41) / 20
LENGTHS = (4, 8, 16)


def strongest(power, samples, df, dt):
    norm = normalize(power)
    norm -= np.median(norm, axis=0, keepdims=True)
    time = (samples + 0.5) * dt
    midpoint = (time[0] + time[-1]) / 2
    best = None
    for rate in RATES:
        shift = np.rint(rate * (time - midpoint) / df).astype(int)
        aligned = np.stack(
            [
                row[MID + OFFSETS[0] + delta : MID + OFFSETS[-1] + delta + 1]
                for row, delta in zip(norm, shift)
            ]
        )
        sums = np.vstack(
            [np.zeros((1, len(OFFSETS))), np.cumsum(aligned, axis=0, dtype=np.float64)]
        )
        for length in LENGTHS:
            if len(samples) < length:
                continue
            contiguous = (
                samples[length - 1 :] - samples[: len(samples) - length + 1]
                == length - 1
            )
            if not np.any(contiguous):
                continue
            scores = (sums[length:] - sums[:-length]) / np.sqrt(length)
            scores[~contiguous] = -np.inf
            row, col = np.unravel_index(np.argmax(scores), scores.shape)
            score = float(scores[row, col])
            if best is None or score > best["score"]:
                ref_offset = int(OFFSETS[col])
                event_mid = (time[row] + time[row + length - 1]) / 2
                best = dict(
                    score=score,
                    start_row=int(samples[row]),
                    duration_rows=length,
                    scan_midpoint_s=float(midpoint),
                    rate_hz_s=float(rate),
                    offset_bin_at_scan_midpoint=ref_offset,
                    midpoint_offset_hz=float(
                        ref_offset * df + rate * (event_mid - midpoint)
                    ),
                )
    return best
