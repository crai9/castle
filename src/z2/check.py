"""Validate the public checkout and, when installed, the private Z2 inputs."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
LOCAL = {"model", "data"}


def check(require_local=False):
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    for name in filter(None, tracked):
        path = ROOT / name
        if name.split("/")[0] in LOCAL or b"\0" in path.read_bytes():
            raise ValueError(f"Unexpected private or binary file tracked: {name}")
        if path.suffix == ".py":
            compile(path.read_bytes(), name, "exec")
        elif path.suffix == ".json":
            json.loads(path.read_bytes())

    pins = json.loads((ROOT / "inputs.json").read_bytes())
    local = {k for k in pins if k.split("/")[0] in LOCAL}
    if not local or not set(pins).difference(local).issubset(tracked):
        raise ValueError("Missing private manifest entries or untracked public inputs")
    installed = require_local or any((ROOT / name).exists() for name in local)
    for name, expected in pins.items():
        if name in local and not installed:
            continue
        path = ROOT / name
        if not path.is_relative_to(ROOT) or path.resolve() != path or not path.is_file():
            raise ValueError(f"Missing or invalid input: {name}")
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        if digest.hexdigest() != expected:
            raise ValueError(f"Changed input: {name}")
    print(f"Checked source and {len(pins) - len(local)} public inputs.")
    print(f"Checked {len(local)} local inputs." if installed else "Local inputs absent. Source checks only.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-local", action="store_true")
    check(parser.parse_args().require_local)
