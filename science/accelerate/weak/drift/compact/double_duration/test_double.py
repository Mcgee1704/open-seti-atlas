"""Small independent checks for projection, indexing and selection."""

import tempfile
import unittest
from pathlib import Path

import numpy as np
from blind250 import grid
from coherent250 import build, combine, project, seeds, weights
from paired250 import bound, threshold
from physical250 import direct, two_tones


class TestPair(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.call = build(Path(cls.tmp.name))
        cls.h = weights()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_limit(self):
        q = threshold()
        self.assertLessEqual(bound(q), 0.01)
        self.assertGreater(bound(q - 1e-8), 0.01)

    def test_mismatch_and_projection(self):
        x = np.array([[10.0, 6.0], [17.0, 12.0], [-4.0, 3.0]])
        y = x.copy()
        y[1] += 0.5
        np.testing.assert_array_equal(
            seeds(x, y, 128), [[[30, -16], [31, -16]], [[27, 12], [28, 12]]]
        )
        self.assertRaises(ValueError, seeds, x, x, 128)
        z = x.copy()
        z[0, 0] = 8
        z[2, 1] = 1
        fit, different = combine(np.stack([x, z]))
        self.assertEqual(different, 1)
        np.testing.assert_array_equal(fit, [[8.0, 0.0], [17.0, 0.0], [-4.0, 0.0]])

    def test_edges(self):
        n = 32768
        raw = np.random.default_rng(77).integers(-100, 101, (n, 4), dtype=np.int8)
        native = np.array([[1.0, 1, 1, 1], [0.0, 2000, 3100, 4095], [0.0, 20, -40, 1]])
        half = native.copy()
        half[1] += 0.5
        pair, mean, summary = project(raw, native, half, self.call, self.h)
        self.assertEqual(summary["empty"], 0)
        ref = raw.astype(float).view("c16")
        f = np.fft.fft(ref, axis=0)
        np.testing.assert_allclose(
            mean,
            (np.abs(f) ** 2 / n).sum(axis=1).reshape(4, -1).mean(axis=1),
            rtol=1e-6,
        )
        for i, (score, k, r) in enumerate(pair[1].T):
            pos = int(i * n // 4 + k)
            self.assertLess(abs(direct(raw, pos, r) / mean[i] - score), 0.01)
        native[2, 0] = half[2, 0] = -40
        pair, _, summary = project(raw, native, half, self.call, self.h)
        self.assertEqual(summary["empty"], 1)
        self.assertFalse(pair[:, :, 0].any())

    def test_synthetic_chirp(self):
        n = 32768
        for r, k in [(-160, 0), (160, n - 1), (-7, 10000), (13, 1013)]:
            i = np.arange(n)
            x = np.exp(2j * np.pi * ((k * i % n) / n + 0.5 * r * (i / n - 0.5) ** 2))
            raw = np.rint(
                50 * np.stack([x.real, x.imag, x.imag, -x.real], axis=-1)
            ).astype("i1")
            base = round(r / 4)
            before = np.array([[1.0], [(k - base) // 2], [base]])
            shifted = before.copy()
            shifted[1] += 0.5
            pair, mean, _ = project(raw, before, shifted, self.call, self.h)
            combined, diff = combine(pair)
            self.assertEqual(diff, 0)
            np.testing.assert_array_equal(combined[1:, 0], [k, r])
            self.assertLess(abs(combined[0, 0] * mean[0] / direct(raw, k, r) - 1), 1e-5)

    def test_grid(self):
        n = 8192
        x = np.random.default_rng(506).integers(-32, 33, (n, 4), dtype=np.int8)
        native, shift = grid(x, n, 3, True)
        rows = []
        for r in range(-3, 4):
            phi = np.exp(-1j * np.pi * r * (np.arange(n) / n - 0.5) ** 2)
            series = x.astype(float).view("c16") * phi[:, None]
            f = np.fft.fft(series, n=2 * n, axis=0)
            rows.append((np.abs(f) ** 2).sum(axis=1).reshape(64, -1))
        data = np.stack(rows)
        mean = data[3, :, ::2].mean(axis=1)
        for i, fit in enumerate([native, shift]):
            levels = data[:, :, i::2].transpose(1, 0, 2).reshape(64, -1)
            r, k = np.divmod(levels.argmax(axis=1), n // 64)
            np.testing.assert_allclose(fit[0], levels.max(axis=1) / mean, rtol=1e-12)
            np.testing.assert_array_equal(fit[1], k + 0.5 * i)
            np.testing.assert_array_equal(fit[2], r - 3)

    def test_pair(self):
        x = np.random.default_rng(42).integers(-100, 101, (1048576, 4), dtype="i1")
        result = two_tones(x)
        self.assertEqual(
            [v["resolved"] for v in result["trials"]], [False] * 4 + [True] * 4
        )
