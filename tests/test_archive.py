import csv
import tempfile
import unittest
from pathlib import Path

from atlas import archive


class ArchiveCorrelationTest(unittest.TestCase):
    def test_wraparound_time_reprocessing_and_frequencies(self):
        rows = [
            ("anchor", "ob1", "GBT", 359.98, 1, 60000, 1420000000, "barycentric", 2.0, 0),
            ("same-scan", "ob1", "GBT", 0.01, 1, 60001, 1420000000, "barycentric", 9.0, 0),
            ("match", "ob2", "ATA", 0.02, 1, 60002, 1420000001, "barycentric", 3.0, 0),
            ("reprocessing", "ob3", "GBT", 0.02, 1, 60002.001, 1420000001, "barycentric", 2.0, 0),
            ("interference", "ob4", "ATA", 0.02, 1, 60005, 1420000001, "barycentric", 10.0, 1),
            ("other-frame", "ob5", "ATA", 0.02, 1, 60007, 1420000001, "topocentric", 11.0, 0),
            ("other-on-sky", "ob6", "ATA", 45.0, 1, 60009, 1420000001, "barycentric", 12.0, 0),
            ("other-frequency", "ob7", "ATA", 0.02, 1, 60011, 1420001000, "barycentric", 13.0, 0),
            ("other-epoch", "ob8", "ATA", 0.02, 1, 60018, 1420000001, "barycentric", 13.0, 0),
        ]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            source, db = path / "candidates.csv", path / "catalog.sqlite"
            with source.open("w", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(archive.COLUMNS)
                writer.writerows(rows)
            self.assertEqual(archive.ingest(db, source)["added"], len(rows))
            self.assertEqual(archive.ingest(db, source)["already_present"], len(rows))
            result = archive.correlate(db, "anchor", 0.1, 2, 0.04, 14)
            self.assertEqual([item["candidate_id"] for item in result["matches"]], ["match"])
            self.assertEqual(result["matching_observations"], 2)
            self.assertEqual(result["excluded_rfi_detections"], 1)
            self.assertGreater(result["ranking_score"], result["anchor"]["snr"])
