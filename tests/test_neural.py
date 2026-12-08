import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from atlas import neural, pipeline


class NeuralModelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rng = np.random.default_rng(42)
        samples = rng.normal(0.0, 0.008, (1024, neural.ROWS, neural.WIDTH))
        cls.model = neural.fit(samples[:768], samples[768:896], samples[896:], {"fixture": "synthetic"})

    def test_injections_rank_above_reference_controls(self):
        self.assertGreater(self.model["evaluation_injection_recall"], 0.95)
        self.assertLess(self.model["evaluation_negative_flag_rate"], 0.07)

    def test_worker_freezes_weights_and_rejects_modified_model(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            on = np.ones((24, 128), dtype=np.float32)
            off = on.copy()
            on[:, 50] *= 1.21
            encoded_model = json.dumps(self.model, sort_keys=True)
            meta = {
                "schema": pipeline.SCHEMA, "model": neural.MODEL,
                "model_sha256": hashlib.sha256(encoded_model.encode()).hexdigest(),
                "start_channel": 0, "channels": 128, "first_mhz": 1000.0,
                "step_mhz": -0.003, "sample_s": 1.0, "sources": {},
            }
            unit = path / "unit.npz"
            result = path / "result.json"
            np.savez(unit, metadata=json.dumps(meta), on=on, off=off, network=encoded_model)
            pipeline.analyze(unit, result)
            scores = pipeline.read_json(result)["candidates"]
            self.assertTrue(any(flag["channel"] == 50 and not flag["also_in_reference"] for flag in scores))

            np.savez(unit, metadata=json.dumps(meta), on=on, off=off, network=encoded_model + " ")
            with self.assertRaisesRegex(ValueError, "Neural model checksum"):
                pipeline.analyze(unit, result)


if __name__ == "__main__":
    unittest.main()
