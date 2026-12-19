"""Fast host checks for Pass 4 left approach, middle roofs, clearances and published evidence."""

from collections import Counter
import json
from pathlib import Path
import unittest

import numpy as np

from .approach import left_approach, middle_roofs, middle_spire, road
from .approach.common import ShellBuilder, sd, xy

ROOT = Path(__file__).resolve().parents[2]


class Pass4Tests(unittest.TestCase):
    def test_sd_coordinate_roundtrip(self):
        for s_val, d_val in [
            (-92.76, 228.5),
            (-87.72, 226.0),
            (-74.31, 204.5),
            (-44.3, 226.5),
            (-4.33, 240.0),
        ]:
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
                edges = Counter((i, j) for f in faces for i, j in zip(f, f[1:] + f[:1]))
                self.assertTrue(
                    all(n == 1 and edges[j, i] == 1 for (i, j), n in edges.items())
                )
                tri = v[
                    [(a, b_, c) for a, *rest in faces for b_, c in zip(rest, rest[1:])]
                ]
                self.assertGreater(np.linalg.det(tri).sum(), 0)

    def test_approach_tips_and_reveals(self):
        from .mass import A, FRAME

        b = ShellBuilder()
        left_approach.build(b)
        for name, uv in (
            ("LeftLanternCap", (1346, 595)),
            ("WestConeCap", (1150, 910)),
            ("InnerConeCap", (1239, 910)),
        ):
            vertices, _ = b.parts[name]
            np.testing.assert_allclose(A.project(vertices[vertices[:, 2].argmax()]), uv, atol=1)

        def front(name):
            vertices, _ = b.parts[name]
            return ((vertices[:, :2] - A.origin[:2]) @ FRAME[1]).min()

        for pane, jamb in (
            ("LeftLantern_PaneStage1_6", "LeftLantern_Stage1Jamb0_6"),
            ("LeftLantern_PaneTwin0_6", "LeftLantern_Twin0Jamb0_6"),
            ("LeftGable_Win_Glass", "LeftGable_Win_Jamb1"),
        ):
            self.assertGreater(front(pane) - front(jamb), 0.30, pane)
        core, _ = b.parts["LeftLantern_BelfryCore"]
        foil, _ = b.parts["LeftLantern_Foil0_6"]
        self.assertLess(core[:, 2].max(), foil[:, 2].min())

    def test_road_lights_and_level_stop(self):
        from .finish_middle import role
        from .mass import A, FRAME

        b = ShellBuilder()
        road.build(b)
        for i, (_, _, uv) in enumerate(road._LAMPS):
            name = f"ApproachRoad_Lamp{i}"
            v, _ = b.parts[name]
            self.assertEqual(role(name, b.materials[name]), "STUDY_LanternGlass")
            np.testing.assert_allclose(A.project(v.mean(0)), uv, atol=20)
        deck, _ = b.parts["ApproachRoad_Deck"]
        floor = deck[deck[:, 2] > 70.99]
        stop, _ = b.parts["ApproachRoad_Stop"]
        near = ((stop[:, :2] - A.origin[:2]) @ FRAME[1]).min()
        self.assertGreater(near, road.ROAD_CENTRELINE[-1, 1] + 0.34)
        self.assertGreater(((floor[:, :2] - A.origin[:2]) @ FRAME[1]).max(), near)
        self.assertAlmostEqual(deck[:, 2].max(), 71.0)

    def test_archived_pass4_evidence(self):
        records = json.loads(
            (
                Path(__file__).resolve().parents[2] / "specs/rear/history/pass4.json"
            ).read_text()
        )["variants"]
        self.assertEqual(set(records), {"refined"})
        case = records["refined"]
        self.assertTrue(all(case["checks"].values()))
        self.assertEqual(case["counts"], [27, 825, 3, 9, 7, 7755])
        self.assertEqual(case["views"]["below"]["bridge_daylight"], 1850)
        self.assertEqual(case["views"]["below"]["new_sky_loss_above_v190"], 0)
        self.assertTrue(case["views"]["above"]["four_aerial_crowns_identical"])

        # Pass 4 landmark & 7-bay alignment checks
        view_a = case["views"]["A"]
        for cap in (
            "P4_WestConeCap",
            "P4_InnerConeCap",
            "P4_LeftLanternCap",
            "P4_MiddleSpireCap",
        ):
            np.testing.assert_allclose(
                view_a["landmarks"][cap]["delta"], [0.0, 0.0], atol=1.5
            )
        self.assertLessEqual(max(abs(x) for x in view_a["middle_pier_x_delta"]), 2.0)

        # Pass 3 regression guards
        np.testing.assert_allclose(
            view_a["gallery_x4250_projected"], [670, 777, 874], atol=2.0
        )
        self.assertGreaterEqual(view_a["far_peak_cap_pixels"], 9500)
        self.assertGreaterEqual(case["probes"]["lantern_to_landing_tread_m"], 2.0)
        self.assertEqual(case["slab"]["edge_y"], 52.0)
        self.assertEqual(case["probes"]["arcade_foot_z"], 56.0)

        # Road, East Wing return, circulation & foundations
        self.assertFalse(case["probes"]["road_corridor_obstacles"])
        self.assertGreater(case["probes"]["east_wing_return_overlap_tris"], 0)
        for rname in (
            "road",
            "middle_alley",
            "stairs",
            "courtyard",
            "third_arch",
            "lower",
        ):
            self.assertFalse(case["probes"][rname]["misses"], rname)
            self.assertFalse(case["probes"][rname]["centre_obstacles"], rname)
        for fname, fstat in case["probes"]["foundations"].items():
            self.assertLessEqual(fstat["max_air"], 0.001, fname)

        # Image & viewer files integrity


if __name__ == "__main__":
    unittest.main()
