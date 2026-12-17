"""Small independent checks for shift direction, wrapping and fit retention."""

import tempfile
import unittest
from pathlib import Path

import numpy as np
from dense_half import best_half
from direct import reference
from engine import PEAK
from neighbours import RADII, build, combine, compute, winner
from score_half import flags, results
from scoring import cutoff


class HalfGrid(unittest.TestCase):
    def test_exact_tone(self):
        n = 32768
        i = np.arange(n)
        phase = 2j * np.pi * (2311.5 * i / n + 8.5 * (i / n - 0.5) ** 2)
        x = 60 * np.exp(phase)
        raw = np.column_stack([x.real, x.imag, x.real, x.imag]).round().astype(np.int8)
        _, scores, at, _ = reference(raw, 4)
        fits = winner(scores, at)
        self.assertEqual(fits[1, 0], 2311.5)
        self.assertEqual(fits[2, 0], 17)
        self.assertGreater(fits[0, 0], cutoff())

    def test_small_reference(self):
        x = np.random.default_rng(515).integers(-80, 81, (16384, 4), dtype=np.int8)
        _, exact, at, mean = reference(x, 8)
        with tempfile.TemporaryDirectory() as tmp:
            native = build(Path(tmp))
            approx, _ = compute(x, at, 2048, mean, native)
            require_close = np.testing.assert_allclose
            require_close(exact[40], approx[128][40], rtol=0, atol=2e-5)
            self.assertLess(float(np.max(abs(exact - approx[512]))), 0.012)
            self.assertTrue(all(np.isfinite(approx[r]).all() for r in RADII))
            at[3, 5] = 2048
            with self.assertRaises(ValueError):
                compute(x, at, 2048, mean, native)

    def test_shifted_grid(self):
        data = np.zeros((81, 2), dtype=PEAK)
        data["peak"][0, 0] = 20
        data["peak"][80, 1] = 40
        data["at"][80, 1] = 6399
        half = best_half(data, np.array([2.0, 2.0]))
        np.testing.assert_array_equal(half, [[10, 20], [0.5, 6399.5], [-40, 40]])
        other = half.copy()
        other[2, 1] = 39
        self.assertEqual(combine(half, other)[0, 1], 0)

    def test_prior_fits_retained(self):
        short = np.zeros((3, 3, 3))
        long = np.zeros((3, 2, 3))
        half = np.zeros((3, 3))
        cuts = np.ones(3) * 9
        short[0, 0, 0] = 10
        long[0, 1, 1] = 20
        half[0, 2] = cutoff()
        self.assertEqual(flags(short, long, half, cuts)["with_refit"], 2)
        half[0, 2] += 1
        self.assertEqual(flags(short, long, half, cuts)["with_refit"], 3)
        p = {
            "target": np.arange(3)[None, :],
            "amp": np.full((1, 3), 0.0003),
            "carrier": np.zeros((1, 3)),
            "units": np.zeros(1),
            "frac": np.zeros(1),
        }
        report = results(short, long, half, cuts, p, False)
        self.assertEqual(report["with_refit"]["prefix"]["gain"], 1)
        self.assertEqual(report["with_refit"]["prefix"]["lost"], 0)


if __name__ == "__main__":
    unittest.main()
