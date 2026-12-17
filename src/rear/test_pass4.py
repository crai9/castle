"""Fast host checks for Pass 4 left approach, middle roofs, clearances and published evidence."""

from collections import Counter
import json
from pathlib import Path
import unittest

import numpy as np
from PIL import Image

from .pass4 import left_approach, middle_roofs, middle_spire, road
from .pass4.common import PUBLIC, ShellBuilder, sd, xy

ROOT = Path(__file__).resolve().parents[2]


class Pass4Tests(unittest.TestCase):
    def test_sd_coordinate_roundtrip(self):
        for s_val, d_val in [(-92.76, 228.5), (-87.72, 226.0), (-74.31, 204.5), (-44.3, 226.5), (-4.33, 240.0)]:
            x, y = xy(s_val, d_val)
            s2, d2 = sd(x, y)
            np.testing.assert_allclose([s2, d2], [s_val, d_val], atol=1e-9)

    def test_road_geometry_constraints(self):
        m = road.road_metrics()
        self.assertGreaterEqual(m["min_width_m"], 4.0)
        self.assertLessEqual(m["max_grade_pct"], 15.5)
        self.assertAlmostEqual(m["start_z"], 57.0, places=2)
        self.assertAlmostEqual(m["end_z"], 71.0, places=2)

    def test_all_pass4_solids_closed_and_outward(self):
        b = ShellBuilder(prefix="P4_")
        road.build(b)
        left_approach.build(b)
        middle_roofs.build(b)
        middle_spire.build(b)
        self.assertGreater(len(b.parts), 400)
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

    def test_published_pass4_evidence(self):
        records = json.loads((PUBLIC / "measurements.json").read_text())["variants"]
        self.assertEqual(set(records), {"refined"})
        case = records["refined"]
        self.assertTrue(all(case["checks"].values()))
        self.assertEqual(case["counts"], [27, 825, 3, 9, 7, 7755])
        self.assertEqual(case["views"]["below"]["bridge_daylight"], 1850)
        self.assertEqual(case["views"]["below"]["new_sky_loss_above_v190"], 0)
        self.assertTrue(case["views"]["above"]["four_aerial_crowns_identical"])

        # Pass 4 landmark & 7-bay alignment checks
        view_a = case["views"]["A"]
        for cap in ("P4_WestConeCap", "P4_InnerConeCap", "P4_LeftLanternCap", "P4_MiddleSpireCap"):
            np.testing.assert_allclose(view_a["landmarks"][cap]["delta"], [0.0, 0.0], atol=1.5)
        self.assertLessEqual(max(abs(x) for x in view_a["middle_pier_x_delta"]), 2.0)

        # Pass 3 regression guards
        np.testing.assert_allclose(view_a["gallery_x4250_projected"], [670, 777, 874], atol=2.0)
        self.assertGreaterEqual(view_a["far_peak_cap_pixels"], 9500)
        self.assertGreaterEqual(case["probes"]["lantern_to_landing_tread_m"], 2.0)
        self.assertEqual(case["slab"]["edge_y"], 52.0)
        self.assertEqual(case["probes"]["arcade_foot_z"], 56.0)

        # Road, East Wing return, circulation & foundations
        self.assertFalse(case["probes"]["road_corridor_obstacles"])
        self.assertGreater(case["probes"]["east_wing_return_overlap_tris"], 0)
        for rname in ("road", "middle_alley", "stairs", "courtyard", "third_arch", "lower"):
            self.assertFalse(case["probes"][rname]["misses"], rname)
            self.assertFalse(case["probes"][rname]["centre_obstacles"], rname)
        for fname, fstat in case["probes"]["foundations"].items():
            self.assertLessEqual(fstat["max_air"], 0.001, fname)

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
