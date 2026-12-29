"""Host-only regression tests. No Blender imports, temporary scenes, or private study dependencies."""

import copy
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

if __package__:
    from . import linked_cameras as tools
else:
    import linked_cameras as tools


def example():
    """Ten pixels per focal metre, camera at the origin looking along local -Z."""
    points = [[[x + 50, 25 - y], [x, y, -10]] for x, y in ((-50, 25), (50, 25), (50, -25), (-50, -25), (0, 0))]
    view = dict(name="01  Test", id="CAM_TEST", source="test.png", sha256="a" * 64,
                location=[0, 0, 0], rotation=np.eye(3).tolist(), shift=[0, 0], lens=3.6,
                with_background=True, checks=points, size=[100, 50])
    old = dict(scene=view["name"], camera=view["id"], size=view["size"], has_plate=True, samples=5,
               matrix=[[.2, 0, 0, 0], [0, .4, 0, 0], [0, 0, -1, -.1], [0, 0, -1, 0]], max_error_px=0.)
    return view, old


class CameraTests(unittest.TestCase):
    def test_registered_native_grids(self):
        registered = tools.registered()
        self.assertEqual(len(registered), 6)
        for data in registered.values():
            tools.validate_view(data)
        close = registered["ivy-turret-close"]
        np.testing.assert_allclose(np.array(close["shift"]) * 2556, [-22.16853247, -34.55312954])
        self.assertEqual(close["name"], "06  Ivy Turret Close")
        self.assertEqual(close["alpha"], .35)

    def test_portable_and_linked_share_the_registered_track_and_roll(self):
        specs = tools.inspection_views()
        for key, view in tools.registered().items():
            self.assertEqual(view["inspection_target"], specs[key]["target_xyz"])
            self.assertEqual(view["inspection_roll"], specs[key]["roll_deg"])
            with self.assertRaisesRegex(ValueError, "Conflicting target"):
                tools.validate_view(dict(view, inspection_roll=view["inspection_roll"] + 0.01))

    def test_matrix_and_pose_use_independent_grids(self):
        view, old = example()
        tools.validate_view(view, old)
        old["matrix"][0][3] += .003
        with self.assertRaisesRegex(ValueError, "matrix"):
            tools.validate_view(view, old)
        view["shift"][0] = .03
        with self.assertRaisesRegex(ValueError, "Pose"):
            tools.validate_view(view)

    def test_incorrect_camera_and_overlay_fail(self):
        view, old = example()
        for key, value in (("camera", "OTHER"), ("scene", "Another"), ("has_plate", False),
                           ("samples", 3), ("size", [50, 100]), ("max_error_px", .01)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                tools.validate_view(view, dict(old, **{key: value}))

    def test_reversed_camera_keeps_no_background(self):
        view, old = example()
        view["with_background"] = old["has_plate"] = False
        tools.validate_view(view, old)
        with self.assertRaises(ValueError):
            tools.validate_view(dict(view, source="../test.png"), old)

    def test_relative_paths_survive_whole_tree_move(self):
        home = Path.cwd() / "old project"
        output = home / "study/review/linked"
        target = home / "study/inputs/ref/photo.png"
        link = tools.relative(target, output)
        self.assertEqual(link, "//../../inputs/ref/photo.png")
        new = Path.cwd() / "other project"
        self.assertEqual(tools.resolve(link, new / "study/review/linked"), new / "study/inputs/ref/photo.png")
        with self.assertRaises(ValueError):
            tools.resolve("/legacy/absolute.blend", output)

    def test_clearance_and_moved_receipts(self):
        root = Path.cwd() / "recon3"
        proof = root / "review/cameras/Lantern19-layout.json"
        self.assertEqual(tools.source_for(proof, dict(source="Lantern19/clearance/layout.blend")),
                         root / "Lantern19/clearance/layout.blend")
        for drive in ("/old/path/", "C:\\old\\path\\"):
            with self.subTest(prefix=drive):
                self.assertEqual(tools.source_for(proof, dict(source=drive + "recon3/J/candidate.blend")),
                                 root / "J/candidate.blend")

    def test_exact_historical_deck(self):
        small = Path("poses.json")
        big = Path("poses15.json")
        decks = {small: {"first": 1}, big: {"first": 1, "second": 2}}
        old = Path("review/cameras/J-candidate.json")
        with patch.object(Path, "is_file", return_value=False), patch.object(Path, "glob", return_value=[big, small]), \
                patch.object(tools, "load", side_effect=decks.__getitem__):
            self.assertEqual(tools.private_decks(old, {"first"}), [small])
            self.assertEqual(tools.private_decks(old, {"second"}), [big])
            with self.assertRaisesRegex(ValueError, "matching"):
                tools.private_decks(old, {"missing"})

    def test_migration_uses_proof_order_and_one_image_per_source(self):
        view, old = example()
        a = view
        b = dict(view, name="02  Other", id="CAM_OTHER")
        c = dict(view, name="03  Winter B", id="CAM_REVERSE", with_background=False)
        deck = dict(first=a, second=b, reverse=c, extra=view)
        proof = dict(file="candidate.blend", source="J/candidate.blend", sha256="b" * 64,
                     source_sha256="c" * 64, linked_objects=4, source_cameras=1,
                     views=dict(second=dict(old, scene=b["name"], camera=b["id"]),
                                first=old, reverse=dict(old, scene=c["name"], camera=c["id"], has_plate=False)))

        def fake_asset(path, out, expected=None):
            return dict(file=tools.relative(path, out.parent), sha256=expected or "d" * 64, bytes=0)

        with patch.object(tools, "asset", side_effect=fake_asset), \
                patch.object(tools, "load", side_effect=lambda p: deck if p.name == "poses.json" else proof):
            plan = tools.make_plan("linked/result.blend", proof=Path("review/cameras/candidate.json"),
                                   decks=[Path("poses.json")])
            self.assertEqual(list(plan["deck"]), ["second", "first", "reverse"])
            self.assertEqual(list(plan["inputs"]["images"]), ["test.png"])
            self.assertEqual(plan["inputs"]["legacy"]["sha256"], "b" * 64)
            self.assertIsNone(plan["first"])
            with self.assertRaisesRegex(ValueError, "preserves"):
                tools.make_plan("linked/result.blend", proof=Path("review/cameras/candidate.json"),
                                decks=[Path("poses.json")], first="reverse")

    def test_duplicate_scene_name_rejected(self):
        view, _ = example()
        with patch.object(tools, "asset", return_value={}), \
                patch.object(tools, "load", return_value={"a": view, "b": dict(view, id="NEW")}):
            with self.assertRaisesRegex(ValueError, "Duplicate name"):
                tools.make_plan("dest.blend", source="src.blend", decks=[Path("poses.json")])

    def test_existing_pair_requires_positive_check(self):
        job = dict(output=Path("review.blend"), inputs={"model": "correct"}, request="same")
        same = dict(format=tools.FORMAT, request=job["request"], inputs=job["inputs"])
        with patch.object(tools.os.path, "lexists", return_value=False):
            self.assertEqual(tools.output_state(job), "new")
        for present in ([True, False], [False, True]):
            with patch.object(tools.os.path, "lexists", side_effect=present), self.assertRaisesRegex(ValueError, "Incomplete"):
                tools.output_state(job)
        with patch.object(tools.os.path, "lexists", return_value=True), \
                patch.object(tools, "load", return_value=same), patch.object(tools, "check") as verify:
            self.assertEqual(tools.output_state(job), "verify-existing")
            verify.assert_called_once()
            with self.assertRaisesRegex(ValueError, "differs"):
                tools.output_state(dict(job, request="replaced"))
            verify.side_effect = ValueError("changed")
            with self.assertRaisesRegex(ValueError, "changed"):
                tools.output_state(job)

    def test_offline_check_uses_only_live_dependencies(self):
        _, row = example()
        row["checks"] = example()[0]["checks"]
        row["image"] = "test.png"
        model = dict(file="//model.blend", sha256="m" * 64, bytes=1)
        photo = dict(file="//test.png", sha256="p" * 64, bytes=1)
        inputs = dict(model=model, images={"test.png": photo}, legacy={}, decks=[{}])
        record = dict(format=tools.FORMAT, file="view.blend", bytes=1, sha256="v" * 64, first="a",
                      source=model["file"], source_sha256=model["sha256"], inputs=inputs,
                      signatures={"a": "test"}, views={"a": row})
        with patch.object(tools, "load", return_value=record), \
                patch.object(Path, "stat", return_value=SimpleNamespace(st_size=1)), \
                patch.object(tools, "sha", side_effect=lambda f: f.name[0] * 64 if f.name != "test.png" else "p" * 64):
            self.assertEqual(tools.check("view.json"), record)
            bad = copy.deepcopy(record)
            bad["inputs"]["images"]["test.png"]["sha256"] = "z" * 64
            with patch.object(tools, "load", return_value=bad), self.assertRaisesRegex(ValueError, "Changed"):
                tools.check("view.json")

    def test_no_duplicate_json_keys(self):
        with patch.object(tools, "read", return_value='{"wide": {}, "wide": {}}'), self.assertRaises(ValueError):
            tools.load("example.json")


if __name__ == "__main__":
    unittest.main()
