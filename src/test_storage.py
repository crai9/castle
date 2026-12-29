"""Exercise disk admission and safe snapshots without any project scenes."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from src import storage as disk


class DiskTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.jobs = self.root / "build/render-farm/jobs"
        self.jobs.mkdir(parents=True)
        self.enterContext(patch.dict(os.environ, CASTLE_RESERVE_GB="30", CASTLE_WARN_GB="60"))
        self.space = self.enterContext(patch.object(disk.shutil, "disk_usage"))
        self.space.return_value = SimpleNamespace(free=31 * disk.GB)

    def test_pending_jobs_and_recovery(self):
        for i, state in enumerate(("queued", "retrieving", "done", "failed")):
            path = self.jobs / f"job-{i}.json"
            path.write_text(json.dumps(dict(id=path.stem, frames=1, state=state, peak_bytes=400000000)))
        peak = disk.Estimate(downloads=350000000)
        with self.assertRaises(disk.SpaceError):
            disk.preflight(self.root, "submit", peak)
        self.assertEqual(disk.preflight(self.root, "recover", peak, excluding="job-1"), 30250000000)

    def test_legacy_jobs_and_controls(self):
        (self.jobs / "job-1.json").write_text(json.dumps(dict(id="job-1", frames=12, state="sending")))
        with self.assertRaises(disk.SpaceError):
            disk.preflight(self.root, "freeze", disk.Estimate(copies=disk.GB))
        with patch.dict(os.environ, CASTLE_RESERVE_GB="15"):
            self.assertGreater(disk.preflight(self.root, "freeze", disk.Estimate(copies=disk.GB)), 0)
        with patch.dict(os.environ, CASTLE_RESERVE_GB="nan"), self.assertRaises(ValueError):
            disk.preflight(self.root, "bad threshold")
        with self.assertRaises(ValueError):
            disk.Estimate(copies=-1)

    def test_actual_crop_and_side_count(self):
        views = [dict(crop=[200, 100, 300, 300], size=[400, 500])]
        cost = disk.images(views, 2, remote=True)
        self.assertEqual(cost.downloads, 2 * (100 * 200 * 4 + 65536))
        self.assertEqual(cost.frames, 2 * cost.downloads)
        self.assertEqual(cost.archives, 0)
        self.assertGreater(disk.images(views, 2, remote=False, solid=True).arrays, cost.total)

    def test_independent_paths_on_native_and_fallback_copy(self):
        source = self.root / "base.blend"
        source.write_bytes(b"exact")
        def check(name):
            path = self.root / name
            self.assertEqual(disk.freeze(source, path), disk._digest(source))
            self.assertFalse(source.samefile(path))
            self.assertEqual(path.stat().st_nlink, 1)
            path.write_bytes(b"private")
            self.assertEqual(source.read_bytes(), b"exact")
            with self.assertRaises(FileExistsError):
                disk.freeze(source, path)
            self.assertEqual(path.read_bytes(), b"private")
        check("native")
        with patch.object(disk, "_clone", return_value=False):
            check("copy")

    def test_changed_input_never_installed(self):
        source, target = self.root / "scene", self.root / "copy"
        source.write_bytes(b"file")
        with self.assertRaises(ValueError):
            disk.freeze(source, target, expected="0" * 64)
        self.assertFalse(target.exists())
        target.symlink_to(self.root / "other")
        with self.assertRaises(FileExistsError):
            disk.freeze(source, target)
        self.assertTrue(target.is_symlink())
