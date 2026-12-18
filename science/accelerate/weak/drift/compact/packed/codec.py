"""Lossless archive experiment for a fixed, independently checked raw segment."""

import ctypes as ct
import struct
import subprocess
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from compression import zstd
from input_order import EXPECTED
from raw_channel import CHANNEL, HEAD, LENGTH, inspect, validated_index
from reference import digest

MODES = ("verbatim", "zstd", "prediction")
PREFIX = struct.Struct("<8sBB")
MAGIC = b"SETIraw1"
SIZE = struct.Struct("<I")
TRAIN = 8
N = 80
LAGS = 8
PARAMETERS = LAGS * 4 * 2


def check(ok, why):
    if not ok:
        raise ValueError(why)


def build(tmp):
    lib = tmp / "residual.so"
    subprocess.run(
        [
            "g++",
            "-std=c++17",
            "-Wall",
            "-Wextra",
            "-O3",
            "-march=native",
            "-shared",
            "-fPIC",
            str(Path(__file__).with_name("residual.cpp")),
            "-o",
            str(lib),
        ],
        check=True,
    )
    fn = ct.CDLL(str(lib.resolve())).residual
    fn.argtypes = [
        ct.c_char_p,
        ct.c_void_p,
        ct.c_size_t,
        np.ctypeslib.ndpointer(np.int16, 2, (LAGS, 4), flags="C_CONTIGUOUS"),
        ct.c_int,
    ]
    fn.restype = ct.c_int
    return fn


def predict(fn, raw, weights, decode=False):
    check(
        type(raw) is bytes and len(raw) >= 32 and len(raw) % 4 == 0, "Invalid samples"
    )
    out = ct.create_string_buffer(len(raw))
    check(fn(raw, out, len(raw), weights, int(decode)) == 0, "Predictor error")
    return out.raw


def train(samples):
    gram = np.zeros((4, LAGS, LAGS))
    rhs = np.zeros((4, LAGS))
    for raw in samples:
        x = np.frombuffer(raw, dtype=np.int8).reshape(-1, 4).astype(float)
        for k in range(4):
            rows = np.lib.stride_tricks.sliding_window_view(x[:, k], LAGS + 1)
            lag = np.ascontiguousarray(rows[:, :-1][:, ::-1])
            gram[k] += lag.T @ lag
            rhs[k] += lag.T @ rows[:, -1]
    fits = np.linalg.solve(gram, rhs[:, :, None])[:, :, 0].T
    fixed = np.rint(fits * 4096)
    check(
        np.isfinite(fixed).all() and (abs(fixed) <= 32767).all(),
        "Weights outside Q12 range",
    )
    return np.ascontiguousarray(fixed, np.int16)


def header(mode, weights):
    return PREFIX.pack(MAGIC, MODES.index(mode), N) + (
        weights.astype("<i2").tobytes() if mode == "prediction" else b""
    )


def encode(block, mode, weights, fn):
    check(mode in MODES and len(block) == LENGTH, "Input layout")
    if mode == "prediction":
        block = block[:HEAD] + predict(fn, block[HEAD:], weights)
    payload = block if mode == "verbatim" else zstd.compress(block, level=1)
    return SIZE.pack(len(payload)) + payload


def decode(payload, mode, weights, fn):
    check(mode in MODES and 0 < len(payload) <= 2 * LENGTH, "Bad payload")
    if mode == "verbatim":
        data = payload
    else:
        dec = zstd.ZstdDecompressor(
            options={zstd.DecompressionParameter.window_log_max: 22}
        )
        data = dec.decompress(payload, max_length=LENGTH + 1)
        check(dec.eof and not dec.unused_data, "Extra or unfinished frame")
    check(len(data) == LENGTH, "Incorrect decoded length")
    if mode == "prediction":
        data = data[:HEAD] + predict(fn, data[HEAD:], weights, True)
    return data


def take(stream, n):
    data = stream.read(n)
    check(len(data) == n, "Unexpected end of packed data")
    return data


def read_header(stream, mode):
    check(
        PREFIX.unpack(take(stream, PREFIX.size)) == (MAGIC, MODES.index(mode), N),
        "Wrong archive header",
    )
    if mode == "prediction":
        return (
            np.frombuffer(take(stream, PARAMETERS), "<i2")
            .astype(np.int16)
            .reshape(LAGS, 4)
        )
    return None


def restore(folder, path, mode, fn):
    records = validated_index(folder)["records"]
    check(
        [r["block"] for r in records] == list(range(1, N + 1)), "Unexpected input order"
    )
    raw = np.empty((N, CHANNEL), np.int8)
    with (
        path.open("rb", buffering=0) as stream,
        ThreadPoolExecutor(max_workers=3) as pool,
    ):
        weights = read_header(stream, mode)

        def receive(payload, i):
            block = decode(payload, mode, weights, fn)
            check(inspect(block, i + 1) == records[i], "Block verification failed")
            raw[i] = np.frombuffer(block, dtype=np.int8, offset=HEAD)

        pending = deque()
        for i in range(N):
            (n,) = SIZE.unpack(take(stream, SIZE.size))
            check(0 < n <= 2 * LENGTH, "Invalid length")
            pending.append(pool.submit(receive, take(stream, n), i))
            if len(pending) >= 6:
                pending.popleft().result()
        check(not stream.read(1), "Trailing bytes")
        for job in pending:
            job.result()
    raw.flags.writeable = False
    actual = digest(raw)
    check(actual == EXPECTED, "Complete channel mismatch")
    return raw.reshape(-1, 4), actual
