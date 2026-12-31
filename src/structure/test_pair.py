"""Regression checks on the shared build path. No scene or Blender required."""

import tempfile
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from . import interfaces, packet, plan, supports, spatial


class PairTests(unittest.TestCase):
    def test_dimension_change_applies_to_both_profiles(self):
        def buffers():
            records = packet.records(
                [
                    ("Bridge", supports.bridge(), "both"),
                    ("Returns", supports.returns(), "layout"),
                ]
            )
            rows = list(records)
            return [
                {key: a["v"] for key, role, _, a in rows if role in ("both", profile)}
                for profile in ("layout", "detail")
            ]

        key = "STR_SkybridgeArch_LandingBed"
        before = buffers()
        with patch.object(plan, "BED_WIDTH", plan.BED_WIDTH + 0.2):
            after = buffers()
        for old, new in zip(before, after):
            self.assertAlmostEqual(np.linalg.norm(old[key][0] - new[key][0]), 0.1)
        np.testing.assert_array_equal(after[0][key], after[1][key])
        self.assertNotIn("STR_SkybridgeArch_PortalReturns", after[1])

    def test_both_options_removed_but_shared_gallery_piers_remain(self):
        for name in ("P3_HighLantern", "STR_RearHighLantern", spatial.ARCADE):
            self.assertFalse(spatial.alternative(name))
        for name in (
            "R4_HighLanternCap",
            "R4_HighLantern",
            "R4_LanternTransfer_Bonds",
            "R4_LanternSaddle_Crest",
            "STUDY_Slate_Lead_R4_HighLanternCap.009",
            "STUDY_Slate_R4_HighLanternCap.001",
        ):
            self.assertTrue(spatial.alternative(name))

    def test_paired_translation_and_attached_finish(self):
        d = [1.0, 2.0, 3.0]
        row = (("proxy",), ("tower", "tiles"), d)
        self.assertEqual(
            interfaces.translations([row]),
            dict(layout={"proxy": d}, candidate={"tower": d, "tiles": d}),
        )
        for bad in (
            [row, row],
            [((), ("tower",), d)],
            [(("proxy",), ("R4_HighLantern",), d)],
        ):
            with self.assertRaises(ValueError):
                interfaces.translations(bad)

    def test_one_payload_for_two_profiles(self):
        with tempfile.TemporaryDirectory() as folder:
            db = SimpleNamespace(
                output=Path(folder), control=lambda *_: Path(folder) / "raw.json"
            )
            db.control().write_text('{"materials":["MAT_Greybox_Stone_Warm"]}')
            k = "STR_SkybridgeArch_LandingBed"

            def bridge():
                return list(packet.records([("Bridge", supports.bridge(), "both")]))

            initial = bridge()[0][-1]
            pair = {
                stem: {k: (initial["v"].astype("f"), initial["f"])}
                for stem in ("layout", "candidate")
            }
            self.assertFalse(
                any(interfaces.compile_meshes(db, bridge(), pair).values())
            )
            with patch.object(plan, "BED_WIDTH", plan.BED_WIDTH + 0.15):
                changes = interfaces.compile_meshes(db, bridge(), pair)
            files = [r["replace"][k]["file"] for r in changes.values()]
            self.assertEqual(len(set(files)), 1)
            self.assertTrue((db.output / "recipes" / files[0]).is_file())

    def test_same_wrong_pitch_in_both_files(self):
        t = np.arange(64) * np.pi / 32
        a = np.deg2rad(18.0)
        p = np.c_[37 * np.sin(t), 17 * np.cos(t)] @ np.array(
            [[np.sin(a), -np.cos(a)], [np.cos(a), np.sin(a)]]
        )
        obsolete = {
            "R3_Field_Turf": (np.c_[p + [-163.0, 104.0], np.full(len(t), 16.1)], None)
        }
        spatial.compare_groups(obsolete, obsolete, "like-for-like")
        with self.assertRaisesRegex(ValueError, "Wrong arena"):
            spatial.field_metrics(obsolete)

    def test_reject_box_and_broken_shore_inside_unchanged_extents(self):
        with self.assertRaisesRegex(ValueError, "full water"):
            spatial.lake_metrics(
                {"L2_Water": (np.zeros((8, 3)), np.zeros((12, 3), dtype=int))}
            )
        v = np.array([[0.0, 0.0, 0.0], [1.0, 1.0, 1.0], [2.0, 2.0, 2.0]])
        f = np.array([[0, 1, 2]])
        altered = v.copy()
        altered[1, 2] += 0.01
        expected = {"bank": (v, f)}
        with self.assertRaisesRegex(ValueError, "0.010000 m"):
            spatial.compare_groups({"bank": (altered, f)}, expected, "Z")
        with self.assertRaisesRegex(ValueError, "topology"):
            spatial.compare_groups({"bank": (v, f[:, ::-1])}, expected, "Z2")
        with self.assertRaisesRegex(ValueError, "inventory"):
            spatial.compare_groups({}, expected, "both")

    def test_reject_duplicate(self):
        row = ("Bridge", supports.bridge(), "both")
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            list(packet.records([row, row]))
