"""Host-side regression checks for PNG intake, with miniature synthetic plates."""

import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

from src.study import jobs, references


class IntakeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.enterContext(patch.object(jobs, "STUDY", root / "study"))
        self.folder = root / "reference"
        self.briefs = root / "briefs"
        self.detail = "updates/chapel.PNG"
        (self.folder / "updates").mkdir(parents=True)
        for name, size in [
            ("above.png", (300, 200)),
            ("below.png", (240, 180)),
            (self.detail, (120, 90)),
        ]:
            Image.new("RGB", size, "grey").save(self.folder / name)
        images = references.scan(self.folder)
        for name, item in images.items():
            item.update(plate=name if name != self.detail else "above.png", routes={"hall": None})
        images[self.detail].update(
            native_bbox=[90, 45, 170, 105], routes={"hall": [30, 15, 90, 75], "court": None}
        )
        manifest = {
            "images": images,
            "authority": {"above.png": ["Z01"], "below.png": ["Z02", "Z03"]},
            "layer_zones": {"hall": ["Z01"], "court": ["Z01"]},
        }
        spec = root / "manifest.json"
        spec.write_text(json.dumps(manifest))
        for mod, key, value in (
            (references, "MANIFEST", spec),
            (jobs, "ROOT", root),
            (jobs, "BRIEFS", self.briefs),
        ):
            self.enterContext(patch.object(mod, key, value))

    def report(self):
        return json.loads((self.briefs / "report.json").read_text())

    def test_registered_crop_and_jobs(self):
        result = jobs.plan("reference/" + self.detail, None)
        self.assertEqual(result, {"hall": {"above": (78, 52)}, "court": {"above": (78, 52)}})
        rows = json.loads((self.briefs / "hall.json").read_text())
        by_key = {r["source"]: r for r in rows}
        self.assertEqual(by_key[self.detail]["native_bbox"], [110, 55, 150, 95])
        self.assertEqual(by_key["below.png"]["role"], "cross-check")
        self.assertTrue(all((self.briefs / r["grid"]).is_file() for r in rows))
        self.assertFalse(self.report()["inbox"])

    def test_changed_parent_blocks_registered_detail(self):
        Image.new("RGB", (300, 200), "black").save(self.folder / "above.png")
        with self.assertRaises(ValueError):
            jobs.plan(self.detail, None)
        report = self.report()
        self.assertEqual(report["changed"], ["above.png"])
        self.assertEqual(report["blocked"], [self.detail])
        self.assertEqual(json.loads((self.briefs / "court.json").read_text()), [])

    def test_inspection_camera_keeps_local_grid_and_preview_route(self):
        spec = json.loads(references.MANIFEST.read_text())
        detail = spec["images"][self.detail]
        del detail["native_bbox"]
        detail["inspection_camera"] = {"id": "CAM_INSPECT_CHAPEL"}
        references.MANIFEST.write_text(json.dumps(spec))
        self.assertEqual(jobs.plan(self.detail, None)["hall"], {"above": (78, 52)})
        rows = json.loads((self.briefs / "hall.json").read_text())
        row = next(row for row in rows if row["source"] == self.detail)
        self.assertEqual(row["inspection_camera_id"], "CAM_INSPECT_CHAPEL")
        self.assertEqual(row["grid_coordinates"], self.detail)
        self.assertIsNone(row["plate_xy_scale"])

    def test_new_broken_and_missing_are_all_reported(self):
        (self.folder / self.detail).unlink()
        (self.folder / "bad.png").write_bytes(b"PNG")
        Image.new("RGB", (155, 132), "black").save(self.folder / "updates/new.png")
        self.assertEqual(references.prepare(self.folder, self.briefs), 1)
        report = self.report()
        self.assertEqual(report["unreadable"], ["bad.png"])
        self.assertEqual(report["missing"], [self.detail])
        self.assertEqual(report["unassigned"], ["bad.png", "updates/new.png"])
        self.assertTrue((self.briefs / report["inbox"]["updates/new.png"]["local_grid"]).is_file())

    def test_local_group_is_optional_only_until_first_use(self):
        spec = json.loads(references.MANIFEST.read_text())
        spec["local_groups"] = {"extra": [self.detail, "other.png"]}
        spec["images"]["other.png"] = spec["images"][self.detail]
        references.MANIFEST.write_text(json.dumps(spec))
        original = (self.folder / self.detail).read_bytes()
        (self.folder / self.detail).unlink()
        self.assertEqual(references.prepare(self.folder, self.briefs), 0)
        self.assertEqual(self.report()["unavailable_local"], ["other.png", self.detail])
        self.assertEqual(references.prepare(self.folder, self.briefs, complete=True), 1)
        with self.assertRaisesRegex(ValueError, "local original"):
            jobs.plan(self.detail, None)
        (self.folder / self.detail).write_bytes(original)
        self.assertEqual(references.prepare(self.folder, self.briefs), 1)
        self.assertEqual(self.report()["missing"], ["other.png"])
        (self.folder / "other.png").write_bytes(original)
        self.assertEqual(references.prepare(self.folder, self.briefs), 0)
        for name in spec["local_groups"]["extra"]:
            (self.folder / name).unlink()
        self.assertEqual(references.prepare(self.folder, self.briefs), 1)
        self.assertEqual(self.report()["missing"], ["other.png", self.detail])

    def test_cannot_mark_authoritative_inputs_optional(self):
        spec = json.loads(references.MANIFEST.read_text())
        spec["local_groups"] = {"lock": ["above.png"]}
        references.MANIFEST.write_text(json.dumps(spec))
        with self.assertRaisesRegex(ValueError, "Invalid local"):
            references.prepare(self.folder, self.briefs)

    def test_serial_timeout_retries_only_stalled_preview(self):
        runs = []

        def worker(name, views, timeout=75):
            runs.append((name, timeout))
            if name == "court" and timeout == 75:
                raise subprocess.TimeoutExpired("Blender", timeout)

        with (
            patch.object(jobs, "blender_slot") as queue,
            patch.object(jobs, "preview", worker),
            patch("sys.argv", ["jobs", "--layers", "hall", "court"]),
        ):
            self.assertEqual(jobs.main(), 0)
            queue.assert_called_once_with()
        self.assertCountEqual(runs, [("court", 75), ("hall", 75), ("court", 180)])
        self.assertEqual(runs[-1], ("court", 180))

    def test_preview_rejects_multiple_workers(self):
        with patch("sys.argv", ["jobs", "--layers", "hall", "--workers", "2"]):
            with self.assertRaises(SystemExit):
                jobs.main()
