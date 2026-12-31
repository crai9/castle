"""Temporary, self-contained host tests. No private models, GPUs or reference pictures."""

from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from src import receipts
from src.incremental import Study, triangles
from src.incremental.recipe import derive
from src.incremental.store import PINS, STEMS, STUDY, canonical, fingerprint, geometry_hash, join, publish, split


def mesh(dx=0):
    v = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]], "f")
    v[:, 0] += dx
    f = np.array([[2, 1, 0], [3, 0, 1], [3, 1, 2], [3, 2, 0]], "i")
    return v, f


def prepare(root):
    """A pinned Q pair and an R4 changeset, all made from tiny tetrahedra."""
    base = root / STUDY
    source = base / "inputs/Q"
    source.mkdir(parents=True)
    (base / "measure").mkdir()
    files = []
    g = join({"door": mesh(), "tower": mesh(3)})
    for stem, field in STEMS.items():
        scene = source / f"{stem}.blend"
        scene.write_bytes(stem.encode())
        path = source / f"{field}.npz"
        np.savez(path, **g)
        raw = base / f"measure/raw-{stem}.json"
        raw.write_bytes(canonical(dict(scene=sha256(scene.read_bytes()).hexdigest(),
                                       signature={"door": "d", "tower": "t", "cam": "c"},
                                       locks={"cam": 1}, materials=["stone"])))
        files.extend((scene, path, raw))
    manifest = root / PINS
    manifest.parent.mkdir(parents=True)
    manifest.write_bytes(canonical(dict(packet=[dict(path=k, **v) for k, v in receipts.describe(root, files).items()])))
    db = Study(root)
    models = {}
    v, f = mesh(5)
    key = db.put(v=v, f=f, mi=np.zeros(4, "i"))
    for stem in STEMS:
        models[stem] = dict(base_sha256=db.digest(db.control(stem, "blend")), reused=2, scene_bytes=100,
                            structure={"tower": key}, remove=[], write={"tower": {"op": "mesh", "blob": key}},
                            geometry_sha256=geometry_hash(join({"door": mesh(), "tower": mesh(5)})))
    db.save("Z", models, [manifest])
    (db.output / "recipes").mkdir()
    return db


class GeometryTest(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.db = prepare(self.root)
        self.folder = self.db.output / "recipes"

    def child(self, name="Child", parent="Z", layout=None, candidate=None, pin=None):
        data = dict(parent=parent, parent_sha256=pin or self.db.manifest(parent)["sha256"],
                    layout=layout or {}, candidate=candidate or {})
        (self.folder / f"{name}.json").write_bytes(canonical(data))
        return derive(self.db, name)

    def test_archive_can_explain_only_exact_historical_builders(self):
        from zipfile import ZipFile
        from src.incremental.audit import audit

        folder = self.db.folder("Z")
        name = "src/incremental/blender.py"
        script = self.root / name
        script.parent.mkdir(parents=True, exist_ok=True)
        script.write_bytes(b"old builder")
        scene = folder / "example.blend"
        scene.write_bytes(b"preserve")
        receipts.record(self.root, folder, "build", [script], [scene])
        script.write_bytes(b"new builder")
        with self.assertRaisesRegex(ValueError, "Changed inputs"):
            audit(self.db, "Z")
        with ZipFile(folder / "preview-builder.zip", "x") as z:
            z.writestr(name, b"old builder")
            z.writestr("build/incremental/Z/example.blend", b"preserve")
        rows = audit(self.db, "Z")
        self.assertEqual([key for row in rows for key in row["archived_inputs"]], [name])
        scene.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "Changed outputs"):
            audit(self.db, "Z")

    def test_scoring_api(self):
        groups = split(triangles("Z", root=self.root))
        np.testing.assert_array_equal(groups["tower"][0], mesh(5)[0])
        np.testing.assert_array_equal(groups["door"][0], mesh()[0])
        self.db.verify("Z")

    def test_one_translation_changes_only_one_object(self):
        before = self.db.arrays("Z", "candidate")
        self.child(candidate={"move": {"tower": [.125, 0, 0]}})
        after = self.db.arrays("Child", "candidate")
        self.assertEqual(geometry_hash(before), geometry_hash(self.db.arrays("Z", "candidate")))
        self.assertEqual(geometry_hash(before), geometry_hash(self.db.arrays("Child", "layout")))
        for field in ("names", "ids", "f"):
            np.testing.assert_array_equal(before[field], after[field])
        np.testing.assert_array_equal(split(after)["tower"][0], mesh(5.125)[0])
        np.testing.assert_array_equal(split(after)["door"][0], mesh()[0])
        self.assertEqual(len(list((self.db.output / "objects").glob("*.npz"))), 1)
        self.db.verify("Child")

    def test_change_topology_and_remove_across_generations(self):
        v, f = mesh(12)
        np.savez(self.folder / "spire.npz", v=v, f=f, mi=np.zeros(4, "i"))
        shape = dict(file="spire.npz", materials=["stone"])
        self.child(layout={"add": {"spire": shape}, "remove": ["door"]}, candidate={"replace": {"tower": shape}})
        self.child("Next", parent="Child", layout={"move": {"spire": [1, 0, 0]}})
        layout = split(self.db.arrays("Next", "layout"))
        self.assertEqual(set(layout), {"spire", "tower"})
        np.testing.assert_array_equal(layout["spire"][0], mesh(13)[0])
        np.testing.assert_array_equal(split(self.db.arrays("Next", "candidate"))["tower"][0], v)
        self.assertEqual(len(list((self.db.output / "objects").glob("*.npz"))), 2)
        self.db.verify("Next")

    def test_integrity_and_inventory(self):
        self.child(candidate={"move": {"door": [1, 2, 3]}})
        for r in self.db.output.glob("*/provenance/*.json"):
            receipts.verify(self.root, r)
        reverse = receipts.Index(self.root).scan()
        self.assertFalse(reverse.errors)
        keys = [key for key, _, _ in reverse.consumers(self.db.control("layout", "blend"))]
        self.assertIn("build/incremental/Child/delta.json", keys)
        state = self.db.status()
        self.assertEqual(len(state["variants"]), 2)
        self.assertEqual(state["delta_bytes"], sum(p.stat().st_size for p in self.db.output.glob("*/delta.json"))
                         + sum(p.stat().st_size for p in (self.db.output / "objects").glob("*.npz")))

    def test_immutable_names(self):
        self.child(layout={"remove": ["door"]})
        self.child(layout={"remove": ["door"]})
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            self.child(layout={"remove": ["tower"]})
        self.db.verify("Child")

    def test_changed_base(self):
        self.db.control("layout", "blend").write_bytes(b"different")
        with self.assertRaisesRegex(ValueError, "Frozen Q input"):
            self.db.verify("Z")

    def test_changed_object(self):
        chunk = next((self.db.output / "objects").glob("*.npz"))
        chunk.chmod(0o644)
        chunk.write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError, "Corrupt"):
            self.db.arrays("Z", "candidate")
        with self.assertRaisesRegex(ValueError, "Damaged"):
            self.db.verify("Z")

    def test_parent_signature(self):
        with self.assertRaisesRegex(ValueError, "parent"):
            self.child(pin="0" * 64, candidate={"remove": ["door"]})
        self.child(candidate={"remove": ["door"]})
        path = self.db.folder("Z") / "delta.json"
        row = self.db.manifest("Z")
        row.pop("sha256")
        row["models"]["layout"]["scene_bytes"] += 1
        path.chmod(0o644)
        path.write_bytes(canonical(dict(row, sha256=fingerprint(row))))
        with self.assertRaisesRegex(ValueError, "damaged"):
            self.db.verify("Child")

    def test_unsafe_paths(self):
        for name in ("../archive", "Z/model", "objects", "J", "Q", "recipes", "."):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.db.folder(name)
        alias = self.db.folder("alias")
        alias.symlink_to(self.db.folder("Z"))
        with self.assertRaisesRegex(ValueError, "Unsafe"):
            self.db.verify("alias")
        with self.assertRaisesRegex(ValueError, "recipe-local"):
            self.child(layout={"add": {"rogue": dict(file="../../test.npz")}})

    def test_invalid_mesh_and_edit(self):
        v, f = mesh()
        f[0, 0] = 99
        np.savez(self.folder / "bad.npz", v=v, f=f, mi=np.zeros(4, "i"))
        for args in ({"move": {"cam": [0, 1, 0]}}, {"remove": ["missing"]},
                     {"move": {"door": [0, 0, 0]}}, {"remove": ["tower", "tower"]},
                     {"move": {"door": [1, 0, 0]}, "remove": ["door"]},
                     {"replace": {"tower": {"file": "bad.npz", "materials": ["stone"]}}}):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.child(candidate=args)
        self.assertFalse(self.db.folder("Child").exists())

    def test_bad_vertex_range(self):
        data = join({"a": mesh(), "b": mesh(2)})
        data["f"][-1] = 0
        with self.assertRaisesRegex(ValueError, "Discontinuous"):
            split(data)

    def test_invalid_recipe_structure(self):
        (self.folder / "unreadable.npz").write_bytes(b"not a mesh")
        for malformed in (["door"], {"replace": {"tower": 3}}, {"add": {"spire": {}}},
                          {"add": {"spire": {"file": "unreadable.npz"}}}):
            with self.subTest(value=malformed), self.assertRaises(ValueError):
                self.child(candidate=malformed)
        self.assertFalse(self.db.folder("Child").exists())

    def test_recheck_recipe_before_compiling(self):
        def edit(*_):
            (self.folder / "Child.json").write_bytes(b"{}")

        with patch("src.incremental.recipe.storage.preflight", side_effect=edit):
            with self.assertRaisesRegex(ValueError, "changed during preflight"):
                self.child(layout={"remove": ["tower"]})
        self.assertFalse(self.db.folder("Child").exists())

    def test_damaged_existing_location(self):
        dest = self.root / "test"
        publish(dest, b"ok")
        publish(dest, b"ok")
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            publish(dest, b"different")
        self.assertEqual(dest.read_bytes(), b"ok")


if __name__ == "__main__":
    unittest.main()
