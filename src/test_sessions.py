"""Exercise the building workflow on miniature local Git worktrees, without Blender."""

import fcntl
import os
from pathlib import Path
import select
import shutil
import subprocess
import sys
import tempfile
import unittest

from src.sessions import INPUTS, MANIFEST, ROOT, SETUP, digest, git, read, write


class BuildingSessions(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "castle test"
        self.root.mkdir()
        git(self.root, "init", "-q")
        (self.root / ".gitignore").write_text("/build/\n__pycache__/\n")
        for name in (*SETUP, "src/study/provenance.py", "src/study/hall.py", "src/study/court.py"):
            path = self.root / name
            path.parent.mkdir(exist_ok=True, parents=True)
            if name in {
                "src/sessions.py",
                "src/studio/__init__.py",
                "src/studio/__main__.py",
                "src/studio/records.py",
                "src/storage.py",
                "src/blender_queue.py",
                "src/thermal.py",
                "src/refinement/routing.py",
                "src/study/provenance.py",
                "Makefile",
            }:
                shutil.copyfile(ROOT / name, path)
            else:
                path.touch()
        git(self.root, "add", ".")
        git(
            self.root,
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.invalid",
            "-c",
            "commit.gpgSign=false",
            "commit",
            "-qm",
            "Starting point",
        )
        # Inputs added since HEAD, as in a live lake checkout.
        self.scene = self.root / "build/accepted.blend"
        self.scene.parent.mkdir()
        self.scene.write_bytes(b"test input")
        write(self.root / INPUTS, {"build/accepted.blend": digest(self.scene)})
        (self.root / "AGENTS.md").write_text("Current instructions")
        image = self.root / "reference/lake.png"
        image.parent.mkdir()
        image.write_bytes(b"test image")
        write(self.root / MANIFEST, {"images": {"lake.png": {"sha256": digest(image)}}})
        self.hall = self.root / "build/sessions/hall"

    def launch(self, *args, root=None):
        return subprocess.Popen(
            [sys.executable, "-m", "src.sessions", *args],
            cwd=root or self.root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

    def result(self, process, success=True):
        out, err = process.communicate(timeout=15)
        self.assertEqual(process.returncode == 0, success, out + err)
        return out + err

    def start(self, name="hall"):
        return self.launch("session", "--feature", name, "--module", "src/study/hall.py")

    def test_copy_scope_and_release(self):
        before = git(self.root, "status", "--short")
        self.result(self.start())
        self.assertEqual(git(self.root, "status", "--short"), before)
        self.assertEqual((self.hall / "AGENTS.md").read_text(), "Current instructions")
        self.assertFalse((self.hall / "build/accepted.blend").samefile(self.scene))
        snapshot = self.result(self.launch("sessions", root=self.hall))
        self.assertIn("detail/hall", snapshot)
        self.assertIn("make session-check", snapshot)
        self.assertIn("home mode", snapshot)
        self.assertIn("Castle Studio", snapshot)
        subprocess.run(
            [sys.executable, "-B", "-m", "src.studio", "work", "hall", "--title", "Hall doors"],
            cwd=self.hall, check=True, capture_output=True, timeout=10,
        )
        self.assertEqual(read(self.root / "build/studio/work/hall.json")["title"], "Hall doors")
        self.assertFalse((self.hall / "build/studio").exists())
        (self.hall / "src/study/hall.py").write_text("detail")
        self.assertIn(
            "Generator changed", self.result(self.launch("session-check", root=self.hall))
        )
        (self.hall / "src/study/court.py").write_text("outside claim")
        self.assertIn("Outside", self.result(self.launch("session-check", root=self.hall), False))
        self.result(self.launch("release-session", "--feature", "hall"))
        self.assertTrue((self.hall / "build/accepted.blend").exists())
        self.assertIn("Inactive", self.result(self.launch("session-check", root=self.hall), False))
        self.result(self.start("hall-next"))

    def test_simultaneous_claims_and_stale_inputs(self):
        first, second = self.start(), self.start("other")
        outputs = [job.communicate(timeout=15) for job in (first, second)]
        self.assertEqual(sorted([first.returncode, second.returncode]), [0, 1], outputs)
        self.assertIn("reserved", str(outputs))
        self.scene.write_text("drift")
        failed = self.launch("session", "--feature", "court", "--module", "src/study/court.py")
        self.assertIn("changed input", self.result(failed, False))
        self.assertFalse((self.hall.parent / "court").exists())

    def test_independent_writers_and_private_inputs(self):
        hall = self.start()
        court = self.launch("session", "--feature", "court", "--module", "src/study/court.py")
        self.result(hall)
        self.result(court)
        (self.hall / "src/study/hall.py").write_text("hall detail")
        other = self.hall.parent / "court"
        (other / "src/study/court.py").write_text("court detail")
        (self.hall / "reference/lake.png").write_bytes(b"changed")
        self.assertIn(
            "changed input", self.result(self.launch("session-check", root=self.hall), False)
        )
        self.assertIn("Generator changed", self.result(self.launch("session-check", root=other)))
        self.assertEqual((other / "src/study/hall.py").read_text(), "")

    def test_only_additive_reference_proposals(self):
        self.result(self.start())
        manifest = read(self.hall / MANIFEST)
        image = self.hall / "reference/door.png"
        image.write_bytes(b"close-up")
        manifest["images"]["door.png"] = {"sha256": digest(image)}
        write(self.hall / MANIFEST, manifest)
        self.assertIn("door.png", self.result(self.launch("session-check", root=self.hall)))
        manifest["images"]["lake.png"]["plate"] = "other"
        write(self.hall / MANIFEST, manifest)
        self.assertIn(
            "registration changed", self.result(self.launch("session-check", root=self.hall), False)
        )

    def test_linked_command_waits_for_primary_lake_lock(self):
        self.result(self.start())
        lock = self.root / "build/refinements/.lock"
        lock.parent.mkdir()
        with lock.open("a") as stream:
            fcntl.flock(stream, fcntl.LOCK_EX)
            (lock.parent / ".away").touch()
            snapshot = self.result(self.launch("sessions", root=self.hall))
            self.assertIn("mac queue busy", snapshot)
            self.assertIn("away mode", snapshot)
            # Use a fake thermal probe only inside the synthetic checkout.
            (self.hall / "src/thermal.py").write_text("def guard_local(): pass\ndef thermal_state(): return 'nominal'\n")
            job = subprocess.Popen(
                [sys.executable, "-m", "src.blender_queue", "-c", "print('ran')"],
                cwd=self.hall,
                env=dict(os.environ, BLENDER=sys.executable),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            ready, _, _ = select.select([job.stderr], [], [], 10)
            self.assertTrue(ready)
            self.assertIn("Waiting for the shared Blender queue", job.stderr.readline())
            self.assertIsNone(job.poll())
        self.assertEqual(self.result(job).strip(), "ran")


if __name__ == "__main__":
    unittest.main()
