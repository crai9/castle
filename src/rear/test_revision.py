"""Geometry tests independent of the review renders and Blender."""

import unittest
from collections import Counter

import numpy as np

from .mass import A, FRAME
from .pass3.common import ShellBuilder, _signed_volume
from .revision import (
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
        ):
            b = ShellBuilder()
            module.build(b)
            for name, (v, faces) in b.parts.items():
                edges = Counter((a, c) for f in faces for a, c in zip(f, f[1:] + f[:1]))
                self.assertTrue(
                    all(edges[y, x] == n == 1 for (x, y), n in edges.items()), name
                )
                self.assertGreater(_signed_volume(v, faces), 0, name)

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
        from .pass3.common import ORIGIN, U_VEC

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
