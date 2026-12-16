"""Small tests of the daily safeguards and priority score. No GPU or archive needed."""

import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
from batch import WorkerError, checked_tasks, matched, normalized, process
from daily import digest

sys.path.insert(0, str(Path(__file__).parent / "ranking"))
from rank import FEATURES, SCANS, order
from train import budget, comparisons


def manifest():
    return {
        s: {
            "header": {
                "shape": [49, 1, 67108864],
                "chunk": [1, 1, 1048576],
                "tstart": 61027 + index / 270,
                "tsamp": 6.0,
                "fch1": 7200,
                "foff": -0.0000028,
            },
            "windows": {
                f"C26-b0-f{i}": {"frequency_mhz": 7200 - i * 0.0000028, "sha256": "a" * 64}
                for i in range(133120, 165888, 1024)
            },
        }
        for index, s in enumerate(SCANS)
    }


class GuardTests(unittest.TestCase):
    def test_normalization_matches_reference(self):
        for raw in [
            np.ones((49, 1801), dtype="f4"),
            np.random.default_rng(42).lognormal(size=(49, 1801)).astype("f4"),
        ]:
            z = matched.normalize(raw)
            z -= np.median(z, axis=0, keepdims=True)
            np.testing.assert_array_equal(normalized(raw), z)
        raw[0, 0] = 0
        with self.assertRaises(ValueError):
            normalized(raw)

    def test_fifth_strip_and_missing_scan(self):
        m = manifest()
        self.assertEqual(len(checked_tasks(m)), 6)
        del m["0050"]["windows"]["C26-b0-f133120"]
        with self.assertRaises(ValueError):
            checked_tasks(m)

    def test_noncanonical_block_cannot_hide_extra_windows(self):
        m = manifest()
        for scan in m.values():
            windows = scan["windows"]
            windows["C26-b00-f133120"] = windows["C26-b0-f133120"]
        with self.assertRaises(ValueError):
            checked_tasks(m)

    def test_numerical_failure_replays_whole_block(self):
        with TemporaryDirectory() as tmp:
            w = Path(tmp)
            parts = ["reference.so", "matched.so", "batch.so"]
            for f in parts:
                (w / f).write_text("test")
            (w / "accelerator.json").write_text(
                json.dumps({"batch": "opencl", "sha256": {f: digest(w / f) for f in parts}})
            )
            with patch(
                "batch.compute", side_effect=[WorkerError("mismatch"), [{"exceeds": False}] * 192]
            ) as worker:
                result = process(w, w, manifest())
            self.assertEqual([x.args[-1] for x in worker.call_args_list], ["batch", "reference"])
            self.assertEqual(result["blocks"][0]["method"], "reference")
            with (
                patch("batch.compute", side_effect=ValueError("Invalid input")) as worker,
                self.assertRaises(ValueError),
            ):
                process(w, w, manifest())
            self.assertEqual(worker.call_count, 1)

    def test_fractional_cut_and_paired_comparisons(self):
        x = np.ones((5, 3))
        np.testing.assert_allclose(budget(x), x / 3)
        y = np.arange(4 * 3 * 8).reshape((4, 3, 8))
        delta = comparisons(y)
        np.testing.assert_array_equal(delta[:, 0], y[0, 0] - y[0, 1])
        np.testing.assert_array_equal(delta[:, -1], y[-1, 0] - y[0, 2])

    def test_retain_all_tied_groups(self):
        m = manifest()
        groups = {
            key: [{"score": 4, "rate_hz_s": 0, "offset_bin_at_scan_midpoint": 0}] * 6
            for key in m["0045"]["windows"]
        }
        model = {"version": 1, "weights": [1] * 8, "features": FEATURES}
        ranked = order(groups, m, model)
        self.assertEqual([r[0] for r in ranked], sorted(groups))
        groups.pop(next(iter(groups)))
        with self.assertRaises(ValueError):
            order(groups, m, model)
