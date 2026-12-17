"""Fast host checks for Pass 5 foreground enclosure, lower descent, joints and published evidence."""

from collections import Counter
import json
from pathlib import Path
import unittest

import numpy as np
from PIL import Image

from .pass5 import descent, enclosure
from .pass5.common import PUBLIC, ShellBuilder

ROOT = Path(__file__).resolve().parents[2]


class Pass5Tests(unittest.TestCase):
    def test_all_pass5_solids_closed_and_outward(self):
        b = ShellBuilder(prefix="P5_")
        enclosure.build(b)
        descent.build(b)
        self.assertGreater(len(b.parts), 350)
        for name, (v, faces) in b.parts.items():
            with self.subTest(name=name):
                edges = Counter(
                    (i, j) for f in faces for i, j in zip(f, f[1:] + f[:1])
                )
                self.assertTrue(
                    all(n == 1 and edges[j, i] == 1 for (i, j), n in edges.items())
                )
                tri = v[
                    [
                        (a, b_, c)
                        for a, *rest in faces
                        for b_, c in zip(rest, rest[1:])
                    ]
                ]
                self.assertGreater(np.linalg.det(tri).sum(), 0)

    def test_published_pass5_evidence(self):
        records = json.loads((PUBLIC / "measurements.json").read_text())["variants"]
        self.assertEqual(set(records), {"refined"})
        case = records["refined"]
        self.assertTrue(all(case["checks"].values()))
        self.assertEqual(case["counts"], [27, 825, 3, 9, 7, 7755])
        self.assertEqual(case["views"]["below"]["bridge_daylight"], 1850)
        self.assertEqual(case["views"]["below"]["new_sky_loss_above_v190"], 0)
        self.assertTrue(case["views"]["above"]["four_aerial_crowns_identical"])

        # Pass 5 enclosure joints resolved
        ej = case["probes"]["enclosure_joints"]
        self.assertGreater(ej["drum_to_front_wall_overlap_tris"], 0)
        self.assertGreater(ej["front_wall_to_projection_overlap_tris"], 0)
        self.assertGreater(ej["projection_to_short_return_overlap_tris"], 0)
        self.assertGreater(ej["chimney_gable_to_low_roof_overlap_tris"], 0)
        self.assertGreaterEqual(ej["front_wall_to_chimney_gable_gap_m"], 1.2)

        # Pass 5 landmarks & Pass 3/4 regression guards
        view_a = case["views"]["A"]
        np.testing.assert_allclose(view_a["landmarks"]["drum_crown"]["delta"], [0.0, 0.0], atol=4.0)
        np.testing.assert_allclose(view_a["landmarks"]["P5_ProjectionCap"]["delta"], [0.0, 0.0], atol=4.0)
        np.testing.assert_allclose(view_a["landmarks"]["chimney_cap"]["delta"], [0.0, 0.0], atol=4.0)
        for cap in ("P4_WestConeCap", "P4_InnerConeCap", "P4_LeftLanternCap", "P4_MiddleSpireCap"):
            np.testing.assert_allclose(view_a["landmarks"][cap]["delta"], [0.0, 0.0], atol=1.5)
        self.assertLessEqual(max(abs(x) for x in view_a["middle_pier_x_delta"]), 2.0)
        np.testing.assert_allclose(view_a["gallery_x4250_projected"], [670, 777, 874], atol=2.0)
        self.assertGreaterEqual(view_a["far_peak_cap_pixels"], 9500)

        # Foundations & bidirectional circulation strips
        self.assertGreaterEqual(len(case["probes"]["foundations"]), 40)
        for fname, fstat in case["probes"]["foundations"].items():
            self.assertLessEqual(fstat["max_air"], 0.001, fname)
        for rname in ("enclosure_walk", "lower", "lower_shelf", "road", "middle_alley", "stairs", "courtyard", "third_arch"):
            self.assertFalse(case["probes"][rname]["misses"], rname)
            self.assertFalse(case["probes"][rname]["centre_obstacles"], rname)

        # Image & viewer files integrity
        for title, view in case["views"].items():
            with Image.open(PUBLIC / "refined" / f"{title}.jpg") as im:
                self.assertEqual(list(im.size), view["size"])
            if title in ("A", "B", "above", "below"):
                with Image.open(PUBLIC / "refined" / f"{title}_edges.png") as im:
                    self.assertEqual(list(im.size), view["size"])
        for drawing in ("plan.png", "sections.png"):
            with Image.open(PUBLIC / "refined" / drawing) as im:
                im.verify()
        for sheet in ("comparison_sheet.jpg", "spatial_sheet.jpg"):
            with Image.open(PUBLIC / sheet) as im:
                im.verify()
        self.assertTrue((PUBLIC / "index.html").is_file())


if __name__ == "__main__":
    unittest.main()
