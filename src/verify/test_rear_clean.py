"""Exercise cleanup decisions on miniature fixtures, with all removals mocked."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from . import rear_clean as cleanup


class RearCleanupTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.build = Path(folder.name).resolve() / "build"
        self.copy = next(iter(cleanup.COPIES))
        self.keep = cleanup.COPIES[self.copy]
        self.trial = next(iter(cleanup.TRIALS))
        for name in (
            self.copy,
            self.keep,
            self.trial,
            cleanup.ACCEPTED,
            "castle_greybox.blend",
            "crossings/start/input.blend",
            "other/working/study.blend",
            "crossings/notes.json",
        ):
            path = self.build / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"fixture")
        checksum = cleanup.digest(self.build / self.trial)
        self.enterContext(patch.object(cleanup, "ACCEPTED_SHA", checksum))
        self.enterContext(patch.dict(cleanup.TRIALS, {self.trial: checksum}))
        self.remove = self.enterContext(patch.object(Path, "unlink", autospec=True))

    def test_dry_run_and_explicit_subset(self):
        cleanup.review(self.build, set())
        token = cleanup.review(self.build, set(), "duplicates")
        self.remove.assert_not_called()
        with self.assertRaises(SystemExit):
            cleanup.review(self.build, set(), apply=token)
        self.remove.assert_not_called()
        cleanup.review(self.build, set(), "duplicates", token)
        self.remove.assert_called_once_with(self.build / self.copy)

    def test_only_registered_paths_and_no_tracked_files(self):
        items = cleanup.plan(self.build, {self.copy}, "all", {})
        self.assertEqual([item.name for item in items], [self.trial])
        self.assertEqual(
            cleanup.plan(self.build, {self.copy, self.trial}, "all", {}), []
        )

    def test_replaced_file_even_at_equal_size_invalidates_plan(self):
        token = cleanup.review(self.build, set())
        (self.build / self.copy).write_bytes(b"changed")
        with self.assertRaises(SystemExit):
            cleanup.review(self.build, set(), apply=token)
        self.remove.assert_not_called()
        (self.build / self.trial).write_bytes(b"changed")
        self.assertEqual(cleanup.plan(self.build, set(), "all", {}), [])

    def test_missing_or_changed_retained_scene(self):
        (self.build / self.keep).rename(self.build / "moved.blend")
        (self.build / cleanup.ACCEPTED).write_bytes(b"changed")
        self.assertEqual(cleanup.plan(self.build, set(), "all", {}), [])

    def test_changed_during_hashing(self):
        token = cleanup.review(self.build, set())
        original = cleanup.digest

        def changed(path):
            value = original(path)
            if path == self.build / self.keep:
                path.write_bytes(b"modified")
            return value

        with patch.object(cleanup, "digest", changed), self.assertRaises(SystemExit):
            cleanup.review(self.build, set(), apply=token)
        self.remove.assert_not_called()

    def test_symlinked_parent_and_retained_link(self):
        folder = (self.build / self.trial).parent
        moved = folder.rename(self.build / "elsewhere")
        folder.symlink_to(moved, target_is_directory=True)
        kept = self.build / self.keep
        kept.symlink_to(kept.rename(self.build / "keeper.blend"))
        self.assertEqual(cleanup.plan(self.build, set(), "all", {}), [])
