"""Verify the source archive or install it additively into an explicit checkout."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys

HERE = Path(__file__).resolve().parent
DESTINATIONS = {"build/lake/recon3", "build/lake/recon4"}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def child(root, name):
    """Reject absolute paths, noncanonical names, traversal and symlink components."""
    rel = PurePosixPath(name)
    if (not rel.parts or rel.is_absolute() or str(rel) != name or ".." in rel.parts
            or "\\" in name or ":" in name):
        raise ValueError(f"Invalid archive path {name!r}")
    path = root
    for part in rel.parts:
        path = path / part
        if path.is_symlink():
            raise ValueError(f"Symlink on path to {name}")
        if path != root / rel and path.exists() and not path.is_dir():
            raise ValueError(f"Non-directory on path to {name}")
    return path


def manifest():
    data = load(HERE / "mapping.json")
    if data["format"] != 1:
        raise ValueError("Unsupported archive manifest")
    seen = set()
    for row in data["files"]:
        rel = PurePosixPath(row["target"])
        if (str(PurePosixPath(*rel.parts[:3])) not in DESTINATIONS
                or rel.suffix not in {".py", ".cpp", ".json", ".csv"}
                or str(rel).casefold() in seen):
            raise ValueError(f"Invalid or duplicate target {rel}")
        seen.add(str(rel).casefold())
        child(HERE, row["target"])
        source = child(HERE, row["source"])
        if not source.is_file() or digest(source) != row["sha256"]:
            raise ValueError(f"Source integrity failure for {row['source']}")
        text = source.read_text(encoding="utf-8")
        if rel.suffix == ".py":
            compile(text, str(rel), "exec")
        elif rel.suffix == ".json":
            json.loads(text)
    return data["files"]


def plan(root, rows):
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Choose an existing directory as the checkout root")
    root = root.resolve()
    pending, conflicts = [], []
    for row in rows:
        target = child(root, row["target"])
        if not target.exists():
            pending.append((row, target))
        elif not target.is_file() or digest(target) != row["sha256"]:
            conflicts.append(row["target"])
    if conflicts:
        raise ValueError("Refusing differing files. Use a fresh checkout.\n" + "\n".join(conflicts))
    return pending


def install(pending):
    for row, target in pending:
        target.parent.mkdir(parents=True, exist_ok=True)
        data = child(HERE, row["source"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != row["sha256"]:
            raise ValueError(f"Source changed for {row['source']}")
        with target.open("xb") as stream:
            stream.write(data)


def studio_host(upstream):
    """Preserve the frozen packet receipt while checking the current comparison writer."""
    pinned = {row["path"]: row for row in upstream}
    for row in load(HERE / "studio-host.json"):
        name = row["path"]
        if pinned.get(name, {}).get("sha256") != row.get("sha256_at_3c25ea7"):
            raise ValueError(f"Host revision disagrees with the original source pin for {name}")
        pinned[name] = row
    return list(pinned.values())


def requirements(root, group, hash_files):
    groups = load(HERE / "requirements.json")
    missing = 0
    files = studio_host(groups["upstream"]) if group == "studio" else groups[group]
    for item in files:
        target = child(root, item["path"])
        if not target.is_file():
            status = "missing"
        elif hash_files and item.get("sha256") and digest(target) != item["sha256"]:
            status = "changed"
        else:
            status = "verified" if hash_files and item.get("sha256") else "present"
        print(status, item["path"])
        missing += status in ("missing", "changed")
    return missing


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("verify", "plan", "install", "needs"))
    parser.add_argument("root", type=Path, nargs="?")
    parser.add_argument("--group", choices=("packet", "cameras", "historical", "upstream", "studio"), default="packet")
    parser.add_argument("--hash", action="store_true", help="Read full local inputs when hashes are recorded")
    options = parser.parse_args(args)
    if options.mode != "verify" and options.root is None:
        parser.error("Pass the destination checkout root explicitly")
    rows = manifest()
    if options.mode == "verify":
        print(f"Verified payloads for {len(rows)} targets")
        return 0
    if options.mode == "needs":
        return int(bool(requirements(options.root.resolve(), options.group, options.hash)))
    todo = plan(options.root, rows)
    if options.mode == "plan":
        for row, _ in todo:
            print("create", row["target"])
    else:
        install(todo)
        if plan(options.root, rows):
            raise ValueError("Installation did not complete")
    print(f"{len(todo)} new, {len(rows) - len(todo)} identical")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyError, OSError, ValueError, SyntaxError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
