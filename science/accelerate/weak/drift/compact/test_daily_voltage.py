"""Offline checks for resumable range reads and the daily voltage queue."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import daily_voltage as daily
from raw_channel import BLOCK, CHANNEL, HEAD


class QueueTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_bounds_exclude_headers_and_control(self):
        self.assertEqual(
            daily.bounds(1, 1), (BLOCK + HEAD + CHANNEL, BLOCK + HEAD + 2 * CHANNEL - 1)
        )
        self.assertEqual(daily.bounds(80, 63)[1], 81 * BLOCK - 1)
        for args in [(1, 0), (0, 1), (81, 2), (1, 64)]:
            with self.assertRaises(ValueError):
                daily.bounds(*args)

    def test_offline_restart_and_corruption(self):
        data = bytes(CHANNEL)
        with patch.object(daily, "download", return_value=data) as get:
            with self.assertRaises(FileNotFoundError):
                daily.piece(self.root, 3, 7, False)
            self.assertEqual(daily.piece(self.root, 3, 7, True), data)
            self.assertEqual(daily.piece(self.root, 3, 7, False), data)
            get.assert_called_once_with(*daily.bounds(3, 7))
            next(self.root.glob("*.dat")).write_bytes(b"x" + data[1:])
            with self.assertRaises(ValueError):
                daily.piece(self.root, 3, 7, True)
            get.assert_called_once()

    def test_wrong_version_and_short_reply(self):
        start, end = daily.bounds(1, 6)
        with patch.object(daily.urllib.request, "urlopen") as op:
            response = op.return_value.__enter__.return_value
            response.status = 206
            response.geturl.return_value = daily.URL
            response.headers = {
                "ETag": "other",
                "Content-Range": f"bytes {start}-{end}/{daily.SIZE}",
                "Content-Length": str(CHANNEL),
            }
            with self.assertRaises(ValueError):
                daily.piece(self.root, 1, 6, True)
            response.headers["ETag"] = daily.ETAG
            response.read.return_value = b"short"
            with self.assertRaises(ValueError):
                daily.piece(self.root, 1, 6, True)
            self.assertFalse(list(self.root.iterdir()))

    def test_advance_only_after_valid_output(self):
        self.assertEqual(daily.next_channel(self.root), 0)
        dest = self.root / "channel-00"
        dest.mkdir()
        with self.assertRaises(FileNotFoundError):
            daily.next_channel(self.root)
        hashes = {}
        for name in daily.OUTPUTS:
            (dest / name).write_bytes(b"test")
            hashes[name] = daily.digest(b"test")
        (dest / "complete.json").write_text(
            json.dumps(
                {
                    "channel": 0,
                    "url": daily.URL,
                    "etag": daily.ETAG,
                    "windows": daily.GROUPS,
                    "rates": len(daily.UNITS),
                    "blocks": [1, 80],
                    "sha256": hashes,
                }
            )
        )
        self.assertEqual(daily.next_channel(self.root), 1)
        (dest / "windows.csv").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            daily.next_channel(self.root)

    def test_failed_control_cannot_advance(self):
        with (
            patch.object(daily, "inputs", return_value=None),
            patch.object(daily, "Compact"),
            patch.object(daily, "verified", side_effect=ValueError("drift mismatch")),
            self.assertRaises(ValueError),
        ):
            daily.advance(self.root, self.root, False)
        self.assertEqual(daily.next_channel(self.root), 0)
