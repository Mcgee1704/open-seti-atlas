"""Small checks for reduced outputs, lossless reads and replay behavior."""

import unittest
from unittest.mock import patch

import numpy as np
from compression import zstd
from engine import PEAK, UNITS, WINDOW, ZERO, Compact, make_summary, summarize, verify
from raw_channel import HEAD, LENGTH
from storage import unpack


class CompactChecks(unittest.TestCase):
    def setUp(self):
        y = np.ones((len(UNITS), 2 * WINDOW), dtype=np.float32)
        y[:, [1, 2, WINDOW + 3]] = 50
        self.raw = y
        values = y.reshape(len(UNITS), 2, WINDOW)
        self.peaks = np.empty((len(UNITS), 2), dtype=PEAK)
        self.peaks["peak"] = values.max(axis=2)
        self.peaks["at"] = values.argmax(axis=2)
        self.peaks["total"] = values.sum(axis=2, dtype=float)
        self.ids = np.tile(
            np.array([3, 0, WINDOW + 3, 2, 1], dtype=np.int32), (len(UNITS), 1)
        )
        self.cuts = 10 * y.mean(axis=1, dtype=float)

    def call(self):
        return make_summary(self.peaks, self.ids, self.cuts, self.raw[ZERO])

    def test_strict_sets_and_order(self):
        result = self.call()
        verify(result, summarize(self.raw))
        self.assertEqual(result["peak0"], 1)
        self.assertEqual(result["above0"].tolist(), [1, 2, WINDOW + 3])

    def test_bad_positions(self):
        for row in (
            [4, 0, 1, 2, 3],
            [3, 1, 1, 2, 3],
            [3, 0, 1, 1, WINDOW],
            [3, 0, 1, 2, 3],
            [3, 0, 1, 2, 2 * WINDOW],
        ):
            with self.subTest(row=row):
                self.ids[0] = row
                with self.assertRaises(ValueError):
                    self.call()

    def test_missing_secondary_peak_even_in_same_window(self):
        self.ids[0, :4] = [2, 0, WINDOW + 3, 1]
        with self.assertRaises(ValueError):
            verify(self.call(), summarize(self.raw))

    def test_corrupt_zero_plane(self):
        self.raw[ZERO, 0] = np.inf
        with self.assertRaises(ValueError):
            self.call()

    def test_full_replay_when_threshold_is_ambiguous(self):
        e = Compact.__new__(Compact)
        e.lib = unittest.mock.Mock()
        e.lib.scan.return_value = 3
        e.full = unittest.mock.Mock()
        e.full.run.return_value = np.tile(self.raw, (1, 5))
        e.source = b""
        x = np.zeros((40960, 4), dtype=np.int8)
        zero, result, meta = e.compute(x, 1)
        e.full.run.assert_called_once_with(x)
        verify(result, summarize(e.full.run.return_value))
        np.testing.assert_array_equal(zero, e.full.run.return_value[ZERO])
        self.assertEqual(meta["fallback"], "rounding")

    def test_truncated_input_and_variant(self):
        e = Compact.__new__(Compact)
        for n, version in [(40961, 1), (40960, -1), (40960, 99)]:
            with self.assertRaises(ValueError):
                e.compute(np.empty((n, 4), dtype="i1"), version)

    def test_compressed_boundaries(self):
        raw = bytes(LENGTH)
        data = zstd.compress(raw, level=1)
        dst = np.empty(LENGTH - HEAD, dtype=np.int8)
        with patch("storage.verify") as check:
            unpack(data, True, {"block": 2}, dst)
            check.assert_called_once_with(raw, 2, {"block": 2})
            self.assertFalse(dst.any())
            for damaged in (data[:-1], data + data, zstd.compress(raw + b"x", level=1)):
                with self.assertRaises((ValueError, zstd.ZstdError)):
                    unpack(damaged, True, {"block": 2}, dst)
