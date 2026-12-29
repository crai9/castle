"""Use synthetic inputs so the source checkout can run all viewer unit tests."""
import copy
import unittest
import json

from src.verify import viewer_links as migration


class ViewerTests(unittest.TestCase):
    def test_file_paths_stay_local(self):
        root = migration.R4
        self.assertEqual(migration.local(root, "../recon3/index.html#view=above"), migration.R3 / "index.html")
        for url in ("https://remote.test/photos", "//remote.test/a", "/absolute", "%2Foutside"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                migration.local(root, url)

    def test_inherited_r3_receipt_survives_packed_move(self):
        scene = {"layoutProof": "../recon3/review/cameras/Crown18-layout.json",
                 "layoutRig": "review/cameras/Crown18-layout.blend"}
        self.assertEqual(migration.packed_path(migration.R4, scene, "layout"),
                         migration.R3 / "review/cameras/Crown18-layout.json")
        scene["layoutRig"] = "review/linked/J-layout-link.blend"
        with self.assertRaisesRegex(ValueError, "Mismatched"):
            migration.packed_path(migration.R4, scene, "layout")

    def test_camera_mismatch_is_rejected(self):
        views = {}
        for name in ("wide", "reverse"):
            views[name] = dict(camera=name, scene=name, has_plate=name == "wide",
                               size=[160, 100], max_error_px=.001, samples=1,
                               matrix=[[int(x == y) for x in range(4)] for y in range(4)])
        old = dict(source_sha256="f" * 64, linked_objects=135, views=views)
        new = dict(copy.deepcopy(old), objects=old["linked_objects"])
        migration.match_views(old, new)
        for key, value in (("objects", 1), ("source_sha256", "stale"), ("views", {})):
            with self.subTest(field=key), self.assertRaises(ValueError):
                migration.match_views(old, dict(new, **{key:value}))
        for field, value in (("camera", "wrong"), ("scene", "altered"), ("has_plate", True),
                             ("size", [1, 1]), ("max_error_px", .01)):
            changed = copy.deepcopy(new)
            changed["views"]["reverse"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                migration.match_views(old, changed)
        new["views"]["wide"]["matrix"][0][3] += .00001
        with self.assertRaisesRegex(ValueError, "matrix"):
            migration.match_views(old, new)

    def test_scene_roundtrip_preserves_independent_control_data(self):
        for page in migration.PAGES:
            db = {"id": 1, "scenes": {"J": {"name": "Lantern · Ivy"}}, "controls": [True, False]}
            src = migration.BEGIN + json.dumps(db, ensure_ascii=page.parent == migration.R3,
                                              separators=(",", ":")) + migration.END + "target"
            pre, parsed, post = migration.parse(src)
            self.assertEqual(parsed, db)
            self.assertEqual(pre + migration.encode(parsed["scenes"], page) + post, src)
            with self.assertRaisesRegex(ValueError, "template"):
                migration.parse(src + migration.BEGIN)
            with self.assertRaisesRegex(ValueError, "unique scene"):
                migration.parse(src.replace('"scenes"', '"alternatives"'))

    def test_controls_fail_on_unknown_renderer(self):
        with self.assertRaisesRegex(ValueError, "Unknown renderer"):
            migration.controls("function hijacked(){}")
        with self.assertRaisesRegex(ValueError, "Unexpected model"):
            migration.controls(" const useLayout=style==='grey' $('params').textContent=fr.type")

    def test_canonical_generation_lookup(self):
        for home, name in ((migration.R3, "J-candidate-3"), (migration.R4, "J-candidate")):
            rig = "review/linked/" + name + "-link"
            self.assertEqual(migration.packed_path(home, {"candidateRig":rig+".blend",
                             "candidateProof":rig+".json"}, "candidate"),
                             home / "review/cameras" / (name + ".json"))


if __name__ == "__main__":
    unittest.main()
