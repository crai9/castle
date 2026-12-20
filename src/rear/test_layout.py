"""Fast checks for the reversible masses. The saved-scene gates run in Blender."""

import unittest
from collections import Counter
from pathlib import Path
import json

import numpy as np
from . import fronts, high, shelves
from .mass import A, Masses, hit, xy, sd


class LayoutTests(unittest.TestCase):
    def test_horizontal_depth(self):
        for u, v, d in shelves.ROAD_PICKS + [(4250, 670, 230), (3991, 23, 200)]:
            s, dist, z = hit(u, v, d)
            q = xy(s, dist)
            np.testing.assert_allclose(sd(*q), [s, d], atol=1e-8)
            np.testing.assert_allclose(A.project([*q, z]), [u, v], atol=1e-8)

    def test_closed_and_outward(self):
        for key in "ABC":
            m = Masses()
            for mod in (fronts, high, shelves):
                mod.build(m, key)
            for name, (v, faces) in m.parts.items():
                with self.subTest(key=key, name=name):
                    edges = Counter(
                        (i, j) for f in faces for i, j in zip(f, f[1:] + f[:1])
                    )
                    self.assertTrue(
                        all(n == 1 and edges[j, i] == 1 for (i, j), n in edges.items())
                    )
                    tri = v[
                        [
                            (a, b, c)
                            for a, *rest in faces
                            for b, c in zip(rest, rest[1:])
                        ]
                    ]
                    self.assertGreater(np.linalg.det(tri).sum(), 0)

    def test_archived_sets(self):
        records = json.loads(
            (
                Path(__file__).resolve().parents[2] / "specs/rear/history/layout.json"
            ).read_text()
        )["variants"]
        self.assertEqual(set(records), {"base", "A", "B", "C"})
        for key, case in records.items():
            self.assertTrue(all(case["checks"].values()))
            self.assertEqual(case["counts"], [27, 825, 3, 9, 7, 7755])
            self.assertEqual(case["views"]["below"]["bridge_daylight"], 1850)
            if key != "base":
                self.assertEqual(case["views"]["B"]["gallery_x4250"], [None] * 3)
                np.testing.assert_allclose(
                    case["views"]["A"]["gallery_x4250"], [670, 777, 874], atol=2
                )
                self.assertGreaterEqual(case["slab"]["rock_z_at_edge"], 57.999)
                for name in ("road", "stairs", "lower", "third_arch"):
                    self.assertFalse(case["probes"][name]["misses"])
                    self.assertFalse(case["probes"][name]["centre_obstacles"])

    def test_promoted_rear_layout_parts(self):
        from src.greybox import rear_layout

        groups = rear_layout.layout_parts()
        self.assertGreaterEqual(len(groups), 25)
        for group_name, builder in groups.items():
            self.assertTrue(builder.parts, f"Empty proxy group: {group_name}")
            for part_name, (v, faces) in builder.parts.items():
                with self.subTest(group=group_name, part=part_name):
                    edges = Counter(
                        (i, j) for f in faces for i, j in zip(f, f[1:] + f[:1])
                    )
                    self.assertTrue(
                        all(n == 1 and edges[j, i] == 1 for (i, j), n in edges.items()),
                        f"Non-manifold solid {group_name}/{part_name}",
                    )
                    tri = (v - v[0])[
                        [
                            (a, b, c)
                            for a, *rest in faces
                            for b, c in zip(rest, rest[1:])
                        ]
                    ]
                    self.assertGreater(
                        np.linalg.det(tri).sum(),
                        0.0,
                        f"Inverted solid {group_name}/{part_name}",
                    )


if __name__ == "__main__":
    unittest.main()
