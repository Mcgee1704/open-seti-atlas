import importlib.util
import tempfile
import unittest
from pathlib import Path

import numpy as np


@unittest.skipUnless(importlib.util.find_spec("torch"), "optional PyTorch dependency is not installed")
class MLCheckpointTest(unittest.TestCase):
    def test_models_train_calibrate_and_reload(self):
        from atlas import ml
        from atlas.compute import ComputeBudget

        rng = np.random.default_rng(42)
        budget = ComputeBudget(1, 8, 100)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            training, calibration = path / "train.npz", path / "calibration.npz"
            for filename in (training, calibration):
                patches = rng.normal(0, 0.025, (48, *ml.PATCH_SHAPE)).astype(np.float32)
                patches[24:, :, 15] += 2
                ml.save_npz(filename, x=patches, y=np.repeat((0, 1), 24), format=ml.FORMAT,
                            group=np.repeat(filename.stem, 48))
            for kind in ("rfi", "anomaly"):
                checkpoint = path / f"{kind}.pt"
                stats = ml.train(kind, training, calibration, checkpoint, "cpu", 2, "synthetic", budget)
                model, info = ml.load_checkpoint(checkpoint, kind, ml.configure_device("cpu", budget))
                self.assertEqual(info["threshold"], stats["threshold"])
                self.assertEqual(info["provenance"], "synthetic")
                self.assertFalse(any(weight.is_cuda for weight in model.parameters()))
