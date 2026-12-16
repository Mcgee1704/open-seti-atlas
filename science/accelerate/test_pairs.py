"""Small independent checks. No telescope data or network access required."""

import csv
import json
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from check_pairs import group, reference
from pairs import DEFAULT_CUT, ROLES, SCANS, Search, load_engine, prepare


class Coincidences(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        library = Path(temp.name) / "pairs.so"
        src = Path(__file__).with_name("pairs.cpp")
        subprocess.run(
            [
                "g++",
                "-std=c++17",
                "-O3",
                "-ffp-contract=off",
                "-shared",
                "-fPIC",
                str(src),
                "-o",
                str(library),
            ],
            check=True,
        )
        cls.engine = load_engine(library)

    @staticmethod
    def row(i, key, mhz, rate):
        return {
            "window": key,
            "scan": SCANS[i],
            "role": ROLES[i],
            "mhz": mhz,
            "sec": i * 300.0,
            "rate": rate,
            "score": 6.0,
            "today": bool(key % 2),
        }

    def compare(self, rows, hz, drift):
        current = Search(rows, 1, self.engine).query(hz, drift)
        self.assertEqual(current, reference(group(rows, DEFAULT_CUT), len(rows) // 6, hz, drift))
        return current["matches"]

    def test_sweep_against_all_pairs(self):
        rng = np.random.default_rng(20261216)
        rows = [
            self.row(i, k, 7100 + rng.uniform(-0.002, 0.002), rng.integers(-40, 41) / 20)
            for i in range(6)
            for k in range(32)
        ]
        rng.shuffle(rows)
        for hz, rate in [(0, 0), (2.8, 0.1), (300, 0.25), (4500, 4.0)]:
            self.compare(rows, hz, rate)

    def test_equal_frequencies_and_buffer_growth(self):
        rows = [self.row(i, k, 7250.0, 0.0) for k in range(4) for i in range(6)]
        self.assertEqual(len(self.compare(rows, 0, 0)), 15 * 2 * 16)
        self.assertEqual(Search(rows, 1, self.engine, 6.0).query()["matches"], [])

    def test_negative_drift_and_tolerance_edge(self):
        rows = [self.row(0, 0, 7255.0, -2.0), self.row(5, 1, 7255.0 - 0.003, -1.90)]
        self.assertEqual([m["mode"] for m in self.compare(rows, 1, 0.1)], ["linear"])
        self.assertFalse(self.compare(rows, 1, 0.099))
        rows[1]["mhz"] = 7255.0 + 2**-19
        hz = 2**-19 * 1e6
        self.assertEqual([m["mode"] for m in self.compare(rows, hz, 0.1)], ["midpoint"])
        self.assertFalse(self.compare(rows, np.nextafter(hz, 0.0), 0.1))

    def test_input_invalidation_and_incomplete_scan(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            day = root / "strip"
            day.mkdir()
            key = "C26-b9-f100352"
            meta = {
                s: {
                    "header": {
                        "shape": [49, 1, 1000000],
                        "foff": -1e-6,
                        "tsamp": 6,
                        "tstart": 61027 + 0.01 * i,
                    },
                    "windows": {key: {"frequency_mhz": 7255.0}},
                }
                for i, s in enumerate(SCANS)
            }
            (day / "samples.json").write_text(json.dumps(meta))
            path = day / "events.csv"
            with path.open("w", newline="") as fp:
                w = csv.writer(fp)
                w.writerow(
                    [
                        "scan",
                        "window_id",
                        "dt_s",
                        "df_hz",
                        "rate_hz_s",
                        "score",
                        "start_row",
                        "duration_rows",
                        "center_mhz",
                        "offset_bin_at_scan_midpoint",
                        "band",
                        "method",
                        "role",
                        "threshold",
                        "exceeds",
                    ]
                )
                for i, s in enumerate(SCANS):
                    w.writerow(
                        [
                            s,
                            key,
                            6,
                            -1,
                            0,
                            6.1,
                            1,
                            2,
                            7255,
                            0,
                            "C26",
                            "shape",
                            ROLES[i],
                            DEFAULT_CUT,
                            True,
                        ]
                    )

            def run(cut=DEFAULT_CUT):
                return prepare(root, ["strip"], "strip", self.engine, cut, root / "cache").query()

            first = run()
            self.assertEqual(first, run())
            self.assertEqual(len(first["matches"]), 30)
            self.assertEqual(run(7.0), run(7.0))
            self.assertFalse(run(7.0)["matches"])
            path.write_text(path.read_text().replace(",6.1,", ",6.2,", 1))
            self.assertNotEqual(run(), first)
            path.write_text("\n".join(path.read_text().splitlines()[:-1]))
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                run()


if __name__ == "__main__":
    unittest.main()
