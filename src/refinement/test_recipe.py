"""Guard the reference frame and final-review quality requirements."""
import json
from pathlib import Path
import tempfile
import unittest

from src.refinement.run import load_recipe


class RecipeTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        root = Path(self.directory.name)
        baseline = root / "baseline.blend"
        baseline.touch()
        self.path = root / "recipe.json"
        self.recipe = {
            "feature": "test_r1",
            "baseline": str(baseline),
            "build": "candidate",
            "views": [{
                "name": "winter",
                "camera": "CAM_REAR_A",
                "light": "below",
                "size": [6356, 3256],
                "crop": [3400, 1200, 5200, 2000],
                "reference": "reference/rear-winter.png",
            }],
        }
        self.view = self.recipe["views"][0]

    def load(self):
        self.path.write_text(json.dumps(self.recipe))
        return load_recipe(self.path)

    def test_native_detail_defaults_to_24_samples(self):
        self.assertEqual(self.load()["views"][0]["samples"], 24)

    def test_rejects_scaled_plate(self):
        self.view["size"] = [3178, 1628]
        self.view["crop"] = [100, 100, 200, 200]
        with self.assertRaisesRegex(ValueError, "native frame"):
            self.load()

    def test_rejects_crop_outside_frame(self):
        self.view["crop"] = [3400, 1200, 6400, 2000]
        with self.assertRaisesRegex(ValueError, "pixel bounds"):
            self.load()

    def test_rejects_wrong_locked_camera(self):
        self.view["camera"] = "CAM_REAR_B"
        with self.assertRaisesRegex(ValueError, "locked camera"):
            self.load()

    def test_rejects_preview_sampling_for_review(self):
        self.view["samples"] = 4
        with self.assertRaisesRegex(ValueError, "at least 16"):
            self.load()
