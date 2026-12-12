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

    def test_parallel_timeout_retries_only_stalled_preview(self):
        runs = []

        def worker(name, views, timeout=75):
            runs.append((name, timeout))
            if name == "court" and timeout == 75:
                raise subprocess.TimeoutExpired("Blender", timeout)

        with (
            patch.object(jobs, "preview", worker),
            patch("sys.argv", ["jobs", "--layers", "hall", "court"]),
        ):
            self.assertEqual(jobs.main(), 0)
        self.assertCountEqual(runs, [("court", 75), ("hall", 75), ("court", 180)])
        self.assertEqual(runs[-1], ("court", 180))
