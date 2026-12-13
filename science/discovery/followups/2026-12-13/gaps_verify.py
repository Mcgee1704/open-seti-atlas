"""Verify both native eight-row maxima against a direct NumPy implementation."""

import argparse
from pathlib import Path
import numpy as np
from search import HERE, OFFSETS, read, write, file_digest
from recurrence import series
from gaps import broad_kernel, detect


def direct(arr, dt, df):
    z = series(arr)
    rates, phase, starts, weights = broad_kernel(len(z), dt, df)
    best = {}
    for i, rate in enumerate(rates):
        spectra = np.stack(
            [
                np.lib.stride_tricks.sliding_window_view(
                    row[k : k + len(OFFSETS) + 14], 15
                )
                @ w
                for row, k, w in zip(z, starts[i], weights[i])
            ]
        )
        seq = np.lib.stride_tricks.sliding_window_view(spectra, 8, axis=0)
        for label, scores in [
            ("broad8", seq.sum(axis=-1) / np.sqrt(8)),
            (
                "best6of8",
                np.partition(seq, 2, axis=-1)[:, :, 2:].sum(axis=-1) / np.sqrt(6),
            ),
        ]:
            t, c = np.unravel_index(scores.argmax(), scores.shape)
            v = float(scores[t, c])
            if label not in best or v > best[label]["score"]:
                best[label] = dict(
                    score=v,
                    start_row=int(t),
                    duration_rows=8,
                    offset_bin_at_scan_midpoint=float(OFFSETS[c] + phase[i]),
                    rate_hz_s=float(rate),
                )
    return best


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--root", type=Path, required=True)
    a.add_argument("--shape", type=Path, required=True)
    a.add_argument("--gaps", type=Path, required=True)
    a.add_argument("--output", type=Path, required=True)
    o = a.parse_args()
    out = {}
    for band, scan in [("Ci", "0048"), ("Xi", "0064")]:
        man = read(HERE / f"samples-{band.lower()}.json")
        h = man[scan]["header"]
        arr = np.load(
            o.root / f"data-{band.lower()}" / f"{scan}-36.npy", allow_pickle=False
        )[2]
        df = h["foff"] * 1e6
        dt = h["tsamp"]
        native = detect(arr, df, dt, o.shape, o.gaps)
        reference = direct(arr, dt, df)
        for m, fit in reference.items():
            for field, value in fit.items():
                np.testing.assert_allclose(value, native[m][field], rtol=0, atol=1e-8)
        out[band] = dict(
            window_id=f"{band}-b36-f12288",
            scan=scan,
            sha256=file_digest(arr),
            direct=reference,
            native={m: native[m] for m in reference},
        )
    write(o.output, out)
