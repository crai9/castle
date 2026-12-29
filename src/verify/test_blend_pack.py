"""Small seekable raw Zstandard fixtures, archive integrity and no-overwrite checks."""

import hashlib
from pathlib import Path
import os
import stat
import tempfile
import unittest

if __package__:
    from . import blend_pack as bp
else:
    import blend_pack as bp


def fixture(*chunks):
    # A raw final block in a single-segment frame. No external compressor is needed.
    frames = [b"\x28\xb5\x2f\xfd\x20" + bytes([len(c)]) + (len(c) * 8 + 1).to_bytes(3, "little") + c
              for c in chunks]
    return b"".join(frames) + bp.table((len(f), len(c)) for f, c in zip(frames, chunks))


def sha(content):
    return hashlib.sha256(content).hexdigest()


class Archive(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.container = self.root / "pack"
        self.out = self.root / "restored"
        self.model = self.root / "model.blend"
        self.model.write_bytes(fixture(b"common", b"source"))
        self.pairs = {}
        for name, data in (("one.blend", fixture(b"common", b"first", b"common")),
                          ("folder/two.blend", fixture(b"common", b"second", b"first"))):
            path = self.root / name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(data)
            stamp = 1600000000123456700
            os.utime(path, ns=(stamp, stamp))
            if os.name == "posix":
                path.chmod(0o640)
            self.pairs[name] = (sha(data), "model.blend", sha(self.model.read_bytes()))

    def create(self, external=False):
        preview = bp.collect(self.root, self.pairs, external)
        plan = bp.describe(preview, bp.encode(preview))
        result = bp.pack(self.root, self.pairs, external, self.container)
        self.assertEqual(result, plan)
        self.assertEqual(result["total_archive_bytes"], sum(p.stat().st_size for p in self.container.iterdir()))
        self.assertEqual(result["frame_references"], 6)
        self.assertEqual(result["unique_frames"], 3)
        self.assertEqual(result["stored_frames"], 2 if external else 3)
        return result

    def test_self_contained(self):
        plan = self.create()
        report = bp.verify(self.root / "absent", self.container, plan["manifest_sha256"], self.out)
        self.assertEqual(report["restored_files"], 2)
        for name in self.pairs:
            a, b = self.root / name, self.out / name
            self.assertEqual(a.read_bytes(), b.read_bytes())
            self.assertEqual(a.stat().st_mtime_ns, b.stat().st_mtime_ns)
            self.assertEqual(stat.S_IMODE(a.stat().st_mode), stat.S_IMODE(b.stat().st_mode))

    def test_retained_model(self):
        self.create(True)
        bp.verify(self.root, self.container, destination=self.out, only=["folder/two.blend"])
        self.assertFalse((self.out / "one.blend").exists())
        self.assertEqual((self.out / "folder/two.blend").read_bytes(), (self.root / "folder/two.blend").read_bytes())
        with self.assertRaises(ValueError):
            bp.verify(self.root / "absent", self.container)
        self.model.write_bytes(fixture(b"common", b"changed"))
        with self.assertRaisesRegex(ValueError, "Changed retained"):
            bp.verify(self.root, self.container)

    def test_existing_destinations(self):
        self.create()
        with self.assertRaises(FileExistsError):
            bp.pack(self.root, self.pairs, False, self.container)
        self.out.mkdir()
        with self.assertRaises(FileExistsError):
            bp.verify(self.root, self.container, destination=self.out)
        self.assertFalse(any(self.out.iterdir()))

    def test_bad_source_or_seek_table(self):
        source = self.root / "one.blend"
        with self.assertRaisesRegex(ValueError, "Wrong SHA"):
            bp.scan(source, "0" * 64, lambda *_: None)
        source.write_bytes(source.read_bytes()[:-1])
        with self.assertRaises(ValueError):
            bp.collect(self.root, self.pairs, False)

    def test_corrupt_pool_leaves_no_tree(self):
        self.create()
        path = self.container / "frames.bin"
        data = path.read_bytes()
        path.write_bytes(b"X" + data[1:])
        with self.assertRaisesRegex(ValueError, "Corrupt"):
            bp.verify(self.root, self.container, destination=self.out)
        self.assertFalse(self.out.exists())

    def test_bad_manifest(self):
        self.create()
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            bp.verify(self.root, self.container, "f" * 64)
        manifest = self.container / "manifest.json"
        manifest.write_bytes(manifest.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "checksum"):
            bp.verify(self.root, self.container)

    def test_reordered_frames(self):
        self.create()
        data, _ = bp.read_archive(self.container)
        data["files"][1]["frames"].reverse()
        encoded = bp.encode(data)
        (self.container / "manifest.json").write_bytes(encoded)
        (self.container / "manifest.sha256").write_text(sha(encoded) + "\n", encoding="ascii", newline="")
        with self.assertRaisesRegex(ValueError, "Reconstruction mismatch"):
            bp.verify(self.root, self.container, destination=self.out)
        self.assertFalse(self.out.exists())

    def test_names(self):
        for name in ("../x", "d/../x", "/absolute", "C:/x", "d\\x", "folder//x", "CON.blend"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                bp.relative(name)


if __name__ == "__main__":
    unittest.main()
