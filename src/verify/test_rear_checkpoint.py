"""Negative tests for cleanup boundaries and rear evidence."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from . import rear_checkpoint as rear
from .clean import clean


class RearTests(unittest.TestCase):
    def test_clean_preserves_user_files_and_scene_links(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            folder = root / "draft"
            folder.mkdir()
            (folder / "checks.json").touch()
            (folder / "castle_study.blend").touch()
            (folder / "notes.json").touch()
            grids = root / "references/grids"
            grids.mkdir(parents=True)
            scratch = grids / "0123456789abcdef.jpg"
            scratch.touch()
            (root / "above.png").touch()
            (root / "preview_hall").symlink_to(root, target_is_directory=True)
            token = clean(root)
            self.assertTrue(scratch.exists())
            scratch.write_bytes(b"different")
            with self.assertRaises(ValueError):
                clean(root, token)
            self.assertTrue(scratch.exists())
            clean(root, clean(root))
            self.assertFalse(scratch.exists())
            self.assertTrue((folder / "checks.json").exists())
            self.assertTrue((folder / "castle_study.blend").exists())
            self.assertTrue((folder / "notes.json").exists())
            self.assertTrue((root / "above.png").exists())

    def test_reject_stale_inputs_or_images(self):
        record = rear.read(rear.MANIFEST)
        for key in ("inputs", "files"):
            with (
                self.subTest(key=key),
                patch.object(rear, "evidence", return_value={key: "changed"}),
            ):
                with self.assertRaisesRegex(ValueError, key):
                    rear.check()

    def test_reject_missing_camera(self):
        with (
            patch.object(rear, "read", return_value={"masks": {"A": "only"}}),
            patch.object(rear, "evidence", return_value={}),
        ):
            with self.assertRaisesRegex(ValueError, "mask"):
                rear.check()
