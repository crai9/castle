"""Run with Python's standard library from the package directory."""
from pathlib import Path
import unittest
from unittest.mock import Mock

import restore


class ArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = restore.manifest()

    def test_source_targets(self):
        names = {row["target"] for row in self.rows}
        for suffix in ("recon3/code/probe3.cpp", "recon3/code/rig19.py", "recon4/code/packet4.py",
                       "recon4/inputs/poses.json", "recon4/code/linkreview4.py"):
            self.assertIn("build/lake/" + suffix, names)
        self.assertTrue(all(Path(x).suffix in {".py", ".json", ".cpp", ".csv"} for x in names))
        self.assertEqual(len(names), len(self.rows))
        registered = {row["source"] for row in self.rows}
        on_disk = {f.relative_to(restore.HERE).as_posix() for folder in ("r3", "r4")
                   for f in (restore.HERE / folder).rglob("*")
                   if f.is_file() and "__pycache__" not in f.parts}
        self.assertEqual(registered, on_disk)

    def test_studio_keeps_original_pins(self):
        source = restore.load(restore.HERE / "requirements.json")["upstream"]
        original = {r["path"]: r["sha256"] for r in source}
        current = {r["path"]: r["sha256"] for r in restore.studio_host(source)}
        self.assertTrue(original.keys() <= current.keys())
        self.assertEqual({key for key, value in original.items() if current[key] != value},
                         {"src/receipts.py", "src/refinement/run.py"})
        with self.assertRaisesRegex(ValueError, "original source pin"):
            restore.studio_host([r for r in source if r["path"] != "src/receipts.py"])

    def test_unsafe_paths(self):
        for value in ("", ".", "../child", "/absolute", "a/../b", "a//b", r"a\b", "X:/letter"):
            with self.subTest(path=value), self.assertRaises(ValueError):
                restore.child(restore.HERE, value)

    def test_plan_preserves_an_identical_file(self):
        row = dict(target="mapping.json", sha256=restore.digest(restore.HERE / "mapping.json"))
        self.assertEqual(restore.plan(restore.HERE, [row]), [])

    def test_conflict_aborts_whole_plan(self):
        row = dict(target="mapping.json", sha256="0" * 64)
        with self.assertRaisesRegex(ValueError, "Refusing differing files"):
            restore.plan(restore.HERE, [self.rows[0], row])

    def test_concurrent_writer_keeps_the_file(self):
        target = Mock()
        target.open.side_effect = FileExistsError()
        with self.assertRaises(FileExistsError):
            restore.install([(self.rows[0], target)])
        target.open.assert_called_once_with("xb")

    def test_identity_and_handling_of_the_two_trials(self):
        facts = restore.load(restore.HERE / "measurements.json")
        for label in ("Z", "Z2"):
            for stage in ("layout", "candidate"):
                check = facts[label][stage]
                self.assertTrue(check["walk_passed"])
                self.assertEqual((check["walk"], check["sockets"], check["passages"]), (825, 9, 33))
                self.assertEqual((check["stair_samples"], check["passage_samples"]), (2710, 12048))
                self.assertFalse(check["gallery"]["portal"]["blocked"])
                self.assertFalse(check["gallery"]["body"]["blocked"])
                self.assertGreater(check["gallery"]["headroom_m"], 2.6)
                self.assertTrue(check["channel"]["passed"])
            self.assertTrue(facts[label]["candidate"]["joins_passed"])
            self.assertFalse(facts[label]["candidate"]["original_sites_passed"])
        self.assertNotEqual(facts["Z"]["options"]["placement"], facts["Z2"]["options"]["placement"])

    def test_decision_register(self):
        decisions = restore.load(restore.HERE / "decisions.json")
        self.assertEqual(len({entry["id"] for entry in decisions}), 86)
        self.assertEqual({entry["status"] for entry in decisions},
                         {"adopted", "partial", "rejected", "open", "conflicted"})


if __name__ == "__main__":
    unittest.main()
