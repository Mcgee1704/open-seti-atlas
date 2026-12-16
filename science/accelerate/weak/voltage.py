"""Coherent rechannelization on a complete, verified segment of channel zero."""

import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
from raw_channel import CHANNEL, ETAG, HEAD, RATE, URL, inspect, validated_index

SHORT = 2**20
CENTER = 137339


def load(folder):
    meta = validated_index(folder)
    if meta["url"] != URL or meta["etag"] != ETAG or len(meta["records"]) != 80:
        raise ValueError("Unexpected archive version or coverage")
    raw = np.empty((80, CHANNEL // 4, 4), "i1")
    for b, rec in enumerate(meta["records"], 1):
        block = (folder / f"ch0-{b:03}.dat").read_bytes()
        if inspect(block, b) != rec:
            raise ValueError("Header sequence or checksum failed")
        raw[b - 1] = np.frombuffer(block, "i1", offset=HEAD).reshape(-1, 4)
    return raw.reshape(-1, 4)


def iq(samples, pol):
    if pol not in (0, 1):
        raise ValueError("Unknown polarization")
    a = np.ascontiguousarray(samples[:, 2 * pol : 2 * pol + 2], dtype="f4")
    return a.view("c8").ravel()


def inject(x, indices):
    amp = 0.0015 * np.sqrt(np.mean(np.abs(x) ** 2, dtype=float))
    for i in range(0, len(x), SHORT):
        t = np.arange(i, i + SHORT) / len(x)
        for k in indices:
            x[i : i + SHORT] += amp * np.exp(2j * np.pi * k * t)


def spectra(samples, lines):
    n = len(samples)
    short = np.zeros(SHORT, "f8")
    fine = np.zeros(n, "f8")
    timing = {"short": 0.0, "long": 0.0}
    for pol in (0, 1):
        x = iq(samples, pol)
        if lines:
            inject(x, lines)
        t = time.perf_counter()
        a = np.fft.fft(x.reshape(-1, SHORT), axis=1)
        short += (np.abs(a) ** 2).mean(axis=0, dtype=float) / SHORT
        del a
        mid = time.perf_counter()
        a = np.fft.fft(x)
        fine += (np.abs(a) ** 2) / n
        del a, x
        timing["short"] += mid - t
        timing["long"] += time.perf_counter() - mid
    return short, fine, timing


def analyze(folder, out):
    t = time.perf_counter()
    samples = load(folder)
    n = len(samples)
    ratio = n // SHORT
    assert ratio == 40 and n == SHORT * ratio
    c = CENTER * ratio
    lines = [c - 5, c + 5]
    summary = {
        "file": URL,
        "etag": ETAG,
        "channel": 0,
        "blocks": [1, 80],
        "polarizations": 2,
        "bytes": samples.nbytes,
        "samples_per_polarization": n,
        "sample_rate_hz": RATE,
        "seconds_observed": n / RATE,
        "reference_bin_hz": RATE / SHORT,
        "fine_bin_hz": RATE / n,
        "ratio": ratio,
        "line_separation_hz": 10 * RATE / n,
        "read_verify_s": time.perf_counter() - t,
        "sha256": hashlib.sha256(samples).hexdigest(),
    }
    for key, tones in (("original", []), ("injected", lines)):
        short, fine, timing = spectra(samples, tones)
        band = fine[c - 19 : c + 20]
        peaks = sorted((np.argsort(band)[-2:] - 19).tolist())
        valley = 10 * np.log10(min(fine[lines]) / fine[c - 4 : c + 5].min())
        level = np.median(fine[c - 2048 : c + 2049])
        summary[key] = {
            "two_largest_offsets": peaks,
            "dip_db": float(valley),
            "resolved_test_pair": bool(peaks == [-5, 5] and valley >= 6),
            "fine_db_relative_to_local_median": (
                10 * np.log10(fine[lines] / level)
            ).tolist(),
            "short_peak_offset": int(np.argmax(short[CENTER - 3 : CENTER + 4])) - 3,
            "elapsed_s": timing,
        }
        np.savez(
            out / (key + ".npz"),
            short=short[CENTER - 4 : CENTER + 5],
            fine=fine[c - 180 : c + 181],
        )
        del fine, short
    summary["elapsed_s"] = time.perf_counter() - t
    (out / "voltage.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    analyze(args.folder, args.output)
