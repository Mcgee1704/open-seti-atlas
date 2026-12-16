"""Test weak, persistent power tracks in all three target pointings."""

import ctypes as ct
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from batch import checked_tasks, input_check
from pairs import SCANS
from single.bench import load

RATES = np.repeat(np.arange(-120, 121) / 400, 2)
PHASE = np.tile([0.0, 0.5], 241)
SINGLE = 1 / np.sqrt(49 * (1 + 1 / 3))
JOINT = 1 / np.sqrt(294)


def geometry(meta):
    if set(meta) != set(SCANS):
        raise ValueError("Wrong scans")
    h = [meta[s]["header"] for s in SCANS]
    if len({(a["tsamp"], a["foff"], a["fch1"], a["shape"][0]) for a in h}) != 1:
        raise ValueError("Different scan geometries")
    df = h[0]["foff"] * 1e6
    dt = h[0]["tsamp"]
    rel = (np.array([a["tstart"] for a in h]) - h[0]["tstart"]) * 86400
    rel -= rel[-1] / 2
    if not (
        (np.diff(rel) > 49 * dt).all() and df < 0 and dt > 0 and h[0]["shape"][0] == 49
    ):
        raise ValueError("Wrong spacing")
    return (rel[:, None] + (np.arange(49) - 24) * dt).ravel(), df, dt


def read(meta, folder, blocks):
    tasks = checked_tasks(meta, blocks)
    for i in range(0, len(tasks), 6):
        group = tasks[i : i + 6]
        if [x[0] for x in group] != list(SCANS):
            raise ValueError("Wrong scan order")
        arrays = [load(folder, t) for t in group]
        for j in range(32):
            for task, arr in zip(group, arrays, strict=True):
                input_check(arr[j], task[-1][j][1])
            yield group[0][1], group[0][-1][j][0], np.vstack([a[j] for a in arrays])


def normalize(x):
    if x.shape != (294, 1801) or not np.isfinite(x).all() or x.min() <= 0:
        raise ValueError("Bad power")
    z = x.astype("f4", copy=True)
    z -= np.partition(z, 900, axis=1)[:, 900, None]
    mad = np.abs(z)
    mad.partition(900, axis=1)
    scale = 1.4826 * mad[:, 900, None]
    if not (scale > 0).all():
        raise ValueError("Degenerate row")
    z /= scale
    return np.clip(z, -6, 6, out=z)


def kernels(geometry):
    t, df, dt = geometry
    path = t[None, :] * (RATES / df)[:, None] + PHASE[:, None]
    rounded = np.rint(path).astype("i4")
    start = 900 - 512 + rounded - 1
    if start.min() < 0 or start.max() + 1025 >= 1801:
        raise ValueError("Insufficient frequency margin")
    weights = np.zeros((*start.shape, 4), "f4")
    delta = np.arange(-1, 2) - (path - rounded)[:, :, None]
    sub = (np.arange(9) + 0.5) / 9 - 0.5
    k = np.mean(
        np.sinc(delta[:, :, :, None] - (RATES * dt / df)[:, None, None, None] * sub)
        ** 2,
        axis=3,
    )
    weights[:, :, :3] = k / np.linalg.norm(k, axis=2, keepdims=True)
    return start, weights


class Engine:
    def __init__(self, geom, work, *, repeat):
        if type(repeat) is not bool:
            raise TypeError("Select the statistic explicitly")
        self.repeat = repeat
        self.geom = geom
        self.start, self.weights = kernels(geom)
        work.mkdir(parents=True, exist_ok=True)
        so = work / "stack.so"
        subprocess.run(
            [
                "g++",
                "-O2",
                "-std=c++17",
                "-fPIC",
                "-shared",
                "-Wall",
                "-Wextra",
                "-I/opt/cuda/include",
                str(HERE / "device.cpp"),
                "-lOpenCL",
                "-o",
                str(so),
            ],
            check=True,
        )
        self.lib = ct.CDLL(str(so.resolve()))
        self.buf = np.empty((3856, 4), "f4")

        def arr(dtype, shape):
            return np.ctypeslib.ndpointer(dtype, shape=shape, flags="C_CONTIGUOUS")

        self.lib.prepare.argtypes = [
            ct.c_char_p,
            ct.c_int,
            arr(np.int32, (482, 294)),
            ct.c_int,
            arr(np.float32, (482, 294, 4)),
        ]
        self.lib.compute.argtypes = [
            arr(np.float32, (294, 1801)),
            arr(np.float32, (3856, 4)),
        ]
        if self.lib.prepare(
            (b"#define REPEAT 1\n" if repeat else b"")
            + (HERE / "stack.cl").read_bytes(),
            len(RATES),
            self.start,
            len(self.buf),
            self.weights,
        ):
            raise ValueError("GPU setup failed")

    def fit(self, x):
        z = normalize(x)
        if self.lib.compute(z, self.buf) or not np.isfinite(self.buf).all():
            raise ValueError("GPU scan failed")
        result = []
        for i in (0, 1):
            g = self.buf[:, i].argmax()
            h = g // 8
            col = int(self.buf[g, i + 2])
            if not 0 <= col < 1024:
                raise ValueError("Invalid column")
            idx = self.start[h, :, None] + col + np.arange(3)
            v = (
                (z[np.arange(294)[:, None], idx].astype(float) * self.weights[h, :, :3])
                .sum(axis=1)
                .reshape(6, 49)
                .sum(axis=1)
            )
            score = (
                (v[::2].max() - v[1::2].mean()) * SINGLE
                if i == 0
                else (v[::2].sum() - v[1::2].sum()) * JOINT
            )
            if i and self.repeat:
                score = (v[::2].min() - max(0.0, v[1::2].max() - 10.5)) / 7
            if abs(score - self.buf[g, i]) > 1e-4:
                raise ValueError("Maximum failed verification")
            result.append([score, RATES[h], col - 512 + PHASE[h]])
        return np.array(result)
