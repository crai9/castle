"""Local, immutable build receipts and reverse lookup of known asset consumers."""
import argparse
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
FORMAT = "castle-build-v1"
PHASES = {"prepare", "build", "stage", "solid", "cycles", "session"}
LINK = re.compile(r"""["']([^"'<>\n\r\x00]{1,512}?\.(?:blend|json|npz|npy|png|jpg|webp|html|pdf))(?:[?#][^"'\r\n]*)?["']""", re.I)


def name(root, path):
    """Keep local path information only in the host's ignored evidence folder."""
    path = Path(os.path.abspath(path))
    return str(path.relative_to(root)) if path.is_relative_to(root) else str(path)


def signature(path):
    st = path.stat()
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


def describe(root, paths):
    rows = {}
    for path in sorted({Path(p).absolute() for p in paths}):
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Missing or unsafe build file {path}")
        start = signature(path)
        with path.open("rb") as stream:
            sha = hashlib.file_digest(stream, "sha256").hexdigest()
        if start != signature(path):
            raise ValueError(f"Changed while recording {path}")
        rows[name(root, path)] = {"sha256": sha, "bytes": start[2]}
    return rows


def record(root, work, phase, inputs, outputs):
    """Publish complete content-addressed records. Do not replace even a corrupt receipt."""
    if phase not in PHASES or not inputs or not outputs:
        raise ValueError("Build receipt needs a known phase, inputs and outputs")
    folder = work / "provenance"
    if work.is_symlink() or folder.is_symlink():
        raise ValueError("Refusing symlinked receipt directory")
    folder.mkdir(exist_ok=True)
    data = {"format": FORMAT, "phase": phase,
            "inputs": describe(root, inputs), "outputs": describe(root, outputs)}
    if data["inputs"].keys() & data["outputs"].keys():
        raise ValueError("Input and output overlap")
    raw = (json.dumps(data, sort_keys=True, indent=2) + "\n").encode()
    target = folder / f"{phase}-{hashlib.sha256(raw).hexdigest()}.json"
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        partial = Path(tmp) / "receipt"
        partial.write_bytes(raw)
        partial.chmod(0o444)
        try:
            os.link(partial, target)
        except FileExistsError:
            if target.is_symlink() or not target.is_file() or target.read_bytes() != raw:
                raise ValueError(f"Conflicting build receipt {target}")
    return target


def read_receipt(path):
    raw = path.read_bytes()
    data = json.loads(raw)
    if (data["format"] != FORMAT or data["phase"] not in PHASES or
            path.stem != f"{data['phase']}-{hashlib.sha256(raw).hexdigest()}"):
        raise ValueError(f"Changed receipt {path}")
    return data


def verify(root, path):
    data = read_receipt(path)
    for section in ("inputs", "outputs"):
        for key, expected in data[section].items():
            target = root / key
            if not target.is_file() or describe(root, [target]).get(key) != expected:
                raise ValueError(f"Missing or changed {section} file {key} in {path}")


class Index:
    """Build once in memory. Never require a dependency to still exist."""
    def __init__(self, root):
        self.root = root.resolve()
        self.users = defaultdict(set)
        self.products = defaultdict(set)
        self.errors = []
        self.count = 0

    def edge(self, source, consumer, role, *, via=None):
        key = name(self.root, source)
        if key == name(self.root, consumer):
            return
        self.users[key].add((name(self.root, consumer), role))
        if via:
            self.products[key].add(name(self.root, via))

    def _add(self, path):
        home = path.parent
        if home.name == "provenance":
            data = read_receipt(path)
            for key in data["inputs"]:
                self.edge(self.root / key, path, data["phase"] + " input")
                self.products[key].update(data["outputs"])
            for key in data["outputs"]:
                self.edge(self.root / key, path, data["phase"] + " output")
            return
        if path.suffix == ".html":
            for url in set(LINK.findall(path.read_text(encoding="utf-8"))):
                if not url.startswith(("/", "#", "data:")) and "://" not in url and "\\" not in url:
                    self.edge(home / unquote(url), path, "viewer")
            return
        data = json.loads(path.read_bytes())
        if not isinstance(data, dict):
            return
        if path.name.endswith(".review.json"):
            for view in data["views"]:
                for frame in view["images"]:
                    self.edge(home / frame["path"], path, "viewer")
            for check in data.get("checks", []):
                self.edge(home / check, path, "viewer")
        elif path.name.startswith("job-") and home.name == "jobs":
            for value in [*data.get("scenes", {}).values(), *data.get("refs", {}).keys()]:
                self.edge(self.root / value, path, "queue " + data["state"])
            if "work" in data:
                self.edge(Path(data["work"]) / "bundle/job.json", path, "queue " + data["state"])
        elif path.name == "recipe.json":
            for key in ("source", "baseline", "frozen_source"):
                if data.get(key):
                    self.edge(self.root / data[key], path, "recipe " + key)
            for key in data.get("reference_sha256", {}):
                self.edge(self.root / key, path, "recipe photo")
            for stem in ("baseline", "candidate"):
                self.edge(home / (stem + ".blend"), path, "frozen pair")
        elif data.get("file", "").endswith(".blend") and "source" in data:
            rig = home / data["file"]
            self.edge(rig, path, "rig receipt")
            raw = data["source"]
            source = home / raw[2:] if raw.startswith("//") else home.parents[1] / raw
            self.edge(source, path, "rig model", via=rig)
            inputs = data.get("inputs", {})
            for image in inputs.get("images", {}).values():
                self.edge(home / image["file"].removeprefix("//"), path, "rig image", via=rig)
            if not inputs and home.name == "linked" and home.parents[1].name == "recon4":
                # The first R4 builder referenced the shared pose deck by view ID.
                base = home.parents[1]
                for deck in ("inputs/poses.json", "measure/closer.json", "measure/auxiliary-poses.json"):
                    spec = base / deck
                    if spec.is_file() and not spec.is_symlink():
                        for key, view in json.loads(spec.read_bytes()).items():
                            if key in data["views"] and view.get("with_background"):
                                self.edge(base / "inputs/ref" / view["source"], path, "rig image", via=rig)
            # The historical pack is evidence only. Opening the rig never needs it.
            for key in ("legacy", "receipt"):
                if inputs.get(key):
                    self.edge(home / inputs[key]["file"].removeprefix("//"), path, "provenance")
        elif path.name == "manifest.json" and "frames" in data and "files" in data:
            for row in data["files"]:
                self.edge(self.root / row["path"], path, "archived copy")
            for row in data.get("sources", []):
                self.edge(self.root / row["path"], path, "archive requires source")
        elif path.name in {"pins.json", "sources.json", "artifacts.json", "inputs.json"}:
            for key, value in data.items():
                if key.endswith((".blend", ".npz", ".json", ".png")):
                    base = self.root if key.startswith(("build/", "reference/")) else home.parent if home.name == "measure" else home
                    self.edge(base / key, path, "recorded input")
                if isinstance(value, dict) and isinstance(value.get("copy"), str):
                    self.edge(home / value["copy"], path, "frozen input")
                if isinstance(value, str) and value.endswith((".blend", ".npz", ".png")):
                    self.edge(self.root / value, path, "recorded input")

    def scan(self):
        for folder, dirs, files in os.walk(self.root / "build"):
            home = Path(folder)
            dirs[:] = [d for d in dirs if d not in {"__pycache__", ".venv", "maintenance", "investigations", "lib"}
                       and not (home / d).is_symlink()]
            for filename in files:
                path = home / filename
                if path.is_symlink() or not path.is_file():
                    continue
                if not (path.suffix == ".html" or path.suffix == ".json" and
                        (home.name in {"linked", "cameras", "reference-cameras", "jobs", "provenance"}
                         or filename in {"recipe.json", "sources.json", "pins.json", "inputs.json", "artifacts.json"}
                         or filename.endswith(".review.json")
                         or filename == "manifest.json" and "archives" in home.parts)):
                    continue
                try:
                    self._add(path)
                    self.count += 1
                except (ValueError, KeyError, OSError, TypeError, AttributeError) as exc:
                    self.errors.append(f"{path}: {exc}")
        return self

    def consumers(self, path):
        pending = [name(self.root, path)]
        visited = set()
        while pending:
            key = pending.pop()
            if key in visited:
                continue
            visited.add(key)
            for consumer, role in sorted(self.users.get(key, ())):
                yield key, role, consumer
            pending.extend(sorted(self.products.get(key, ()) - visited, reverse=True) if key in self.products else [])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--file", type=Path)
    action.add_argument("--index", type=Path)
    action.add_argument("--verify", type=Path)
    args = parser.parse_args()
    if args.verify:
        verify(ROOT, args.verify)
        print("All recorded inputs and outputs match", args.verify)
        return
    check = Index(ROOT).scan()
    print(f"Read {check.count} local records and viewers covering {len(check.users)} paths")
    if args.file:
        print("Present" if args.file.is_file() else "Missing", args.file)
        rows = list(check.consumers(args.file))
        for key, role, user in rows:
            print(f"{key} -> {role} -> {user}")
        if not rows:
            print("No known consumers. This does not authorise removal.")
    if check.errors:
        raise SystemExit("Incomplete inventory\n" + "\n".join(check.errors))
    if args.index:
        if args.index.parent.resolve() != ROOT / "build" or args.index.name != "consumers.json":
            parser.error("Use build/consumers.json for the derived cache")
        rows = {k: {"consumers": sorted(v), "products": sorted(check.products.get(k, ()))}
                for k, v in check.users.items()}
        with tempfile.TemporaryDirectory(dir=args.index.parent) as tmp:
            p = Path(tmp) / "consumers.json"
            p.write_text(json.dumps(rows, sort_keys=True, indent=1) + "\n")
            os.replace(p, args.index)
        print(args.index)


if __name__ == "__main__":
    main()
