"""Pack exact, independent Blender Zstandard frames. No Blender or codec needed."""

import argparse
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import struct

MAGIC = 0x8F92EAB1
FORMAT = "blend-seek-v1"
LIMIT = 32 << 20
FINAL = {f"{m}-{v}.blend" for m in ("Z", "Z2") for v in ("candidate", "layout")}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def relative(name):
    """Reject ambiguous paths on both Unix and Windows, including traversal and device paths."""
    parts = name.split("/")
    require(all(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_. -]*", p) and not p.endswith((" ", "."))
                and p.split(".")[0].upper() not in {"CON", "PRN", "NUL", "AUX", *["COM" + str(i) for i in range(10)],
                                                    *["LPT" + str(i) for i in range(10)]} for p in parts),
            f"Unsafe relative path {name!r}")
    return PurePosixPath(name)


def existing(root, name):
    p = root / relative(name)
    require(p.resolve() == p and p.is_file(), f"Expected a regular file at {name}")
    return p


def cameras(root, count, include_models=True):
    """Read recorded camera and source hashes. Store only paths relative to the checkout."""
    pairs = {}
    for r in ("recon3", "recon4"):
        base = root / "build/lake" / r
        folder = base / "review/cameras"
        for p in sorted(folder.glob("*.json")):
            if not re.fullmatch(r"[A-Za-z0-9]+-(candidate|layout)(-2|-3)?", p.stem):
                continue
            name = p.with_suffix(".blend").name
            if count == 49 and r == "recon4" and name in FINAL:
                continue
            receipt = json.loads(existing(root, p.relative_to(root).as_posix()).read_bytes())
            require(receipt["file"] == name, f"Receipt mismatch for {name}")
            model = None
            if include_models:
                model = (base / receipt["source"]).relative_to(root).as_posix()
                relative(model)
            target = (folder / name).relative_to(root).as_posix()
            pairs[target] = receipt["sha256"], model, receipt.get("source_sha256")
    require(len(pairs) == count, f"Expected {count} camera receipts, found {len(pairs)}")
    return pairs


def table(rows):
    entries = b"".join(struct.pack("<II", size, raw) for size, raw in rows)
    count = len(entries) // 8
    return (struct.pack("<II", 0x184D2A5E, len(entries) + 9) + entries +
            struct.pack("<IBI", count, 0, MAGIC))


def scan(path, expected, consume):
    """Check the seek index, every compressed frame boundary and the full original digest."""
    before = path.stat()
    require(stat.S_IMODE(before.st_mode) <= 0o777, "Special file permissions unsupported")
    with path.open("rb") as f:
        f.seek(-9, 2)
        n, flag, magic = struct.unpack("<IBI", f.read(9))
        require(magic == MAGIC and flag == 0 and 0 < n < 1000000, f"Unsupported seek table in {path.name}")
        nbytes = 17 + 8 * n
        f.seek(-nbytes, 2)
        tail = f.read(nbytes)
        rows = list(struct.iter_unpack("<II", tail[8:-9]))
        require(table(rows) == tail and sum(s for s, _ in rows) + nbytes == before.st_size,
                f"Invalid seek table in {path.name}")
        f.seek(0)
        digest = hashlib.sha256()
        for size, raw in rows:
            require(4 <= size <= LIMIT and 0 < raw <= LIMIT, "Unsupported frame size")
            offset = f.tell()
            data = f.read(size)
            require(len(data) == size and data.startswith(b"\x28\xb5\x2f\xfd"), "Bad Zstandard frame")
            digest.update(data)
            consume(hashlib.sha256(data).hexdigest(), data, raw, offset)
        digest.update(tail)
        require(f.read(nbytes) == tail and not f.read(1), "File changed during scan")
    after = path.stat()
    require(before.st_mtime_ns == after.st_mtime_ns and before.st_ctime_ns == after.st_ctime_ns
            and before.st_ino == after.st_ino and before.st_size == after.st_size, "Input changed during scan")
    require(digest.hexdigest() == expected, f"Wrong SHA-256 for {path.name}")
    return dict(size=before.st_size, mode=stat.S_IMODE(before.st_mode),
                mtime_ns=before.st_mtime_ns, sha256=expected)


def collect(root, pairs, external=False, output=None):
    """Plan or write a single pool of unique compressed frames, indexed by SHA-256."""
    base, metadata = {}, {}
    if external:
        for _, name, sha in pairs.values():
            if name in metadata:
                require(sha == metadata[name]["sha256"], "Conflicting source receipts")
                continue
            def remember(digest, data, raw, offset):
                base.setdefault(digest, (name, offset))
            metadata[name] = scan(existing(root, name), sha, remember)

    frames, files, sources = [], [], []
    by_hash, source_ids = {}, {}
    length = 0
    for name, (sha, _, _) in pairs.items():
        stream = []

        def include(digest, data, raw, offset):
            nonlocal length
            if digest not in by_hash:
                if digest in base:
                    source, offset = base[digest]
                    if source not in source_ids:
                        source_ids[source] = len(sources)
                        sources.append(dict(path=source, **metadata[source]))
                    index = source_ids[source]
                else:
                    index, offset = -1, length
                    if output is not None:
                        output.write(data)
                    length += len(data)
                by_hash[digest] = len(frames)
                frames.append([digest, len(data), raw, index, offset])
            n = by_hash[digest]
            require(frames[n][1:3] == [len(data), raw], "Inconsistent frame sizes")
            stream.append(n)

        info = scan(existing(root, name), sha, include)
        files.append(dict(path=name, **info, frames=stream))
    return dict(format=FORMAT, frames=frames, files=files, sources=sources)


def encode(manifest):
    return (json.dumps(manifest, separators=(",", ":")) + "\n").encode()


def describe(manifest, encoded):
    frames = manifest["frames"]
    files = manifest["files"]
    local = [size for _, size, _, index, _ in frames if index == -1]
    return dict(files=len(files), original_bytes=sum(f["size"] for f in files),
                frame_references=sum(len(f["frames"]) for f in files), unique_frames=len(frames),
                stored_frames=len(local), retained_models=len(manifest["sources"]),
                pool_bytes=sum(local), total_archive_bytes=sum(local) + len(encoded) + 65,
                manifest_sha256=hashlib.sha256(encoded).hexdigest())


def sync(stream):
    stream.flush()
    os.fsync(stream.fileno())


def write_new(path, data):
    with path.open("xb") as stream:
        stream.write(data)
        sync(stream)


def pack(root, pairs, external, folder):
    """The checksum is written last. Interrupted runs leave an incomplete directory."""
    folder.mkdir(mode=0o700)
    with (folder / "frames.bin").open("xb") as output:
        data = collect(root, pairs, external, output)
        sync(output)
    encoded = encode(data)
    report = describe(data, encoded)
    write_new(folder / "manifest.json", encoded)
    write_new(folder / "manifest.sha256", (report["manifest_sha256"] + "\n").encode())
    return report


def read_archive(folder, expected=None):
    p = existing(folder, "manifest.json")
    require(p.stat().st_size <= 64 << 20, "Manifest too large")
    data = p.read_bytes()
    stamp = existing(folder, "manifest.sha256")
    require(stamp.stat().st_size == 65, "Invalid checksum size")
    checksum = hashlib.sha256(data).hexdigest()
    require(stamp.read_bytes() == (checksum + "\n").encode(), "Manifest checksum mismatch")
    require(expected is None or checksum == expected, "Unexpected manifest fingerprint")
    record = json.loads(data)
    require(record["format"] == FORMAT and record["files"] and record["frames"], "Wrong or empty archive")
    names = set()
    for obj in record["files"] + record["sources"]:
        name = relative(obj["path"])
        require(name.suffix == ".blend" and str(name).casefold() not in names, "Unsafe or duplicate file name")
        names.add(str(name).casefold())
        require(type(obj["mode"]) is int and 0 <= obj["mode"] <= 0o777 and
                type(obj["mtime_ns"]) is int and re.fullmatch(r"[a-f0-9]{64}", obj["sha256"]),
                "Bad file metadata")
    end = 0
    for digest, size, raw, index, offset in record["frames"]:
        require(re.fullmatch(r"[a-f0-9]{64}", digest) and type(index) is int and
                -1 <= index < len(record["sources"]) and 4 <= size <= LIMIT and 0 < raw <= LIMIT and
                type(offset) is int and offset >= 0, "Bad frame record")
        if index == -1:
            require(offset == end, "Noncontiguous frame pool")
            end += size
        else:
            require(offset + size <= record["sources"][index]["size"], "Source range outside file")
    require(existing(folder, "frames.bin").stat().st_size == end, "Frame pool size mismatch")
    return record, describe(record, data)


def open_inputs(stack, root, folder, sources):
    streams = []
    for item in sources:
        p = existing(root, item["path"])
        f = stack.enter_context(p.open("rb"))
        require(p.stat().st_size == item["size"] and
                hashlib.file_digest(f, "sha256").hexdigest() == item["sha256"],
                f"Changed retained model {item['path']}")
        streams.append(f)
    streams.append(stack.enter_context(existing(folder, "frames.bin").open("rb")))
    return streams  # The private pool has index -1.


def replay(info, frames, inputs, checked, output=None):
    digest = hashlib.sha256()
    rows = []
    for n in info["frames"]:
        require(type(n) is int and 0 <= n < len(frames), "Unknown frame reference")
        sha, size, raw, index, offset = frames[n]
        stream = inputs[index]
        stream.seek(offset)
        buf = stream.read(size)
        if n not in checked:
            require(len(buf) == size and hashlib.sha256(buf).hexdigest() == sha, f"Corrupt frame {n}")
            checked.add(n)
        digest.update(buf)
        if output is not None:
            output.write(buf)
        rows.append((size, raw))
    tail = table(rows)
    digest.update(tail)
    require(sum(s for s, _ in rows) + len(tail) == info["size"] and
            digest.hexdigest() == info["sha256"], f"Reconstruction mismatch for {info['path']}")
    if output is not None:
        output.write(tail)
        sync(output)
        output.seek(0)
        require(hashlib.file_digest(output, "sha256").hexdigest() == info["sha256"], "Restored file differs")


def verify(root, folder, expected=None, destination=None, only=None):
    """Verify every model, frame and reconstructed file before creating a restore tree."""
    if destination is not None and (destination.exists() or destination.is_symlink()):
        raise FileExistsError("Choose a new restore directory")
    manifest, report = read_archive(folder, expected)
    objects, frames = manifest["files"], manifest["frames"]
    selected = [f for f in objects if not only or f["path"] in only]
    require(not only or len(selected) == len(set(only)), "Requested file is absent from manifest")
    with ExitStack() as stack:
        inputs = open_inputs(stack, root, folder, manifest["sources"])
        checked = set()
        for info in objects:
            replay(info, frames, inputs, checked)
        require(len(checked) == len(frames), "Unused archive frames")
        if destination is not None:
            destination.mkdir(mode=0o700)
            destination = destination.resolve()
            for info in selected:
                path = destination / info["path"]
                path.parent.mkdir(parents=True, exist_ok=True)
                require(path.parent.resolve() == path.parent, "Symlink in restore tree")
                with path.open("x+b") as output:
                    replay(info, frames, inputs, checked, output)
                stamp = info["mtime_ns"]
                os.utime(path, ns=(stamp, stamp))
                path.chmod(info["mode"])
                restored = path.stat()
                require(stat.S_IMODE(restored.st_mode) == info["mode"] and restored.st_mtime_ns == stamp,
                        f"File contents verified, filesystem did not preserve exact metadata for {info['path']}")
            report["restored_files"] = len(selected)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Checkout or retained model root")
    actions = parser.add_subparsers(dest="action", required=True)
    for name in ("measure", "pack", "verify", "restore"):
        command = actions.add_parser(name)
        if name != "measure":
            command.add_argument("archive", type=Path)
        if name in ("measure", "pack"):
            command.add_argument("--count", type=int, choices=(49, 53), required=True,
                                 help="49 keeps Z and Z2 camera pairs separate")
            command.add_argument("--use-models", action="store_true",
                                 help="Require the retained model files for verification and restore")
        else:
            command.add_argument("--expect", help="Previously saved manifest SHA-256")
        if name == "restore":
            command.add_argument("destination", type=Path, help="A directory which must not already exist")
            command.add_argument("--only", action="append", help="Manifest-relative file name, repeatable")
    args = parser.parse_args()
    root = args.root.resolve()
    if args.action in ("measure", "pack"):
        pairs = cameras(root, args.count, args.use_models)
        if args.action == "measure":
            data = collect(root, pairs, args.use_models)
            report = describe(data, encode(data))
        else:
            report = pack(root, pairs, args.use_models, args.archive.absolute())
    else:
        dest = args.destination.absolute() if args.action == "restore" else None
        report = verify(root, args.archive.resolve(), args.expect, dest, getattr(args, "only", None))
    print(json.dumps(dict(action=args.action, **report), indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, struct.error) as exc:
        raise SystemExit(f"Archive operation stopped. {exc}") from None
