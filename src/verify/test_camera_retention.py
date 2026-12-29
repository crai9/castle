"""Exercise the exact camera retirement boundary on private temporary fixtures only."""
from dataclasses import replace
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch

from src import receipts
from src.verify import camera_retention as cr


class CameraRetention(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.key = "build/lake/recon4/review/cameras/Y-candidate.blend"
        self.item = cr.Copy(self.key, 6, "A", "linked", "B", "model", "C")
        self.path = self.root / self.key
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(b"sample")
        st = self.path.stat()
        self.meta = {"size": st.st_size, "mtime_ns": st.st_mtime_ns, "mode": stat.S_IMODE(st.st_mode)}

    def test_candidate_protections(self):
        self.assertEqual(cr.check_candidate(self.root, self.key, set(), self.meta), self.path)
        for key in (self.key.replace("/Y-", "/Z-"), self.key.replace("/Y-", "/Z2-"),
                    self.key.replace("/cameras/", "/linked/"), self.key.replace("recon4", "recon2")):
            with self.assertRaisesRegex(ValueError, "Protected"):
                cr.check_candidate(self.root, key, set(), self.meta)
        with self.assertRaisesRegex(ValueError, "Tracked"):
            cr.check_candidate(self.root, self.key, {self.key.removeprefix("build/")}, self.meta)
        with self.assertRaisesRegex(ValueError, "metadata"):
            cr.check_candidate(self.root, self.key, set(), dict(self.meta, size=7))
        other = self.path.with_suffix(".copy")
        os.link(self.path, other)
        with self.assertRaisesRegex(ValueError, "metadata"):
            cr.check_candidate(self.root, self.key, set(), self.meta)
        self.path.unlink()
        self.path.symlink_to(other)
        with self.assertRaisesRegex(ValueError, "regular"):
            cr.check_candidate(self.root, self.key, set(), self.meta)

    def test_approval_is_bound_to_archive_model_link_and_file(self):
        token = cr.approved([self.item], None)
        self.assertEqual(cr.approved([self.item], token), token)
        for key in vars(self.item):
            changed = replace(self.item, **{key: 7 if key == "size" else "new"})
            with self.assertRaisesRegex(ValueError, "matching approval"):
                cr.approved([changed], token)
        with patch.object(cr, "PIN", "different"):
            with self.assertRaisesRegex(ValueError, "matching approval"):
                cr.approved([self.item], token)
        with self.assertRaises(ValueError):
            cr.approved([], token)

    def test_dependencies_and_mutation_stop_apply(self):
        index = receipts.Index(self.root)
        index.users[self.key].add(("proof.json", "rig receipt"))
        cr.check_users(index, self.key)
        for role in ("queue queued", "viewer", "archive requires source", "recipe baseline"):
            index.users[self.key].add(("consumer", role))
            with self.assertRaisesRegex(ValueError, "still used"):
                cr.check_users(index, self.key)
            index.users[self.key].remove(("consumer", role))
        observed = {self.path: receipts.signature(self.path)}
        cr.unchanged(observed)
        self.path.write_bytes(b"new")
        with self.assertRaisesRegex(ValueError, "changed"):
            cr.unchanged(observed)

    def test_live_queue_or_open_file_and_dry_run(self):
        for lock in ("build/refinements/.lock", "build/refinements/.rtx.lock", "build/render-farm/.register"):
            p = self.root / lock
            p.parent.mkdir(parents=True, exist_ok=True)
            p.touch()
        with patch.object(cr.storage, "reservations", return_value={"job": 100}):
            with self.assertRaisesRegex(ValueError, "submitted"):
                with cr.idle(self.root):
                    self.fail()
        observed = {self.path: receipts.signature(self.path)}
        with (patch.object(cr.viewer_links, "ROOT", self.root),
              patch.object(cr, "plan", return_value=([self.item], observed)),
              patch.object(cr.subprocess, "run") as opened):
            token = cr.review(self.root, set(), None)
            opened.assert_not_called()
            with self.assertRaisesRegex(ValueError, "approval"):
                cr.review(self.root, set(), "other")
            opened.return_value.returncode = 0
            with self.assertRaisesRegex(ValueError, "File open"):
                cr.review(self.root, set(), token)
            self.assertTrue(self.path.exists())
            opened.return_value.returncode = 1
            opened.return_value.stdout = opened.return_value.stderr = b""
            cr.review(self.root, set(), token)
            self.assertFalse(self.path.exists())
