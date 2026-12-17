"""Small offline regression tests. No archive download or real observation is needed."""

import sqlite3
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

import numpy as np
from daily import drain
from evolve import mutations, select
from interference import learn
from patterns import FIXED, evaluate, interval
from report import numeric
from run import check_retention, inventory, manifest, verify
from sky import (
    FAMILIES,
    LINE,
    SCANS,
    Section,
    baseline,
    detect,
    inject,
    prepare,
    save,
    sha,
    split,
)


class ResearchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.rng = np.random.default_rng(42)

    def test_injections_preserve_inputs(self):
        raw = self.rng.normal(100, 2, (49, 1801)).astype("f4")
        initial = sha(raw)
        raw.flags.writeable = False
        for family in FAMILIES:
            y, pos = inject(raw, family, 4, self.rng)
            self.assertEqual(initial, sha(raw))
            self.assertTrue((y != raw).any())
            self.assertTrue(0 < pos < 1024)
            self.assertEqual(prepare(y).shape, (49, 1280))

    def test_recover_tone_and_negative_slope(self):
        z = self.rng.normal(0, 1, (2, 49, 1280)).astype("f4")
        for t in range(49):
            z[0, t, 628] = 10
            z[1, t, 428 + round(-16 * (t - 24) / 24)] = 10
        _, loc, which = detect(z, LINE)
        self.assertEqual(loc.tolist(), [500, 300])
        self.assertEqual(which.tolist(), [0, 1])

    def test_union_never_censors_and_intervals_cluster(self):
        z = self.rng.normal(0, 1, (6, 49, 1280)).astype("f4")
        truth = [(i // 2, "tone", 1.0, 12) for i in range(6)]
        sets = {"evaluation": (z, z, truth), "calibration": (z, z, truth)}
        old = np.array([True, False] * 3)
        _, (_, kept, controls) = evaluate(sets, FIXED, (0, old, ~old))
        self.assertTrue(kept[old].all() and controls[~old].all())
        self.assertEqual(interval(old, truth), [0.5, 0.5])
        self.assertIsNone(interval(old[:2], truth[:2]))

    def test_small_sample_defers(self):
        self.assertIn("insufficient", baseline({"evaluation": None})["status"])
        self.assertEqual(
            [split(i) for i in range(5)],
            ["evaluation", "calibration"] + ["development"] * 3,
        )

    def test_generated_method_repeats_without_evaluation_labels(self):
        z = self.rng.normal(0, 1, (6, 49, 1280)).astype("f4")
        dev = (z, z, [(i, "tone", 1.0, 12) for i in range(6)])
        a = select(dev, lambda: None)
        self.assertEqual(a, select(dev, lambda: None))
        self.assertLessEqual(len(a[1]), 32)
        self.assertNotIn(a[0], LINE + FIXED)
        self.assertEqual(list(mutations(("energy", 0, 0))), [])

    def test_reject_bad_cube(self):
        section = Section.__new__(Section)
        section.cache = self.d
        section.blocks = {7: [str(i) for i in range(32)]}
        section.meta = {
            "0045": {"windows": {k: {"sha256": "0" * 64} for k in section.blocks[7]}}
        }
        x = np.ones((32, 49, 1801), dtype=np.float32)
        np.save(self.d / "0045-7.npy", x)
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            section.data("0045", 7)

    def test_model_keeps_all_groups_when_no_positive_labels(self):
        g = {
            s: {
                "peak": 1,
                "rate": 0,
                "mhz": 100,
                "seconds": 5,
                "marked": 0,
                "row": {"df_hz": "-2"},
                "key": "C26-b3-f12",
            }
            for s in SCANS
        }
        result = learn({"x": g}, self.d)
        self.assertEqual(result["status"], "insufficient labels")
        self.assertEqual(len((self.d / "off-risk.csv").read_text().splitlines()), 2)
        self.assertFalse((self.d / "weights.json").exists())

    def test_same_count_different_primary_ids_fail(self):
        con = sqlite3.connect(self.d / "observations.sqlite")
        con.execute("CREATE TABLE event (id TEXT,marked INTEGER)")
        con.execute("INSERT INTO event VALUES ('a',1)")
        con.commit()
        con.close()
        out = self.d / "patterns.csv"
        out.write_text("id,primary\na,1\n")
        check_retention(self.d, {"a": 1})
        for bad in ["b,1", "a,0", "a,1\na,1"]:
            out.write_text("id,primary\n" + bad + "\n")
            with self.assertRaises(ValueError):
                check_retention(self.d, {"a": 1})

    def test_no_trust_in_modified_snapshot(self):
        item = self.d / "list"
        item.write_text("before")
        save(self.d / "manifest.json", {"files": manifest(self.d)})
        verify(self.d)
        item.write_text("after")
        with self.assertRaises(ValueError):
            verify(self.d)

    def test_export_uses_typed_allowlist(self):
        self.assertEqual(
            numeric({"count": 8, "raw": "x", "coefficients": [3]}, "count"),
            {"count": 8},
        )
        with self.assertRaises(ValueError):
            numeric({"count": "<script>"}, "count")

    def test_expired_budget_preserves_ticket_and_input(self):
        section = self.d / "archive" / "2026-12-16"
        section.mkdir(parents=True)
        for file in ("samples.json", "events.csv"):
            (section / file).write_text("example")
        args = Namespace(
            followups=section.parent,
            state=self.d / "state",
            add=[(section, self.d)],
            deadline_epoch=1,
            reserve_s=30,
        )
        for _ in range(2):
            self.assertEqual(drain(args), 75)
        self.assertEqual(len(list((args.state / "pending").glob("*.json"))), 1)
        self.assertFalse((args.state / "CURRENT").exists())
        self.assertEqual((section / "events.csv").read_text(), "example")
        (section / "SHA256SUMS").write_text("bad  events.csv\n")
        with self.assertRaises(ValueError):
            inventory(section.parent)


if __name__ == "__main__":
    unittest.main()
