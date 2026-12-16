"""Small deterministic tests for injected phase, review coverage and integrity."""

import contextlib
import io
import unittest
from unittest.mock import patch

import numpy as np
from confirm import cutoffs, direct_check, holdout
from dc_check import project
from detection import overlap
from gpu import GPU
from reference import GROUPS, UNITS, WINDOW, ZERO, cpu
from review import audit_set, products
from scheduled import Scheduled
from signals import design


class DriftChecks(unittest.TestCase):
    def test_constant_voltage_leaks_into_adjacent_drift_bin(self):
        x = np.tile(np.array([3, -5, 6, 8], dtype="i1"), (2048, 1))
        value = project(x, 2047, -6)
        self.assertEqual(value["signed_bin"], -1)
        self.assertGreater(value["power"], 1000)
        self.assertLess(value["residual"], 1e-18)

    def test_grid_recovers_known_chirp(self):
        n = 5 * 2**12
        u = np.arange(n) / n - 0.5
        a = 60 * np.exp(1j * np.pi * (2 * 153 * u - 10 * u**2))
        x = np.rint(np.stack([a.real, a.imag, a.real, a.imag], axis=1)).astype("i1")
        with contextlib.redirect_stdout(io.StringIO()):
            y = cpu(x)
        row, col = np.unravel_index(y.argmax(), y.shape)
        self.assertEqual((UNITS[row], col), (-10, 153))
        self.assertGreater(y[row, col], 5 * y[ZERO, col])

    def test_design(self):
        a, b = design(), holdout()
        for plan in (a, b):
            allids = np.concatenate([plan["cal"], plan["sky"], plan["target"].ravel()])
            np.testing.assert_array_equal(np.sort(allids), np.arange(GROUPS))
            self.assertTrue(np.all(np.abs(plan["units"]) < 16))
            self.assertEqual(np.count_nonzero(plan["amp"] == 0.0003), 1024)
            self.assertTrue(np.all(plan["carrier"] % 64 == 0))
            self.assertTrue(np.all(plan["carrier"] < WINDOW - 128))
        self.assertFalse(np.intersect1d(a["target"], b["target"]).size)

    def test_threshold_tie_and_union(self):
        scores = np.zeros((2, 2048))
        scores[:, -22:] = np.arange(22)
        normal = cutoffs(scores, np.arange(2048), False)
        high = cutoffs(scores, np.arange(2048), True)
        np.testing.assert_array_equal((scores > high).sum(axis=1), [20, 1])
        np.testing.assert_array_equal((scores > normal).sum(axis=1), [20, 20])
        f = overlap(np.array([[True, False, True], [True, True, False]]))
        self.assertEqual((f["only_zero"], f["only_bank"], f["union"]), (1, 1, 3))

    def test_priority_does_not_remove_stationary_flags(self):
        p = np.random.default_rng(42).random((17, GROUPS))
        r = {"power": p, "index": np.zeros_like(p, dtype="i4"), "mean": np.ones(GROUPS)}
        _, _, _, a, b = products(r)
        self.assertTrue(a[0].any())
        self.assertFalse((a[0] & ~b.any(axis=0)).any())
        self.assertFalse(np.any(b & ~a))

    def test_bad_positions_are_rejected(self):
        a = {f"above{j}": np.array([3, 5]) for j in range(len(UNITS))}
        b = {**a, "above8": np.array([3, 6])}
        with self.assertRaises(ValueError):
            audit_set(a, b)

    def test_synthesis_check_detects_sign(self):
        class Zero:
            def __getitem__(self, k):
                return np.zeros(4)

        plan = holdout()
        with self.assertRaises(ValueError):
            direct_check(Zero(), Zero(), {"rms": [52, 47]}, plan)

    def test_bad_input(self):
        g = GPU.__new__(GPU)
        for shape in ((10240, 3), (10239, 4), (1, 4)):
            with self.assertRaises(ValueError):
                g.run(np.zeros(shape, dtype=np.int8))

    def test_setup_closed_on_integrity_failure(self):
        g = Scheduled.__new__(Scheduled)
        g.source = b""
        g.lib = unittest.mock.Mock()
        g.lib.prepare_session.return_value = 17
        with (
            patch("scheduled.pipeline", side_effect=ValueError("Invalid input")),
            self.assertRaises(ValueError),
        ):
            g.run(None)
        g.lib.close_session.assert_called_once_with(17)
        g.lib.process.assert_not_called()
