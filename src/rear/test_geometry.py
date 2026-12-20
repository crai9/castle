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
                    "HighBlock_Triple0Glass1": "Rear_WarmGlass",
                    "HighBlock_Triple1Glass2": "GLASS",
                    "HighBlock_Triple1FanGlass2": "Rear_WarmGlass",
                    "HighNeedle_Light0": "GLASS",
                    "HighLantern_Finial0": "METAL",
                    "HighLantern_GreatGlass": "GLASS",
                    "HighLantern_GreatWarm0": "Rear_WarmGlass",
                    "HighLantern_BalconyLamp0": "STUDY_LanternGlass",
                    "Retaining_Lamp2": "STUDY_LanternGlass",
                    "HighNeedle_Loop0_0": "VOID",
                    "HighBlock_CragTurret_Slit0": "VOID",
                },
            ),
            (
                (left_approach, middle),
                finish_middle.role,
                {
                    "LeftLantern_BelfryCore": "VOID",
                    "MiddleSpireCap": "METAL",
                    "Middle_LeadGutter": "METAL",
                    "Middle_LitEye": "Rear_WarmGlass",
                    "BackRoof_LeadValley": "METAL",
                    "BackRoof_Yard_Oak": "WOOD",
                    "Cross_Stack_Soot0": "VOID",
                    "MiddleSpire_VentCore": "VOID",
                    "MiddleSpire_Slit0_0": "VOID",
                    "Step_Dormer1_Glass": "Rear_WarmGlass",
                    "Step_Dormer0_Tympanum": MAT_DARK,
                    "EndGable_Gutter": "METAL",
                    "WestCone_Slit_0_0": "VOID",
                    "InnerCone_Slit_0_0": "VOID",
                    "EastWingReturn_Slit0": "VOID",
                    "BackRoof_Slit_0": "VOID",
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
                    self.assertTrue(
                        name.endswith(("_Foundation", "_Tympanum")) or "Pot" in name,
                        name,
                    )
            self.assertIn(MAT_TRIM, roles.values())
            for name, expected in targets.items():
                self.assertEqual(roles[name], expected, name)

    def test_s2_unknown_guard_and_reveals(self):
        from . import finish_upper, finish_middle, finish_lower
        from .upper.common import MAT_DARK
        from .approach import left_approach

        for resolve in (finish_upper.role, finish_middle.role, finish_lower.role):
            with self.assertRaises(ValueError):
                resolve("Mystery_Unclassified_DarkBox", MAT_DARK)

        b = ShellBuilder()
        for module in (block, landing, terraces, left_approach, middle, enclosure):
            module.build(b)
        parts = b.parts
        for k in range(2):
            for pref in ("EastWingReturn_Slit", "EastWingReturn_UpSlit", "EastWingReturn_EastSlit", "EastWingReturn_SouthSlit"):
                for suf in ("_Sill", "_Head", "_JambL", "_JambR"):
                    self.assertIn(f"{pref}{k}{suf}", parts)
        for i in range(8):
            for j in range(3):
                for suf in ("_Sill", "_Head", "_Jamb-1", "_Jamb1"):
                    self.assertIn(f"MiddleSpire_Slit{i}_{j}{suf}", parts)
        for j in range(6):
            for i in range(8):
                for suf in ("Sill", "Head", "JambL", "JambR"):
                    self.assertIn(f"HighNeedle_Loop{suf}{j}_{i}", parts)
        for i in range(3):
            for suf in ("Sill", "Head", "JambL", "JambR"):
                self.assertIn(f"CragTurret_Slit{suf}{i}", parts) if f"CragTurret_Slit{suf}{i}" in parts else self.assertIn(f"HighBlock_CragTurret_Slit{suf}{i}", parts)
        for i in range(4):
            for suf in ("Sill", "Head", "JambL", "JambR"):
                self.assertIn(f"Retaining_Stop{i}{suf}", parts)
        for suf in ("Sill", "Lintel", "JambL", "JambR"):
            self.assertIn(f"Retaining_Watch{suf}", parts)
        for suf in ("Sill", "Hood", "JambL", "JambR"):
            self.assertIn(f"Retaining_MiddleWatch{suf}", parts)
        for suf in ("Sill", "Head", "JambL", "JambR"):
            self.assertIn(f"RightBastion_Slit{suf}", parts)
            self.assertIn(f"FrontWall_Outshot_Slit{suf}", parts)
        for i in range(3):
            for suf in ("Sill", "Head", "JambL", "JambR"):
                self.assertIn(f"Projection_Apron{suf}{i}", parts)
        for suf in ("Sill", "Head", "JambL", "JambR"):
            self.assertIn(f"Projection_Rear{suf}", parts)
        for i in range(2):
            for suf in ("Sill", "Head", "JambL", "JambR"):
                self.assertIn(f"ShortReturn_Up{suf}{i}", parts)
                self.assertIn(f"ShortReturn_Rear{suf}{i}", parts)

    def test_s4_nosing_contacts(self):
        b = ShellBuilder()
        steps.build(b)
        banks.build(b)
        checked = 0
        for i in range(1, 44):
            nk, fk = f"TerraceSteps_Nose{i}", f"TerraceSteps_Flag{i}"
            if nk in b.parts and fk in b.parts:
                overlap = float(b.parts[fk][0][:, 2].max() - b.parts[nk][0][:, 2].min())
                self.assertGreaterEqual(overlap, 0.01, nk)
                checked += 1
        for i in range(11):
            nk, fk = f"Retaining_BendNose{i}", f"Retaining_BendStep{i}"
            overlap = float(b.parts[fk][0][:, 2].max() - b.parts[nk][0][:, 2].min())
            self.assertGreaterEqual(overlap, 0.01, nk)
            checked += 1
        self.assertEqual(checked, 53)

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
        gable = pixels("HighLantern_GableCap")
        np.testing.assert_allclose(
            gable[gable[:, 1].argmin()],
            spec["crop_px"]["dormer gable"],
            atol=2,
        )
        self.assertAlmostEqual(pixels("HighLantern_Balcony")[:, 1].mean(), 285, delta=3)
        self.assertAlmostEqual(
            pixels("HighLantern_ForeEave")[:, 1].mean(), 610, delta=3
        )

    def test_lantern_reveals_and_console_clearance(self):
        b = ShellBuilder()
        towers.build(b)

        def verts(key):
            return b.parts["HighLantern_" + key][0]

        # The front faces east and the visible return faces north.
        front = verts("Leaf0_0")[:, 0].max()
        flank = verts("Leaf1_0")[:, 1].max()
        for pane in ("GreatGlass", "GreatWarm0", "GreatWarm1"):
            self.assertGreater(front - verts(pane)[:, 0].max(), 0.30)
        for j in range(3):
            self.assertGreater(flank - verts(f"Chamber1_{j}Glass")[:, 1].max(), 0.30)
        head = verts("Loop0_1Order0")[:, 2].max()
        for j in range(7):
            console = verts(f"Console{j}")[:, 2]
            cap = verts(f"Abacus{j}")[:, 2]
            self.assertGreater(console.min(), head)
            self.assertGreater(console.max(), cap.min())
            self.assertGreater(cap.max(), verts("Balcony")[:, 2].min())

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

    def test_winter_gallery_piers(self):
        from .upper.common import ORIGIN, U_VEC

        b = ShellBuilder()
        ranges.build(b)
        axes = []
        for i in range(5, 0, -1):
            # Shared edge of adjoining jambs, centred on the lower window row.
            v = b.parts[f"HighRange_NE_LowPierL_{i}"][0]
            u = (v[:, :2] - ORIGIN) @ U_VEC
            axes.append(v[np.isclose(u, u.min())].mean(0))
        axes = np.array(axes)
        np.testing.assert_allclose(np.diff(axes[:, :2] @ U_VEC), -2.70)
        np.testing.assert_allclose(
            A.project(axes)[:, 0], [4156, 4216, 4278, 4342, 4405], atol=4
        )

    def test_keep_reveals_and_needle(self):
        from .upper.common import N_VEC, ORIGIN

        b = ShellBuilder()
        block.build(b)
        cap = b.parts["HighNeedleCap"][0]
        np.testing.assert_allclose(
            A.project(cap[cap[:, 2].argmax()]), [4989, 94], atol=1
        )

        def face(key):
            v = b.parts["HighBlock_Triple" + key][0]
            return ((v[:, :2] - ORIGIN) @ N_VEC).max()

        for row in ("0", "1"):
            for pane in ("Glass", "FanGlass"):
                for i in range(3):
                    self.assertAlmostEqual(
                        face(row + "Apron") - face(f"{row}{pane}{i}"), 0.225
                    )

    def test_middle_roof_and_glazing(self):
        from .approach.common import P4_DATUMS, xy

        b = ShellBuilder()
        middle.build(b)

        def front(name):
            return plan(b.parts[name][0])[:, 1].min()

        for i, target in enumerate((1920, 1997, 2073, 2149, 2225, 2302, 2377, 2453)):
            shaft = plan(b.parts[f"Middle_Shaft{i}"][0])
            axis = xy(shaft[:, 0].mean(), P4_DATUMS["middle_d0"])
            self.assertAlmostEqual(A.project([*axis, 79])[0], target, delta=1.3)

        for i in range(7):
            glass = front(f"Middle_WinBack_{i}")
            self.assertAlmostEqual(glass - front(f"Middle_Pier{i}_1"), 0.59)
            for side in (-1, 1):
                self.assertGreater(glass - front(f"Middle_Light{side}_{i}_1"), 0.40)
            self.assertLess(front(f"Middle_SillDrip_{i}"), front(f"Middle_Mul_{i}"))

        for i, target in enumerate((2005, 2088)):
            rake = b.parts[f"BackRoof_Dormer{i}_Rake1"][0]
            crown = rake[np.isclose(rake[:, 2], rake[:, 2].max())].mean(0)
            np.testing.assert_allclose(A.project(crown), [target, 922], atol=3)
        self.assertFalse(any(k.startswith("BackRoof_Recess_Dormer") for k in b.parts))
        self.assertGreater(front("Middle_RightReturn"), front("Middle_FrontEndR") + 4)
        self.assertLess(front("BackRoof_LeadSkew"), front("BackRoof_Body"))

    def test_middle_fronts_and_spire(self):
        b = ShellBuilder()
        middle.build(b)
        tip = b.parts["MiddleSpireCap"][0]
        np.testing.assert_allclose(
            A.project(tip[tip[:, 2].argmax()]), [3087, 566], atol=1
        )
        for key, target in (
            ("Middle_ForeStack", (2130, 1310)),
            ("Cross_Stack", (2800, 1120)),
        ):
            cap = b.parts[key + "_Cap"][0]
            pixels = np.array([A.project(p) for p in cap])
            self.assertTrue(np.all(pixels.min(0) <= target))
            self.assertTrue(np.all(pixels.max(0) >= target))
            for side in range(2):
                pot = b.parts[f"{key}_Pot{side}"][0]
                self.assertLess(pot[:, 2].min(), cap[:, 2].max())
                self.assertGreater(pot[:, 2].max(), cap[:, 2].max())
        for i, x in enumerate((2750, 2835)):
            v = b.parts[f"Step_Dormer{i}_GableFront"][0]
            apex = v[np.isclose(v[:, 2], v[:, 2].max())].mean(0)
            np.testing.assert_allclose(A.project(apex), [x, 900], atol=9)

    def test_middle_alley_and_porch(self):
        b = ShellBuilder()
        middle.build(b)
        for name, (v, _) in b.parts.items():
            if v[:, 2].max() <= 64 or v[:, 2].min() >= 66.2:
                continue
            s, d = plan(v).T
            if s.max() > -56 and s.min() < -45:
                self.assertTrue(d.max() <= 232.5 or d.min() >= 235.5, name)
        for key in ("Middle", "BackRoof"):
            step = b.parts[key + "_Yard_Threshold"][0]
            self.assertLess(step[:, 2].min(), 64)
            self.assertAlmostEqual(step[:, 2].max(), 64.1)
        # The raked walls divide the forward porch from the stepped bay.
        self.assertLess(plan(b.parts["EndGableRoof_Porch"][0])[:, 1].max(), 204)
        self.assertGreater(
            plan(b.parts["EndGable_RightBayRoof"][0])[:, 1].min(), 210.05
        )

    def test_roof_return_and_middle_depth(self):
        b = ShellBuilder()
        enclosure.build(b)
        eave = plan(b.parts["LowRoof_Body"][0])
        self.assertGreater(np.ptp(eave[:, 1]), 24)
        b = ShellBuilder()
        middle.build(b)
        bases = np.vstack([v[v[:, 2] <= 52.01] for v, _ in b.parts.values()])
        self.assertGreater(np.ptp(plan(bases)[:, 1]), 55)
