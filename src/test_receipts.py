"""Local dependency tracing must work even after an input goes missing."""
import json
from pathlib import Path
import tempfile
import unittest

from src import receipts


class TestReceipts(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.work = self.root / "build/trial"
        self.work.mkdir(parents=True)
        self.model = self.work / "model.blend"
        self.model.write_bytes(b"old")
        self.after = self.work / "candidate.blend"
        self.after.write_bytes(b"new")

    def make(self):
        return receipts.record(self.root, self.work, "build", [self.model], [self.after])

    def test_immutable_readback_and_drift(self):
        proof = self.make()
        self.assertEqual(self.make(), proof)
        self.assertNotIn(str(self.root), proof.read_text())
        receipts.verify(self.root, proof)
        self.after.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "outputs"):
            receipts.verify(self.root, proof)
        self.assertNotEqual(self.make(), proof)
        self.after.write_bytes(b"new")
        proof.chmod(0o644)
        proof.write_bytes(proof.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            self.make()
        self.assertTrue(receipts.Index(self.root).scan().errors)

    def test_through_rig_and_queue_to_viewer(self):
        proof = self.make()
        d = self.work / "review/linked"
        d.mkdir(parents=True)
        meta = {"source": "//../../candidate.blend", "file": "trial-link.blend",
                "inputs": {"legacy": {"file": "//../cameras/old.blend"},
                           "images": {"x": {"file": "//../../photo.png"}}}}
        (d / "trial-link.json").write_text(json.dumps(meta))
        (self.work / "compare.html").write_text(
            'const sample={"rig":"review/linked/trial-link.blend","data":"https://example.org/skip.png"}')
        jobs = self.root / "build/render-farm/jobs"
        jobs.mkdir(parents=True)
        (jobs / "job-01.json").write_text(json.dumps({"state": "queued", "scenes": {"a": str(self.model)}}))
        self.model.unlink()
        with self.assertRaisesRegex(ValueError, "inputs"):
            receipts.verify(self.root, proof)
        index = receipts.Index(self.root).scan()
        self.assertFalse(index.errors)
        self.assertEqual({r[1] for r in index.consumers(self.model)},
                         {"queue queued", "build input", "build output", "rig model", "rig receipt", "viewer"})
        self.assertIn("viewer", [r[1] for r in index.consumers(self.work / "photo.png")])
        self.assertNotIn("build/trial/https:/example.org/skip.png", index.users)
        self.assertEqual([r[1] for r in index.consumers(d.parent / "cameras/old.blend")], ["provenance"])

    def test_unsafe_alias_and_missing_inputs(self):
        link = self.work / "alias"
        link.symlink_to(self.model)
        for source in (link, self.after, self.work / "missing"):
            with self.assertRaises(ValueError):
                receipts.record(self.root, self.work, "build", [source], [self.after])

    def test_index_cannot_walk_symlinks(self):
        folder = self.root / "external"
        folder.mkdir()
        (folder / "example.html").write_text('<a href="../build/trial/model.blend">review</a>')
        (self.work / "external").symlink_to(folder)
        (self.work / "ref.html").symlink_to(folder / "example.html")
        self.assertEqual(receipts.Index(self.root).scan().count, 0)

    def test_recorded_image_and_archive(self):
        d = self.root / "build/archives/backup"
        d.mkdir(parents=True)
        (d / "manifest.json").write_text(json.dumps(
            {"files": [{"path": "build/trial/model.blend"}],
             "sources": [{"path": "build/trial/candidate.blend"}], "frames": []}))
        index = receipts.Index(self.root).scan()
        self.assertEqual([r[1] for r in index.consumers(self.model)], ["archived copy"])
        self.assertEqual([r[1] for r in index.consumers(self.after)], ["archive requires source"])
