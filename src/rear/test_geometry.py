"""Geometry and material tests independent of the review renders and Blender."""

import unittest
from collections import Counter

import numpy as np

from .mass import A, FRAME
from .upper.common import ShellBuilder, _signed_volume
from .geometry import (
    banks,
    block,
    curtain,
    enclosure,
    landing,
    middle,
    ranges,
    steps,
    terraces,
    towers,
    traverse,
)


def plan(points):
    return (points[:, :2] - A.origin[:2]) @ FRAME.T


class WinterRevision(unittest.TestCase):
    def test_solids(self):
        for module in (
            towers,
            ranges,
            block,
            landing,
            middle,
            enclosure,
            terraces,
            banks,
            curtain,
            steps,
            traverse,
        ):
            b = ShellBuilder()
            module.build(b)
            for name, (v, faces) in b.parts.items():
                edges = Counter((a, c) for f in faces for a, c in zip(f, f[1:] + f[:1]))
                self.assertTrue(
                    all(edges[y, x] == n == 1 for (x, y), n in edges.items()), name
                )
                self.assertGreater(_signed_volume(v, faces), 0, name)

    def test_rear_finishes(self):
        from . import finish_upper, finish_middle, finish_lower
        from .upper.common import MAT_DARK, MAT_TRIM
        from .approach import left_approach

        # Exercise actual builder names. The dark slot used by the clay
        # study may survive only on footings and chimney pots.
        for modules, resolve, targets in (
            (
                (towers, ranges, block, steps),
                finish_upper.role,
                {
                    "HighRange_NE_Bay0Reveal": "VOID",
                    "HighRange_NE_UpRec_0": "GLASS",
                    "HighLantern_Finial0": "METAL",
                    "Retaining_Lamp2": "STUDY_LanternGlass",
                },
            ),
            (
                (left_approach, middle),
                finish_middle.role,
                {
                    "LeftLantern_BelfryCore": "VOID",
                    "MiddleSpireCap": "METAL",
                    "WestCone_Slit_0_0": "GLASS",
                },
            ),
            (
                (enclosure,),
                finish_lower.role,
                {
                    "Drum_Slit_0_0": "VOID",
                    "Projection_FrontBackL": "GLASS",
                    "ShortReturn_Shadow": "WOOD",
                    "Drum_Finial1": "METAL",
                },
            ),
        ):
            b = ShellBuilder()
            for module in modules:
                module.build(b)
            roles = {name: resolve(name, mat) for name, mat in b.materials.items()}
            for name, role in roles.items():
                if role == MAT_DARK:
                    self.assertTrue(name.endswith("_Foundation") or "Pot" in name, name)
            self.assertIn(MAT_TRIM, roles.values())
            for name, expected in targets.items():
                self.assertEqual(roles[name], expected, name)

    def test_tower_depth_and_targets(self):
        b = ShellBuilder()
        towers.build(b)
        tips = []
        for name, target in (
            ("HighLanternCap", (3991, 22)),
            ("HighConeCap", (3541, 370)),
            ("HighFarPeakCap", (3831, 189)),
        ):
            v = b.parts[name][0]
            tip = v[v[:, 2] == v[:, 2].max()].mean(0)
            np.testing.assert_allclose(A.project(tip), target, atol=1)
            tips.append(tip)
        d = plan(np.array(tips))[:, 1]
        self.assertGreater(d[1] - d[0], 20)
        self.assertGreater(d[2] - d[1], 14)

    def test_enhanced_lantern(self):
        import json
        from .mass import ROOT

        spec = json.loads((ROOT / "specs/rear/lantern.json").read_text())
        x, y, sx, sy = spec["plate_xy_scale"]
        b = ShellBuilder()
        towers.build(b)

        def pixels(name):
            return (A.project(b.parts[name][0]) - [x, y]) / [sx, sy]

        cap = pixels("HighLanternCap")
        np.testing.assert_allclose(
            cap[cap[:, 1].argmin()], spec["crop_px"]["lantern top"], atol=2
        )
        self.assertAlmostEqual(pixels("HighLantern_Cupola")[:, 1].max(), 105, delta=2)
        self.assertAlmostEqual(pixels("HighLantern_Balcony")[:, 1].mean(), 285, delta=3)
        self.assertAlmostEqual(
            pixels("HighLantern_ForeEave")[:, 1].mean(), 610, delta=3
        )

    def test_terrace_stair(self):
        import json
        from .mass import ROOT

        folder = ROOT / "specs/rear"
        x, y, sx, sy = json.loads((folder / "lantern.json").read_text())[
            "plate_xy_scale"
        ]
        picks = json.loads((folder / "lantern_steps.json").read_text())["stair"]
        b = ShellBuilder()
        steps.build(b)
        centres = []
        for i in range(45):
            v = b.parts[f"TerraceSteps_Flag{i}"][0]
            centres.append(v[v[:, 2] == v[:, 2].max()].mean(0))
        centres = np.array(centres)
        rises = -np.diff(centres[:, 2])
        expected = np.full(44, 0.18)
        expected[[21, 43]] = 0
        np.testing.assert_allclose(rises, expected, atol=1e-6)
        pixels = (A.project(centres) - [x, y]) / [sx, sy]
        # The last pick lies at the crop edge beyond the bottom landing.
        for target in picks[:-1]:
            self.assertLess(np.linalg.norm(pixels - target, axis=1).min(), 12)
        self.assertAlmostEqual(pixels[-1, 0], picks[-1][0], delta=4)

    def test_independent_landings(self):
        # Historical 42-rise, 7.54 m through route retired in L1. Keep
        # the measured level difference and the upper stair's own apron.
        from .geometry import terrain

        self.assertAlmostEqual(steps.HEIGHTS[-1] - traverse.DECK, 7.54)
        self.assertAlmostEqual(steps.RUNS[-1], 3.2)
        self.assertEqual(steps.HEIGHTS[-2], steps.HEIGHTS[-1])
        b = ShellBuilder()
        terrain.build(b)
        self.assertFalse(
            any(k.startswith("Retaining_") and "Link" in k for k in b.parts)
        )
        self.assertFalse(any(k.startswith("Lower") for k in b.parts))
        for line in (traverse.WALK, traverse.HILLSIDE):
            gaps = np.linalg.norm(line[:, :2] - steps.EDGES[-1], axis=1)
            self.assertGreater(gaps.min(), 30)

    def test_lower_walk_and_vault(self):
        from .finish_lower import role
        from .upper.common import MAT_PAVING

        t = traverse
        np.testing.assert_allclose(t.LOWER_FLIGHT[0], t.BRIDGE[0])
        self.assertGreaterEqual(len(t.WALK), 200)
        delta = np.diff(t.WALK, axis=0)
        grade = delta[:, 2] / np.linalg.norm(delta[:, :2], axis=1)
        self.assertLessEqual(abs(grade).max(), 1 / 12)
        np.testing.assert_allclose(t.BRIDGE[:, 2], t.DECK)
        self.assertGreaterEqual(np.ptp(t.BRIDGE[:, 0]), 24)
        b = ShellBuilder()
        t.build(b)
        # Look for an actual clear central corridor, including the old
        # buried retaining core. A surface-only walk cannot detect it.
        ring = []
        for name, (v, _) in b.parts.items():
            q = plan(v)
            if q[:, 0].min() < t.CENTRE + 4 and q[:, 0].max() > t.CENTRE - 4:
                self.assertGreater(v[:, 2].min(), t.SPRING, name)
            if "Voussoir" in name:
                self.assertGreater(np.ptp(q[:, 1]), 4)
                ring.append(v[:, 2].min())
            if "Flag" in name:
                self.assertEqual(role(name, b.materials[name]), MAT_PAVING)
                self.assertGreaterEqual(
                    np.ptp(
                        q
                        @ (
                            t.SIDE
                            if "Hill" in name
                            else t.LEFT
                            if "Steps" in name
                            else [0, 1]
                        )
                    ),
                    3.0,
                )
        self.assertGreater(len(ring), 15)
        np.testing.assert_allclose(ring, ring[::-1])
        self.assertAlmostEqual(min(ring), t.SPRING)
        self.assertAlmostEqual(max(ring), t.SPRING + t.RISE, delta=0.02)
        heights = np.array([h for a, b, h in t.HILL_PROFILE])
        self.assertLessEqual(np.abs(np.diff(heights)).max(), 0.19)
        self.assertGreaterEqual(min(b - a for a, b, h in t.HILL_PROFILE), 0.30)
        self.assertEqual(sum(b - a > 1.5 for a, b, h in t.HILL_PROFILE), 4)

    def test_terrace_corner(self):
        import json
        from .mass import ROOT

        folder = ROOT / "specs/rear"
        x, y, sx, sy = json.loads((folder / "lantern.json").read_text())[
            "plate_xy_scale"
        ]
        targets = json.loads((folder / "lantern_steps.json").read_text())["corner_ribs"]
        b = ShellBuilder()
        banks.build(b)
        for i, target in enumerate(targets, 5):
            v = b.parts[f"Retaining_Rib{i}"][0]
            crest = v[v[:, 2] == v[:, 2].max()].mean(0)
            pixel = (A.project(crest) - [x, y]) / [sx, sy]
            np.testing.assert_allclose(pixel, target, atol=8)

    def test_range_stops_at_lantern(self):
        from .upper.common import ORIGIN, U_VEC

        b = ShellBuilder()
        ranges.build(b)
        main = np.vstack([v for k, (v, _) in b.parts.items() if k.startswith("High")])
        along = (main[:, :2] - ORIGIN) @ U_VEC
        self.assertAlmostEqual(along.min(), -26)
        self.assertLess(along.max(), -6)
        self.assertFalse(any(k.startswith("HighLeftRidge") for k in b.parts))

    def test_roof_return_and_middle_depth(self):
        b = ShellBuilder()
        enclosure.build(b)
        eave = plan(b.parts["LowRoof_Body"][0])
        self.assertGreater(np.ptp(eave[:, 1]), 24)
        b = ShellBuilder()
        middle.build(b)
        bases = np.vstack([v[v[:, 2] <= 52.01] for v, _ in b.parts.values()])
        self.assertGreater(np.ptp(plan(bases)[:, 1]), 55)
