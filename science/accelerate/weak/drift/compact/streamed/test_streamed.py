"""Small CPU checks for the follow-up. No archive or accelerator required."""

import unittest
from unittest.mock import patch

import numpy as np
from cold_io import validate_io
from input_order import checked
from scoring import ALPHA, bound, cutoff, masks, trial


class TestFollowup(unittest.TestCase):
    def setUp(self):
        self.short = np.zeros((3, 3, 4))
        self.long = np.zeros((3, 2, 4))
        self.a, self.b = np.ones(3) * 9, np.ones(2) * 10

    def test_rounding(self):
        self.assertLessEqual(bound(cutoff()), ALPHA)
        self.assertGreater(bound(cutoff() - 1e-8), ALPHA)

    def test_additive(self):
        self.short[0, 0, 0] = 10
        self.long[0, 1] = [1, cutoff(), cutoff() + 1, 1]
        m = masks(self.short, self.long, self.a, self.b)
        np.testing.assert_array_equal(m["both"], [True, False, True, False])
        np.testing.assert_array_equal(m["refit"], m["short"])
        np.testing.assert_array_equal(m["union"], [True, True, True, False])

    def test_refit_requires_a_flag(self):
        self.short[0, 2, 0] = 10
        self.short[1, 2, 0] = 17
        self.long[0, 1] = 3
        self.long[1, 1] = 50
        plan = {
            "amp": np.full((1, 4), 0.0003),
            "target": np.arange(4)[None, :],
            "carrier": np.full((1, 4), 32),
            "frac": np.zeros(1),
            "units": np.zeros(1),
        }
        report = trial(self.short, self.long, self.a, self.b, plan, interval=False)
        for key in ("prefix", "extended"):
            self.assertEqual(report[key]["refit"]["all"], 1)
            self.assertEqual(report[key]["short"]["all"], 0)
            self.assertEqual(report[key]["strict"]["all"], 0)

    def test_broken_input(self):
        self.long[0, 1, 1] = np.nan
        with self.assertRaises(ValueError):
            masks(self.short, self.long, self.a, self.b)
        with (
            patch("input_order.assembled", return_value=np.zeros(4, dtype=np.int8)),
            self.assertRaises(ValueError),
        ):
            checked(None, "extent")

    def test_cold_proof(self):
        r = {
            "input_bytes": 168345600,
            "resident_before": 0,
            "total_pages": 41120,
            "read_bytes": 168345600,
            "sectors": 328960,
            "link": "6.0 Gbps",
        }
        validate_io(r)
        for key, value in (("resident_before", 1), ("sectors", 200), ("read_bytes", 0)):
            with self.assertRaises(ValueError):
                validate_io({**r, key: value})


if __name__ == "__main__":
    unittest.main()
