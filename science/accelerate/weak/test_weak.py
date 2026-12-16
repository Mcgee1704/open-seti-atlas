"""Small deterministic tests without an archive or a GPU."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
from dense import bank, variant
from fft_bench import compare
from overlap import verify
from pilot import line
from raw_channel import CHANNEL, DATA, ETAG, HEAD, URL, inspect, validated_index
from refine import refine
from stack import RATES, SCANS, geometry, kernels, normalize
from voltage import iq


def packet():
    hdr = {
        "BLOCSIZE": DATA,
        "OBSNCHAN": 64,
        "NPOL": 4,
        "NBITS": 8,
        "OVERLAP": 0,
        "PKTSIZE": 8192,
        "PKTIDX": 16384,
        "DIRECTIO": 1,
        "SCAN": 13,
        "STT_IMJD": 61027,
        "STT_SMJD": 17226,
        "NDROP": 0,
        "DROPBLK": 0,
        "NPKT": 16384,
        "CHAN_BW": -2.9296875,
        "OBSFREQ": 1595.21484375,
        "BACKEND": "'GUPPI   '",
        "TBIN": 3.41333333333333e-7,
    }
    h = "".join(f"{k:<8}= {v}".ljust(80) for k, v in hdr.items()).ljust(
        6720
    ) + "END".ljust(80)
    return h.encode().ljust(HEAD, b"\0") + bytes(CHANNEL)


def scans():
    return {
        s: {
            "header": {
                "tsamp": 6.084537,
                "foff": -2.79396772e-6,
                "fch1": 7210,
                "shape": [49, 1, 1],
                "tstart": 61027 + i * 319 / 86400,
            }
        }
        for i, s in enumerate(SCANS)
    }


class Checks(unittest.TestCase):
    def test_explicit_statistic(self):
        from stack import Engine

        with self.assertRaises(TypeError):
            Engine(None, None)
        with self.assertRaises(TypeError):
            Engine(None, None, repeat=None)

    def test_hash_drop_and_packet_order(self):
        buf = packet()
        rec = inspect(buf, 1)
        verify(buf, 1, rec)
        for data in [
            buf[:-1],
            buf[:-1] + b"a",
            buf.replace(b"NDROP   = 0", b"NDROP   = 1"),
        ]:
            with self.assertRaises(ValueError):
                verify(data, 1, rec)
        with self.assertRaises(ValueError):
            inspect(buf, 2)

    def test_reject_replaced_index(self):
        with TemporaryDirectory() as d:
            f = Path(d) / "index.json"
            f.write_text(json.dumps({"url": URL, "etag": ETAG, "records": [{}] * 80}))
            with self.assertRaises(ValueError):
                validated_index(f.parent)

    def test_overlap_suppresses_bad_result(self):
        buf = packet()
        index = {"url": URL, "etag": ETAG, "records": [inspect(buf, 1)] * 80}
        # Every block after the first has the wrong counter. No result may escape.
        with (
            patch("overlap.validated_index", return_value=index),
            patch("pathlib.Path.read_bytes", return_value=buf),
        ):
            from overlap import pipeline

            with self.assertRaises(ValueError):
                pipeline(Path("."), lambda raw: 1)

    def test_iq_layout(self):
        x = np.array([[-10, 7, 3, -4], [2, 3, 7, -6]], "i1")
        np.testing.assert_array_equal(iq(x, 0), [-10 + 7j, 2 + 3j])
        np.testing.assert_array_equal(iq(x, 1), [3 - 4j, 7 - 6j])

    def test_threshold_membership(self):
        a = np.zeros(200)
        a[1:3] = [1, 2]
        self.assertTrue(compare(a, a)["accepted"])
        b = a.copy()
        b[1] = 0
        self.assertEqual(compare(a, b)["lost"], 1)
        self.assertFalse(compare(a, b)["accepted"])

    def test_geometry_and_kernels(self):
        m = scans()
        g = geometry(m)
        start, w = kernels(g)
        self.assertEqual(len(np.unique(RATES)), 241)
        self.assertTrue(start.min() >= 0 and start.max() + 1025 < 1801)
        np.testing.assert_allclose(np.sum(w**2, axis=2), 1, atol=2e-7)
        m.pop(SCANS[0])
        with self.assertRaises(ValueError):
            geometry(m)

    def test_new_frequency_keeps_old_inputs(self):
        x = np.random.default_rng(42).standard_gamma(
            34, size=(294, 1801), dtype=np.float32
        )
        g = geometry(scans())
        off = x[49:98].copy()
        line(x, g, 0.1006, 10.22, 5, True)
        np.testing.assert_array_equal(x[49:98], off)
        before = x.copy()
        rate, freq = refine(x, g, (0, 0.1, 10.0))
        self.assertLess(abs(freq - 10.22), 0.15)
        self.assertLess(abs(rate - 0.1006), 0.0005)
        np.testing.assert_array_equal(x, before)
        x[0, 0] = 0
        with self.assertRaises(ValueError):
            normalize(x)

    def test_dense_shape_guard(self):
        self.assertIn("tri=", variant(bank.source(), "balanced"))
        with self.assertRaises(ValueError):
            variant("wrong", "centered")
