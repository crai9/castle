"""Guard the reference frame and final-review quality requirements."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

from src.refinement import run
from src.refinement.evidence import check_registered_camera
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

    def test_rolled_pose_has_no_plate_and_keeps_the_full_review_minimum(self):
        self.view.pop("reference")
        self.view.pop("camera")
        self.view.update(pose=[[0, -8, 0], [0, 0, 0], 36], pose_roll_deg=90,
                         size=[2400, 1200], crop=[0, 0, 2400, 1200])
        v = self.load()["views"][0]
        rows = np.array([[0., 0., 2., 0.], [-4., 0., 0., 0.],
                         [0., 0., 0., 0.], [0., 1., 0., 8.]])
        check_registered_camera(v, rows)
        with self.assertRaises(AssertionError):
            check_registered_camera(v, np.eye(4))
        self.view.update(size=[1200, 600], crop=[0, 0, 1200, 600])
        with self.assertRaisesRegex(ValueError, "2400"):
            self.load()

    def test_rolled_pose_cannot_change_a_locked_or_fitted_camera(self):
        self.view.update(pose_roll_deg=-1.1)
        with self.assertRaisesRegex(ValueError, "free centred"):
            self.load()
        self.fitted()
        with self.assertRaisesRegex(ValueError, "free centred"):
            self.load()
        for key in ("inspection", "reference"):
            self.view.pop(key)
        for bad in (float("nan"), False, [2]):
            self.view["pose_roll_deg"] = bad
            with self.assertRaisesRegex(ValueError, "finite roll"):
                self.load()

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

    def fitted(self):
        # Exercise the full digest and frame checks in a source-only checkout.
        root = self.path.parent
        if not (root / "reference").exists():
            (root / "reference").mkdir()
            (root / "specs/study").mkdir(parents=True)
            image = root / "reference/towers-low-angle.png"
            Image.new("L", (2010, 1550)).save(image)
            spec = json.loads((run.ROOT / "specs/study/references.json").read_text())
            spec["images"][image.name]["sha256"] = run.digest(image)
            (root / "specs/study/references.json").write_text(json.dumps(spec))
            self.enterContext(patch.object(run, "ROOT", root))
        self.view.pop("camera", None)
        self.view.update(
            reference="reference/towers-low-angle.png",
            size=[2010, 1550], crop=[1000, 70, 1950, 1300],
            pose=[[0, -10, 0], [0, 0, 0], 36],
            inspection={"roll_deg": 90, "principal_offset_px": [201, -100.5]},
        )

    def test_missing_or_changed_original_is_rejected_before_render(self):
        self.fitted()
        path = self.path.parent / self.view["reference"]
        path.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "plate changed"):
            self.load()
        path.unlink()
        with self.assertRaisesRegex(ValueError, "Missing local original"):
            self.load()

    def test_inspection_uses_the_native_roll_and_principal_point(self):
        self.fitted()
        v = self.load()["views"][0]
        self.assertEqual(v["samples"], 24)
        # Forward +Y. Positive roll sends camera right to +Z. Principal
        # point displacement is in the uncropped, top-left image plane.
        m = np.array([[0, .2, 2, 2], [-4020/1550, 201/1550, 0, 2010/1550],
                      [0, 0, 0, 0], [0, 1, 0, 10]])
        check_registered_camera(v, m)
        m[0, 1] = 0
        with self.assertRaises(AssertionError):
            check_registered_camera(v, m)

    def test_inspection_cannot_override_a_locked_reference(self):
        self.fitted()
        self.view.update(reference="reference/rear-winter.png", size=[6356, 3256])
        with self.assertRaisesRegex(ValueError, "independent"):
            self.load()

    def test_night_lighting_preserves_the_physical_lamp_list(self):
        self.fitted()
        lamps = [[-12, 8, 23, 54.2, 0.067], [104.1, 87.3, 44.2, 115, 0.8]]
        for light in ("night", "dusk", "moonlit", "moonfog", "lowmist"):
            with self.subTest(light=light):
                self.view.update(light=light, lamps=lamps)
                self.assertEqual(self.load()["views"][0]["lamps"], lamps)

    def test_lamps_require_a_finite_position_power_and_radius(self):
        self.fitted()
        self.view.update(light="dusk")
        for lamps in (None, {}, [[1, 2]], [[0, 0, 0, True, 1]], [[0, 0, 0, -1, 1]],
                      [[0, 0, 0, 50, 0]], [[float("nan"), 0, 0, 25, 1]]):
            with self.subTest(lamps=lamps), self.assertRaisesRegex(ValueError, "lamp"):
                self.view["lamps"] = lamps
                self.load()

    def test_locked_lighting_is_preserved(self):
        for light in ("night", "moonlit", "moonfog", "lowmist"):
            self.view["light"] = light
            with self.assertRaisesRegex(ValueError, "independent inspection"):
                self.load()
        self.view.update(light="below", lamps=[[30, 22, 12, 20, .3]])
        with self.assertRaisesRegex(ValueError, "Point lamps"):
            self.load()

    def test_inspection_rejects_an_existing_camera(self):
        self.view["inspection"] = {"roll_deg": 0, "principal_offset_px": [0, 0]}
        with self.assertRaisesRegex(ValueError, "inspection pose"):
            self.load()

    def test_inspection_checks_the_full_frame_and_finite_parameters(self):
        self.fitted()
        self.view["size"] = [2010, 1551]
        with self.assertRaisesRegex(ValueError, "native frame"):
            self.load()
        self.fitted()
        for bad in ({"roll_deg": float("nan")}, {"principal_offset_px": [4]},
                    {"roll_deg": "90"}, {"principal_offset_px": [1, float("inf")]}):
            self.fitted()
            self.view["inspection"].update(bad)
            with self.assertRaises(ValueError):
                self.load()

    def test_placement_probe_requires_a_vector_and_a_private_candidate(self):
        self.recipe["candidate_east_translation_m"] = [1, 2]
        with self.assertRaisesRegex(ValueError, "translation"):
            self.load()
        self.recipe.update(candidate_east_translation_m=[1, 2, 3], build="rear",
                           source=self.recipe["baseline"])
        with self.assertRaisesRegex(ValueError, "translation"):
            self.load()

    def test_independent_placement_offsets_on_both_sides(self):
        self.recipe["baseline_east_translation_m"] = [1.2, -3, 0]
        self.assertNotIn("candidate_east_translation_m", self.load())
        self.recipe["candidate_east_translation_m"] = [2, 3, 4]
        self.assertEqual(self.load()["baseline_east_translation_m"], [1.2, -3, 0])
        for bad in ([1, 2, float("nan")], [1, 2], [False, 2, 3], None):
            self.recipe["baseline_east_translation_m"] = bad
            with self.assertRaisesRegex(ValueError, "baseline_east_translation_m"):
                self.load()
        self.recipe.update(baseline_east_translation_m=[0, 1, 2], build="campus",
                           source=self.recipe["baseline"])
        with self.assertRaisesRegex(ValueError, "baseline_east_translation_m"):
            self.load()
