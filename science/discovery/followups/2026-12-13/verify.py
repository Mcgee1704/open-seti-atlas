"""Cross-check archive windows against direct HDF5 reads and native fits against NumPy."""

import argparse
from pathlib import Path
import h5py
import numpy as np
from search import MID, OFFSETS, EXPANDED, HERE, read, write, file_digest, normalize
from matched import kernel, detect_shape
from parkes import ArchiveFile


def reference(arr, df, dt):
    z = normalize(arr)
    z -= np.median(z, axis=0, keepdims=True)
    rates, phases, starts, weights = kernel(len(z), dt, df)
    best = None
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
        prefix = np.pad(np.cumsum(spectra, axis=0), ((1, 0), (0, 0)))
        for d in EXPANDED:
            scores = (prefix[d:] - prefix[:-d]) / np.sqrt(d)
            j, k = np.unravel_index(scores.argmax(), scores.shape)
            v = float(scores[j, k])
            if best is None or v > best["score"]:
                best = dict(
                    score=v,
                    start_row=int(j),
                    duration_rows=d,
                    rate_hz_s=float(rate),
                    offset_bin_at_scan_midpoint=float(OFFSETS[k] + phases[i]),
                )
    return best


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--root", type=Path, required=True)
    a.add_argument("--library", type=Path, required=True)
    a.add_argument("--output", type=Path, required=True)
    o = a.parse_args()
    out = {}
    for band in ("C", "X", "Ci", "Xi"):
        man = read(
            HERE / ("samples.json" if band == "C" else f"samples-{band.lower()}.json")
        )
        scan = sorted(man)[2]
        header = man[scan]["header"]
        b = 36
        c = 16384
        arr = np.load(
            o.root
            / ("data" if band == "C" else f"data-{band.lower()}")
            / f"{scan}-{b}.npy",
            allow_pickle=False,
        )[c // 4096 - 1]
        with ArchiveFile(header["url"]) as f, h5py.File(f) as h:
            if f.source["etag"] != header["etag"]:
                raise ValueError("archive changed")
            d = h["data"]
            k = b * d.chunks[-1] + c
            for r in (0, len(arr) // 2, len(arr) - 1):
                np.testing.assert_array_equal(arr[r], d[r, 0, k - 900 : k + 901])
        df = header["foff"] * 1e6
        dt = header["tsamp"]
        native = detect_shape(arr, df, dt, o.library)
        numpy = reference(arr, df, dt)
        for field in native:
            np.testing.assert_allclose(native[field], numpy[field], atol=1e-8, rtol=0)
        out[band] = dict(
            window_id=f"{band}-b{b}-f{c}",
            scan=scan,
            direct_rows=[0, len(arr) // 2, len(arr) - 1],
            window_sha256=file_digest(arr),
            direct_hdf5_checks_passed=True,
            native=native,
            numpy=numpy,
        )
    write(o.output, out)
