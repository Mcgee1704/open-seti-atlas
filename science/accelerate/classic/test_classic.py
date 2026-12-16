"""Small offline regression tests for the four-family supplement."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from bank import DF, DT, WIDTHS, N, Plan, gaussian, grid, stitch, trace
from learn import localized
from model import calibrate, features, load_array
from run import digest
from simulate import TEST, TRAIN, VALID, active, plan


class Tests(unittest.TestCase):
    def test_exact_grid_coverage(self):
        banks = grid("dense")
        rates = np.concatenate([x[0] for x in banks])
        self.assertEqual(len(banks), 15)
        self.assertTrue(np.isin(np.linspace(-50, 50, 31555), rates).all())
        for raw, r, s in banks:
            self.assertEqual(r[0], 0)
            self.assertEqual(len(s), len(np.unique(s, axis=0)))
            np.testing.assert_array_equal(s[:, ::-1], -s)
            self.assertTrue(np.all(s[:, 24] == 0))
        data = Plan("dense").summary
        self.assertGreater(data["unavailable_edges_per_strip"], 0)
        self.assertEqual(data["bands"][0]["unavailable_edges"], 0)
        self.assertGreater(50 * DT / abs(DF) * 48, 1801)

    def test_seams(self):
        a = np.broadcast_to(np.arange(1, N + 1, dtype="f4"), (49, N))
        cube = np.stack([a[:, 1024 * i : 1024 * i + 1801] for i in range(32)])
        np.testing.assert_array_equal(stitch(cube), a)
        cube[5, 20, 65] += 1
        with self.assertRaises(ValueError):
            stitch(cube)

    def test_time_templates(self):
        y = np.zeros((1, 4, 49))
        y[0, 0, 46] = 7
        y[0, 1, 16:25] = gaussian(2)
        y[0, 2, [7, 18, 29]] = 6
        y[0, 3, 4::9] = 5
        score, t, d = trace(y)
        np.testing.assert_array_equal(t, [[46, 20, 7, 4]])
        np.testing.assert_array_equal(d, [[1, 2, 11, 9]])
        self.assertAlmostEqual(score[0, 1], 1)
        self.assertEqual(score[0, 2], 6)

    def test_blind_split_and_edges(self):
        self.assertFalse(set(TRAIN) & set(VALID) or set(TRAIN + VALID) & set(TEST))
        examples = list(plan())
        self.assertEqual(len(examples), 864)
        for c in examples:
            rows = active(c)
            freq = (
                900
                + c["window"] * 1024
                + c["offset"]
                + c["rate"] * (rows - 24) * DT / DF
            )
            self.assertGreater(freq.min(), 80)
            self.assertLess(freq.max(), N - 80)
            fit = [0, c["rate"], c["offset"], c["row"], c["scale"], 1]
            self.assertTrue(localized(fit, c))
            fit[2] += 500
            self.assertFalse(localized(fit, c))
        for f in range(4):
            self.assertEqual(
                sum(c["block"] in TEST and c["family"] == f for c in examples), 72
            )

    def test_reference_support(self):
        model = {"location": np.zeros((15, 4)), "scale": np.ones((15, 4))}
        g = np.zeros((6, 15, 4, 6))
        g[..., 5] = np.array(WIDTHS)[None, :, None]
        g[0, 1, 2, 0] = 10
        x = features(g, model)[0]
        self.assertEqual(x[4:6], [20, 0])
        g[1] = g[0]
        self.assertEqual(features(g, model)[0][4:6], [20, 20])
        g[1, 1, 2, 2] += 300
        self.assertLess(features(g, model)[0][5], 1)
        with self.assertRaises(ValueError):
            calibrate(g)

    def test_changed_fit_files(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "a.npy"
            a = np.zeros((6, 32, 15, 4, 6))
            a[..., 5] = np.array(WIDTHS)[None, None, :, None]
            np.save(p, a)
            h = digest(p)
            np.testing.assert_array_equal(load_array(p, h), a)
            p.write_bytes(b"bad")
            with self.assertRaises(ValueError):
                load_array(p, h)
