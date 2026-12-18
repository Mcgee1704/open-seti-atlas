"""Checked extension of the original dual-polarization voltage channel."""

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent.parent))
sys.path.insert(0, str(HERE.parents[2]))
from raw_channel import CHANNEL, ETAG, HEAD, RATE, URL, inspect, validated_index
from reference import GROUPS, WINDOW, N, digest

BINS = 125 * CHANNEL // 4
RATIO = BINS / N
WIDTH = BINS // GROUPS
T = BINS / RATE
RATES = np.arange(-40, 41, dtype="i4")
INDEX = "6cb0e465ab01beb624786226b892a9d6ee36670d4dd650d90eb3f1932c5c08fb"


def ensure(ok, why):
    if not ok:
        raise ValueError(why)


def read(p):
    return json.loads(p.read_bytes())


def load(old, extra):
    manifest = (extra / "index.json").read_bytes()
    ensure(digest(manifest) == INDEX, "Changed manifest")
    data = json.loads(manifest)
    records = data["records"]
    ensure(
        data["url"] == URL
        and data["etag"] == ETAG
        and len(records) == 125
        and records[:80] == validated_index(old)["records"],
        "Mismatched archives",
    )
    raw = np.empty((125, CHANNEL // 4, 4), dtype="i1")
    for b, rec in enumerate(records, 1):
        block = ((old if b <= 80 else extra) / f"ch0-{b:03}.dat").read_bytes()
        ensure(inspect(block, b) == rec, "Block validation failed")
        raw[b - 1] = np.frombuffer(block, "i1", offset=HEAD).reshape(-1, 4)
    raw.flags.writeable = False
    return raw.reshape(-1, 4)


def noise(seed, length=BINS):
    rng = np.random.default_rng(seed)
    x = np.empty((length, 4), dtype="i1")
    for start in range(0, length, N // 64):
        v = x[start : start + N // 64]
        v[:] = np.clip(np.rint(rng.normal(0, 32, size=v.shape)), -128, 127)
    return x


def inject(x, plan):
    # The same integer carriers repeat every N/64 samples. Fractional
    # frequency and drift continue in physical time beyond the prefix.
    size = N // 64
    ensure(len(x) in (BINS, 2 * BINS) and len(x) % size == 0, "Injection length")
    rms = np.sqrt(
        (x[:N].astype("f4") ** 2).mean(axis=0, dtype=float).reshape(2, 2).sum(axis=1)
    )
    waves = np.zeros((16, 2, size), dtype="c8")
    carrier = plan["target"] * WINDOW + plan["carrier"]
    for g in range(16):
        for pol in range(2):
            waves[g, pol, carrier[g] // 64] = (
                plan["amp"][g] * rms[pol] * np.exp(1j * plan["phase"][pol, g])
            )
            waves[g, pol] = np.fft.ifft(waves[g, pol], norm="forward")
    y = np.empty_like(x)
    for start in range(0, len(x), size):
        u = (np.arange(size, dtype="f8") + start) / N - 0.5
        t2 = u * u
        tones = np.zeros((2, size), dtype="c8")
        for g in range(16):
            phi = np.pi * (plan["units"][g] * t2 + 2 * plan["frac"][g] * u)
            p = np.empty(size, dtype="c8")
            np.cos(phi, out=p.real)
            np.sin(phi, out=p.imag)
            tones += waves[g] * p
        z = np.ascontiguousarray(tones.T).view("f4")
        y[start : start + size] = np.clip(
            np.rint(z + x[start : start + size]), -128, 127
        ).astype("i1")
    rng = np.random.default_rng(17123512)
    checks = [rng.integers(0, N, 32), rng.integers(N, BINS, 32)]
    if len(x) > BINS:
        checks.append(rng.integers(BINS, len(x), 64))
    for i in np.concatenate(checks):
        u = i / N - 0.5
        turns = (
            carrier * i % N / N
            + plan["frac"][:, None] * u
            + 0.5 * plan["units"][:, None] * u**2
        )
        a = np.sum(
            plan["amp"] * np.exp(1j * (2 * np.pi * turns + plan["phase"])), axis=(1, 2)
        )
        expected = x[i] + (a * rms).view("f8")
        ensure(
            np.array_equal(np.clip(np.rint(expected), -128, 127), y[i]),
            "Invalid synthesis",
        )
    return y
