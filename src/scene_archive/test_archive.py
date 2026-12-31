"""Small, offline scene archives. Each checkout is a temporary fixture."""

import csv
import hashlib
import json
from pathlib import Path
import shutil
import stat
import tempfile
import unittest
from unittest.mock import patch

from src import storage
from src.verify.test_blend_pack import fixture
from . import archive
from .inventory import HISTORY, WORK, scan, totals


class ArchiveTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.study = self.root / "build/lake/recon9"
        self.work = self.root / WORK
        self.store = self.work / "archives/pairs"
        self.paths = []
        for variant in ("First", "Second"):
            folder = self.study / variant
            folder.mkdir(parents=True)
            (folder / "recipe.json").write_text('{"build":"candidate"}')
            p = folder / "candidate.blend"
            p.write_bytes(fixture(b"castle", variant.encode(), b"common"))
            self.paths.append(p.relative_to(self.root).as_posix())
        self.pin = None

    def measure(self):
        result = archive.plan(self.root, "pairs", self.paths[::-1])
        self.pin = result["manifest_sha256"]
        return result

    def create(self):
        self.measure()
        return archive.pack(self.root, "pairs", self.pin)

    def test_restore_without_sources_or_plan(self):
        report = self.create()
        self.assertEqual(report["unique_frames"], 4)
        self.assertEqual(report["frame_references"], 6)
        self.assertEqual(report["retained_models"], 0)
        self.assertEqual(report["total_archive_bytes"], sum(p.stat().st_size for p in self.store.iterdir()))
        other = self.root / "separate"
        shutil.copytree(self.store, other / WORK / "archives/fresh")
        result = archive.verify(other, "fresh", self.pin, destination="test", only=[self.paths[1]])
        self.assertEqual(result["restored"], self.paths[1:])
        restored = other / WORK / "restores/test"
        self.assertFalse((restored / self.paths[0]).exists())
        original, copy = self.root / self.paths[1], restored / self.paths[1]
        self.assertEqual(copy.read_bytes(), original.read_bytes())
        self.assertEqual(stat.S_IMODE(copy.stat().st_mode), stat.S_IMODE(original.stat().st_mode))
        self.assertEqual(copy.stat().st_mtime_ns, original.stat().st_mtime_ns)
        self.assertFalse((other / self.paths[1]).exists())
        self.assertEqual(archive.inventory(other)["archives"][0]["originals_present"], 0)

    def test_scratch_all_and_no_second_archive(self):
        self.create()
        archive.verify(self.root, "pairs", self.pin, trial=True)
        self.assertFalse(list((self.work / "scratch").iterdir()))
        status = archive.inventory(self.root)
        record = status["archives"][0]
        self.assertTrue(record["verified"])
        self.assertEqual(record["tested_restores"], 2)
        self.assertEqual(record["originals_present"], 2)
        self.assertEqual(status["inventory"]["protected"], 2)
        self.assertEqual(json.loads((self.work / "status.json").read_bytes()), status)
        with self.assertRaisesRegex(ValueError, "Protected"):
            archive.plan(self.root, "duplicate", self.paths)
        with self.assertRaisesRegex(ValueError, "fresh plan"):
            self.measure()
        with self.assertRaisesRegex(ValueError, "new archive"):
            archive.pack(self.root, "pairs", self.pin)

    def test_wrong_pin_source_drift_and_new_consumer_stop_copy(self):
        self.measure()
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            archive.pack(self.root, "pairs", "0" * 64)
        page = self.study / "review.html"
        page.write_text('<a href="First/candidate.blend">Live trial</a>')
        with self.assertRaisesRegex(ValueError, "in use"):
            archive.pack(self.root, "pairs", self.pin)
        page.write_text("")
        (self.root / self.paths[0]).write_bytes(fixture(b"new geometry"))
        with self.assertRaisesRegex(ValueError, "changed"):
            archive.pack(self.root, "pairs", self.pin)
        self.assertFalse(self.store.exists())

    def test_bad_archive_pin_corruption_and_no_output(self):
        self.create()
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            archive.verify(self.root, "pairs", "f" * 64)
        pool = self.store / "frames.bin"
        pool.write_bytes(b"Z" + pool.read_bytes()[1:])
        with self.assertRaisesRegex(ValueError, "Corrupt"):
            archive.verify(self.root, "pairs", self.pin, destination="broken")
        self.assertFalse((self.work / "restores/broken").exists())
        self.assertFalse(archive.inventory(self.root)["archives"][0]["verified"])

    def test_recovery_uses_only_the_archive(self):
        self.create()
        for section in ("plans", "proofs"):
            (self.work / section / "pairs.json").write_text("{")
        report = archive.verify(self.root, "pairs", self.pin, trial=True)
        self.assertEqual(report["restored"], self.paths)
        self.assertIsNone(report["source_private_bytes"])
        self.assertTrue(archive.inventory(self.root)["archives"][0]["verified"])

    def test_never_overwrite_or_follow_restore_alias(self):
        self.create()
        archive.verify(self.root, "pairs", self.pin, destination="first")
        with self.assertRaises(FileExistsError):
            archive.verify(self.root, "pairs", self.pin, destination="first")
        with self.assertRaisesRegex(ValueError, "Absent"):
            archive.verify(self.root, "pairs", self.pin, trial=True, only=["nobody.blend"])
        with self.assertRaises(ValueError):
            archive.verify(self.root, "pairs", self.pin, destination="../unsafe")
        (self.work / "restores/alias").symlink_to(self.study, target_is_directory=True)
        with self.assertRaises(FileExistsError):
            archive.verify(self.root, "pairs", self.pin, destination="alias")

    def test_unsafe_paths(self):
        for name in ("", "..", "a/b", "COM1", "/tmp", "test.zip", "folder\\x", "x" * 65):
            with self.subTest(name=name), self.assertRaises(ValueError):
                archive.plan(self.root, name, self.paths)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            archive.plan(self.root, "dupe", self.paths * 2)

    def test_workspace_symlink(self):
        (self.root / WORK).symlink_to(self.study, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "Unsafe"):
            archive.inventory(self.root)
        self.assertFalse((self.study / "inventory.json").exists())

    def test_no_guessing_when_index_is_broken(self):
        (self.study / "First/recipe.json").write_text("{")
        self.assertEqual(archive.inventory(self.root)["index_errors"], 1)
        with self.assertRaisesRegex(ValueError, "incomplete"):
            self.measure()

    def test_dependency_and_baseline_protection(self):
        fixed = self.root / "specs/study/session_inputs.json"
        fixed.parent.mkdir(parents=True)
        fixed.write_text(json.dumps({self.paths[0]: "pin"}))
        (self.study / "output.blend").symlink_to(self.root / self.paths[1])
        (self.study / "After.blend1").touch()
        (self.study / "J").mkdir()
        (self.study / "J/layout.blend").touch()
        report = scan(self.root)
        classes = {r["path"]: r["role"] for r in report["scenes"]}
        self.assertEqual(classes[self.paths[0]], "protected")
        self.assertEqual(classes[self.paths[1]], "referenced")
        self.assertEqual(classes["build/lake/recon9/After.blend1"], "protected")
        self.assertEqual(classes["build/lake/recon9/J/layout.blend"], "protected")
        with self.assertRaisesRegex(ValueError, "Protected"):
            self.measure()

    def test_historical_hash_must_match(self):
        history = self.root / HISTORY
        history.parent.mkdir(parents=True)
        source = self.root / self.paths[0]
        with history.open("w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["File", "Group", "Path dependencies", "Bytes", "SHA-256"])
            writer.writerow([self.paths[0], "Hold for lineage check", "", source.stat().st_size,
                             hashlib.sha256(b"wrong").hexdigest()])
        with self.assertRaisesRegex(ValueError, "Wrong SHA"):
            self.measure()

    def test_protected_control_when_historical_csv_is_missing(self):
        p = self.root / "build/lake/l3c/T"
        p.mkdir(parents=True)
        (p / "recipe.json").write_text("{}")
        (p / "candidate.blend").write_bytes(fixture(b"accepted"))
        with self.assertRaisesRegex(ValueError, "Protected"):
            archive.plan(self.root, "wrong", ["build/lake/l3c/T/candidate.blend"])

    def test_unsupported_stream_retains_its_original_bytes(self):
        p = self.root / self.paths[0]
        data = b"BLENDER unsupported stream"
        p.write_bytes(data)
        with self.assertRaisesRegex(ValueError, "Unsupported seek"):
            self.measure()
        self.assertEqual(p.read_bytes(), data)
        self.assertFalse((self.work / "plans/pairs.json").exists())

    def test_space_and_uncertain_accounting(self):
        with patch("src.scene_archive.inventory.sharing", return_value=None):
            self.assertIsNone(self.measure()["source_private_bytes"])
            with patch("src.storage.preflight", side_effect=storage.SpaceError("low free space")):
                with self.assertRaises(storage.SpaceError):
                    archive.pack(self.root, "pairs", self.pin)
            self.assertFalse(self.store.exists())
            report = archive.pack(self.root, "pairs", self.pin)
            self.assertIsNone(report["estimated_net_bytes"])
        with patch("src.storage.preflight", side_effect=storage.SpaceError("low free space")):
            with self.assertRaises(storage.SpaceError):
                archive.verify(self.root, "pairs", self.pin, destination="no-free-space")
        self.assertFalse((self.work / "restores/no-free-space").exists())

    def test_physical_accounting(self):
        row = dict(size=100, device=2, inode=3, role="reviewable", group=1,
                   private_bytes=10, allocated_bytes=70)
        stats = totals([row, dict(row, inode=4), dict(row, group=2, inode=5)])
        self.assertEqual(stats["logical_bytes"], 300)
        self.assertEqual(stats["allocated_bytes"], 210)
        self.assertEqual(stats["estimated_physical_bytes"], 150)
        self.assertEqual(totals([row, row])["estimated_physical_bytes"], 70)
        self.assertIsNone(totals([dict(row, private_bytes=None)])["estimated_physical_bytes"])

    def test_refresh_savings_for_later_clones_and_changed_sources(self):
        self.create()
        with patch("src.scene_archive.inventory.sharing", return_value=(0, 42, 2)):
            now = archive.inventory(self.root)["archives"][0]
            self.assertEqual(now["source_private_bytes"], 0)
            self.assertEqual(now["estimated_net_bytes"], -now["archive_allocated_bytes"])
            (self.root / self.paths[1]).write_bytes(fixture(b"later"))
            now = archive.inventory(self.root)["archives"][0]
            self.assertTrue(now["verified"])
            self.assertIsNone(now["estimated_net_bytes"])
