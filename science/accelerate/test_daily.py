"""Daily integration checks with synthetic section metadata and worker outputs."""

import hashlib
import json
import unittest
from argparse import Namespace
from pathlib import Path
from tempfile import TemporaryDirectory

from daily import FOUR_STRIPS, install, sections
from raw import worker


class DailyChecks(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_next_section(self):
        day = "2026-12-17"
        with self.assertRaisesRegex(ValueError, "No current"):
            sections(self.root, day)
        path = self.root / day / "fifth"
        path.mkdir(parents=True)
        inventory = {"instrument": "GBT blc26", "coverage": {"fifth": {"windows": 1}}}
        (path.parent / "inventory.json").write_text(json.dumps(inventory))
        with self.assertRaisesRegex(ValueError, "Missing declared"):
            sections(self.root, day)
        events = path / "events.csv"
        events.write_text("band\n")
        with self.assertRaisesRegex(ValueError, "Empty events"):
            sections(self.root, day)
        events.write_text("band\nC26\n")
        manifest = path / "samples.json"
        manifest.write_text('{"0045":{"windows":{}}}')
        with self.assertRaisesRegex(ValueError, "Coverage differs"):
            sections(self.root, day)
        manifest.write_text('{"0045":{"windows":{"a":{}}}}')
        self.assertEqual(sections(self.root, day), [*FOUR_STRIPS, day + "/fifth"])
        self.assertEqual(sections(self.root, "2026-12-16"), list(FOUR_STRIPS))

    def test_changed_binary(self):
        (self.root / "accelerator.json").write_text('{"sha256":{"matched.so":"bad"}}')
        (self.root / "matched.so").write_bytes(b"other")
        with self.assertRaisesRegex(ValueError, "changed"):
            install(self.root)

    def test_partition(self):
        manifest = self.root / "samples.json"
        manifest.write_text(
            json.dumps(
                {
                    s: {
                        "header": {"tsamp": 6, "foff": -0.0000028},
                        "windows": {f"C26-b3-f{i}": {"sha256": "a" * 64} for i in range(32)},
                    }
                    for s in worker.SCANS
                }
            )
        )
        args = Namespace(
            manifest=manifest,
            blocks=[3],
            parts=2,
            windows_per_task=8,
            shard=0,
            threads=1,
            expected=None,
            merge=[self.root / "first", self.root / "second"],
        )
        tasks = worker.metadata(
            json.loads(manifest.read_bytes()), args.blocks, args.windows_per_task
        )
        for i, path in enumerate(args.merge):
            rows = [
                {
                    "scan": s,
                    "window_id": key,
                    "sha256": digest,
                    "score": 4.5,
                    "duration_rows": 2,
                    "start_row": 1,
                    "rate_hz_s": 0.0,
                    "offset_bin_at_scan_midpoint": -2.5,
                }
                for s, _, _, _, _, keys in tasks[i::2]
                for key, digest in keys
            ]
            record = {
                "config": {
                    "manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
                    "blocks": [3],
                    "parts": 2,
                    "windows_per_task": 8,
                },
                "shard": i,
                "library_sha256": "b" * 64,
                "spectra": len(rows),
                "rows": rows,
            }
            path.write_text(json.dumps(record))
        self.assertEqual(worker.run(args)["merged"], 192)
        for bad in (
            {"library_sha256": "c" * 64},
            {"shard": 0},
            {"spectra": 95},
            {"rows": rows[:-1], "spectra": 95},
            {"rows": [*rows[:-1], rows[0]]},
            {"rows": [*rows[:-1], dict(rows[-1], start_row=0.25)]},
            {"rows": [*rows[:-1], dict(rows[-1], sha256=None)]},
        ):
            with self.subTest(fields=list(bad)):
                args.merge[1].write_text(json.dumps({**record, **bad}))
                with self.assertRaises(ValueError):
                    worker.run(args)
