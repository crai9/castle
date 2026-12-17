"""Fast host checks for Pass 3 architectural shells, clearances and published evidence."""

from collections import Counter
import json
from pathlib import Path
import unittest

import numpy as np
from PIL import Image

from .pass3 import block, gallery, terrain, towers
from .pass3.common import PUBLIC, ShellBuilder, point, un

ROOT = Path(__file__).resolve().parents[2]


class Pass3Tests(unittest.TestCase):
    def test_gallery_coordinate_roundtrip(self):
        for u, n in [(-51.6, 18.0), (-26.0, 28.0), (-6.0, 32.7), (1.85, 24.8), (15.0, 24.6)]:
            x, y = point(u, n)
            u2, n2 = un(x, y)
            np.testing.assert_allclose([u2, n2], [u, n], atol=1e-9)

    def test_all_pass3_solids_closed_and_outward(self):
        for mode in ("refined", "altA"):
            b = ShellBuilder()
            gallery.build(b)
            towers.build(b)
            block.build(b)
            terrain.build(b, ground_mode=mode, include_context=True)
            for name, (v, faces) in b.parts.items():
                with self.subTest(mode=mode, name=name):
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

    def test_published_pass3_evidence(self):
        records = json.loads((PUBLIC / "measurements.json").read_text())["variants"]
        self.assertEqual(set(records), {"refined", "groundA"})
        for key, case in records.items():
            self.assertTrue(all(case["checks"].values()))
            self.assertEqual(case["counts"], [27, 825, 3, 9, 7, 7755])
            self.assertEqual(case["views"]["below"]["bridge_daylight"], 1850)
            self.assertEqual(case["views"]["below"]["new_sky_loss_above_v190"], 0)
            self.assertTrue(case["views"]["above"]["four_aerial_crowns_identical"])
            np.testing.assert_allclose(
                case["views"]["A"]["gallery_x4250_projected"], [670, 777, 874], atol=2.0
            )
            self.assertGreaterEqual(case["views"]["A"]["far_peak_cap_pixels"], 9500)
            self.assertGreaterEqual(case["probes"]["lantern_to_landing_tread_m"], 2.0)
            self.assertGreaterEqual(case["slab"]["rock_z_at_edge"], 57.999)
            self.assertEqual(case["slab"]["edge_y"], 52.0 if key == "refined" else 66.0)
            self.assertEqual(
                case["probes"]["arcade_foot_z"], 56.0 if key == "refined" else -9.0
            )
            for rname in ("stairs", "courtyard", "third_arch", "road", "lower"):
                self.assertFalse(case["probes"][rname]["misses"])
                self.assertFalse(case["probes"][rname]["centre_obstacles"])
            for fname, fstat in case["probes"]["foundations"].items():
                self.assertLessEqual(fstat["max_air"], 0.001, (key, fname))
            for title, view in case["views"].items():
                with Image.open(PUBLIC / key / f"{title}.jpg") as im:
                    self.assertEqual(list(im.size), view["size"])
                if title in ("A", "B", "above", "below"):
                    with Image.open(PUBLIC / key / f"{title}_edges.png") as im:
                        self.assertEqual(list(im.size), view["size"])
            for drawing in ("plan.png", "sections.png"):
                with Image.open(PUBLIC / key / drawing) as im:
                    im.verify()
        for sheet in ("comparison_sheet.jpg", "spatial_sheet.jpg"):
            with Image.open(PUBLIC / sheet) as im:
                im.verify()
        self.assertTrue((PUBLIC / "index.html").is_file())


if __name__ == "__main__":
    unittest.main()
