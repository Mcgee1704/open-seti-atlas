"""Check the boundaries between earlier surveys and the new supplemental list."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import repeat_daily as daily
from test_weak import scans


class RepeatDailyTest(unittest.TestCase):
    def test_wrong_geometry(self):
        with self.assertRaisesRegex(ValueError, "Uncalibrated"):
            daily.validate(scans())

    def test_reuse_requires_the_same_manifest_and_files(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(daily, "validate"):
            root = Path(tmp)
            m = root / "manifest.json"
            m.write_text("{}")
            for name in daily.FILES:
                (root / name).write_text(name)
            item = {
                "manifest": daily.digest(m),
                "cutoff": daily.CUTOFF,
                "sha256": {f: daily.digest(root / f) for f in daily.FILES},
            }
            (root / "complete.json").write_text(json.dumps(item))
            self.assertTrue(daily.run(m, root, root)["reused"])
            m.write_text("{ }")
            with self.assertRaises(ValueError):
                daily.run(m, root, root)
            m.write_text("{}")
            (root / "review.csv").write_text("")
            with self.assertRaises(ValueError):
                daily.run(m, root, root)

    def test_interrupted_scan_does_not_finalize(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(daily, "validate"),
            patch.object(daily, "Engine"),
            patch.object(daily, "scan_section", side_effect=ValueError("data error")),
        ):
            root = Path(tmp)
            m = root / "manifest.json"
            m.write_text("{}")
            with self.assertRaises(ValueError):
                daily.run(m, root, root / "final")
            self.assertFalse((root / "final").exists())
