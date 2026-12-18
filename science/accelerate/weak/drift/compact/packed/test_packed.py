"""Check reversible coding, malformed frames and an independent 33-rate reference."""

import io
import tempfile
import unittest
from pathlib import Path

import numpy as np
from codec import (
    HEAD,
    LENGTH,
    MODES,
    build,
    decode,
    encode,
    header,
    predict,
    read_header,
    take,
    zstd,
)
from pass33 import compile_cpu, small


class Coding(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        path = Path(cls.tmp.name)
        cls.fn = build(path)
        cls.cpu = compile_cpu(path)
        cls.w = np.tile(np.array([32767, -32768, -2048, 2048], dtype=np.int16), (8, 1))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_signed(self):
        raw = bytes(range(256)) * 8
        coded = predict(self.fn, raw, self.w)
        expected = bytearray(raw)
        signed = np.frombuffer(raw, "i1").tolist()
        for i in range(32, len(raw)):
            total = sum(
                signed[i - 4 * (lag + 1)] * int(self.w[lag, i % 4]) for lag in range(8)
            )
            expected[i] = (raw[i] - (total + 2048) // 4096) % 256
        self.assertEqual(coded, bytes(expected))
        self.assertEqual(predict(self.fn, coded, self.w, True), raw)
        self.assertRaises(ValueError, predict, self.fn, raw[:-1], self.w)

    def test_frames(self):
        block = b" " * HEAD + bytes(range(256)) * ((LENGTH - HEAD) // 256)
        for mode in MODES:
            frame = encode(block, mode, self.w, self.fn)[4:]
            self.assertEqual(decode(frame, mode, self.w, self.fn), block)
            for bad in [frame[:-1], frame + b"x", frame + frame]:
                with self.assertRaises((ValueError, zstd.ZstdError)):
                    decode(bad, mode, self.w, self.fn)
        with self.assertRaises(ValueError):
            decode(zstd.compress(bytes(LENGTH + 1)), "zstd", None, None)

    def test_header(self):
        for mode in MODES:
            blob = header(mode, self.w)
            if mode == "prediction":
                self.assertTrue(
                    np.array_equal(read_header(io.BytesIO(blob), mode), self.w)
                )
            for bad in [blob[:-1], b"x" + blob[1:]]:
                with self.assertRaises(ValueError):
                    read_header(io.BytesIO(bad), mode)
        with self.assertRaises(ValueError):
            take(io.BytesIO(b"few"), 10)

    def test_cpu(self):
        self.assertLess(small(self.cpu), 2e-6)
