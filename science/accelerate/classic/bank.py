"""Drift and spectral integration bank on contiguous blc26 power strips."""

import ctypes as ct
import math
import subprocess
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
WIDTHS = (1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128, 437)
FAMILIES = ("spike", "gaussian", "triplet", "periodic")
N = 33545
COL = 388
DT = 6.084537002666661
DF = -2.7939677238464355
FIELDS = ("score", "rate_hz_s", "offset_bins", "row", "scale_rows", "width_bins")
PERIODS = range(2, 13)
SEPARATIONS = range(2, 17)


def gaussian(s):
    k = np.exp(-0.5 * (np.arange(-2 * s, 2 * s + 1) / s) ** 2)
    return k / np.sqrt(k @ k - k.sum() ** 2 / 49)


def source():
    def lit(x):
        return f"{x:.12e}f"

    code = []
    for s in (1, 2):
        weights = gaussian(s)
        for t in range(2 * s, 49 - 2 * s):
            terms = [f"y[{t + i - 2 * s}]*{lit(x)}" for i, x in enumerate(weights)]
            code.append(f"g=fmax(g, {'+'.join(terms)}-mu*{lit(weights.sum())});")
    for d in SEPARATIONS:
        for t in range(49 - 2 * d):
            code.append(f"tri=fmax(tri,fmin(y[{t}],fmin(y[{t + d}],y[{t + 2 * d}])));")
    for d in PERIODS:
        for t in range(d):
            terms = [f"y[{i}]" for i in range(t, 49, d)]
            n = len(terms)
            code.append(
                f"pulse=fmax(pulse, ({'+'.join(terms)}-{n}*mu)*{lit(1 / math.sqrt(n - n * n / 49))});"
            )
    return (
        (HERE / "search.cl")
        .read_text()
        .replace("// GENERATED_TEMPLATES", "\n".join(code))
    )


def stitch(cube):
    if (
        cube.shape != (32, 49, 1801)
        or cube.dtype != "<f4"
        or not np.isfinite(cube).all()
        or cube.min() <= 0
    ):
        raise ValueError("Invalid input spectra")
    if not np.array_equal(cube[1:, :, :777], cube[:-1, :, 1024:]):
        raise ValueError("Overlapping samples differ")
    return np.concatenate([cube[0]] + [x[:, 777:] for x in cube[1:]], axis=1)


def normalize(strip):
    if strip.shape != (49, N) or not np.isfinite(strip).all() or strip.min() <= 0:
        raise ValueError("Invalid power strip")
    x = np.log(strip.astype("f8"))
    x -= np.partition(x, N // 2, axis=1)[:, N // 2, None]
    mad = np.abs(x)
    mad.partition(N // 2, axis=1)
    x /= np.maximum(1e-6, 1.4826 * mad[:, N // 2, None])
    z = np.clip(x, -12, 12).astype("f4")
    cols = z.T.copy()
    cols.partition(24, axis=1)
    z -= cols[:, 24]
    prefix = np.zeros((49, N + 1), "f4")
    np.cumsum(z, axis=1, dtype="f8", out=prefix[:, 1:])
    return prefix


def grid(mode):
    if mode not in ("adaptive", "dense"):
        raise ValueError(mode)
    rates = np.linspace(-50, 50, 31555) if mode == "dense" else np.empty(0)
    # Assign each extra slope to the closest integration-smear width.
    nearest = np.abs(np.abs(rates[:, None]) * DT / DF + np.array(WIDTHS)).argmin(axis=1)
    trials = []
    for i, w in enumerate(WIDTHS):
        edge = min(50, w * abs(DF) / DT)
        raw = np.unique(np.r_[np.linspace(-edge, edge, 49), rates[nearest == i], 0.0])
        raw = raw[np.argsort(abs(raw), kind="stable")]
        shift = np.rint(raw[:, None] * (DT / DF) * np.arange(-24, 25)).astype("i2")
        _, ix = np.unique(shift, axis=0, return_index=True)
        ix.sort()
        trials.append((raw, raw[ix], shift[ix]))
    return trials


def stride(w):
    return 2 ** max(0, int(math.log2(w)) - 1)


class Plan:
    def __init__(self, mode):
        trials = grid(mode)
        self.shifts = np.concatenate([t[2] for t in trials])
        self.rates = np.concatenate([t[1] for t in trials])
        self.begins = np.cumsum([0] + [len(t[1]) for t in trials[:-1]])
        jobs = []
        self.starts = []
        counts = []
        for i, (raw, rates, shift) in enumerate(trials):
            w = WIDTHS[i]
            step = stride(w)
            n = 1024 // step
            count = len(rates) * n
            assert np.max(abs(shift)) < N and count < 2**24 and rates[0] == 0
            edges = abs(shift[:, 0].astype(int))
            missing = 0
            for window in range(32):
                base = COL + window * 1024 + step // 2 - w // 2
                lo = np.maximum(0, (edges - base + step - 1) // step)
                hi = np.minimum(n, (N - w - edges - base) // step + 1)
                missing += int((n - np.maximum(0, hi - lo)).sum())
                self.starts.append(len(jobs))
                for k in range(0, count, 2048):
                    jobs.append(
                        (w, step, base, k, min(2048, count - k), self.begins[i], 0, 0)
                    )
            counts.append(
                {
                    "channels": w,
                    "step": step,
                    "nominal_rates": len(raw),
                    "paths": len(rates),
                    "valid_tracks": count * 32 - missing,
                    "unavailable_edges": missing,
                }
            )
        self.jobs = np.asarray(jobs, dtype="i4")
        self.starts = np.array(self.starts)
        self.summary = {
            "mode": mode,
            "nominal_rates": len(np.unique(np.concatenate([t[0] for t in trials]))),
            "low_hz_s": min(self.rates),
            "high_hz_s": max(self.rates),
            "dt_s": DT,
            "df_hz": DF,
            "bands": counts,
            "valid_tracks_per_strip": sum(a["valid_tracks"] for a in counts),
            "unavailable_edges_per_strip": sum(a["unavailable_edges"] for a in counts),
        }

    def open(self, work):
        work.mkdir(parents=True, exist_ok=True)
        so = work / "classic.so"
        subprocess.run(
            [
                "g++",
                "-std=c++17",
                "-O2",
                "-Wall",
                "-Wextra",
                "-fPIC",
                "-shared",
                "-I/opt/cuda/include",
                str(HERE / "device.cpp"),
                "-lOpenCL",
                "-o",
                str(so),
            ],
            check=True,
        )
        self.lib = ct.CDLL(str(so.resolve()))

        def array(dtype, shape):
            return np.ctypeslib.ndpointer(dtype, shape=shape, flags="C_CONTIGUOUS")

        self.lib.prepare.argtypes = [
            ct.c_char_p,
            ct.c_int,
            array(np.int16, self.shifts.shape),
            ct.c_int,
            array(np.int32, self.jobs.shape),
        ]
        self.buf = np.empty((len(self.jobs), 2, 4), "f4")
        self.lib.compute.argtypes = [
            array(np.float32, (49, N + 1)),
            array(np.float32, self.buf.shape),
        ]
        if self.lib.prepare(
            source().encode(), len(self.rates), self.shifts, len(self.jobs), self.jobs
        ):
            raise RuntimeError("Cannot initialize the extra OpenCL search")

    def search(self, prefix):
        if self.lib.compute(prefix, self.buf):
            raise RuntimeError("OpenCL search failed")
        scores = self.buf[:, 0]
        scores_max = np.maximum.reduceat(scores, self.starts, axis=0)
        if not np.isfinite(scores_max).all():
            raise ValueError("Invalid maximum")
        group = np.searchsorted(self.starts, np.arange(len(scores)), side="right") - 1
        args = np.minimum.reduceat(
            np.where(scores == scores_max[group], self.buf[:, 1], np.inf),
            self.starts,
            axis=0,
        ).astype(int)
        w, step, base, _, _, start, _, _ = self.jobs[self.starts].T[:, :, None]
        n = 1024 // step
        r = start + args // n
        left = base + (args % n) * step
        if np.any(r < start) or np.any(
            r >= np.r_[self.begins[1:], len(self.rates)].repeat(32)[:, None]
        ):
            raise ValueError("Invalid rate index")
        offset = (
            left + (w - 1) * 0.5 - 900 - 1024 * (np.arange(len(left)) % 32)[:, None]
        )
        idx = left[:, :, None] + self.shifts[r]
        if (idx < 0).any() or (idx + w[:, :, None] > N).any():
            raise ValueError("Track past edge")
        row = np.arange(49)
        y = prefix[row, idx + w[:, :, None]] - prefix[row, idx]
        chk, t, d = trace(y)
        if not np.allclose(chk, scores_max, rtol=3e-5, atol=2e-4):
            raise ValueError(
                f"Device and reference disagree by {np.max(abs(chk - scores_max))}"
            )
        result = np.stack(
            [
                scores_max / np.sqrt(w),
                self.rates[r],
                offset,
                t,
                d,
                np.broadcast_to(w, t.shape),
            ],
            axis=-1,
        )
        return (
            result.reshape(len(WIDTHS), 32, 4, len(FIELDS)).transpose(1, 0, 2, 3).copy()
        )


def trace(y):
    """Independently recover every winning template in double precision."""
    y = y.astype(float)
    v = y - y.mean(axis=-1, keepdims=True)
    scores = np.full(y.shape[:2], -np.inf)
    row = np.zeros_like(scores)
    scale = np.ones_like(scores)

    def replace(i, vals, d, offset=0):
        best = vals.max(axis=1)
        ok = best > scores[:, i]
        scores[ok, i] = best[ok]
        row[ok, i] = vals[ok].argmax(axis=1) + offset
        scale[ok, i] = d

    replace(0, y[:, 0], 1)
    for s in (1, 2):
        z = np.lib.stride_tricks.sliding_window_view(v[:, 1], 4 * s + 1, axis=1)
        replace(1, z @ gaussian(s), s, 2 * s)
    for d in SEPARATIONS:
        z = y[:, 2]
        replace(2, np.minimum(np.minimum(z[:, : -2 * d], z[:, d:-d]), z[:, 2 * d :]), d)
    for d in PERIODS:
        z = v[:, 3]
        fold = []
        for i in range(d):
            seq = z[:, i::d]
            n = seq.shape[1]
            fold.append(seq.sum(axis=1) / math.sqrt(n - n * n / 49))
        replace(3, np.stack(fold, axis=1), d)
    return scores, row, scale
