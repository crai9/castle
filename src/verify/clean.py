"""Preview disposable grids and previews. Keep every scene and its draft checks."""

import argparse
import hashlib
import json
from pathlib import Path
import re
from src import receipts

STUDY = Path(__file__).resolve().parents[2] / "build/study"
LAYERS = "hall court range skyline ascent foliage ground".split()


def scratch(root):
    if root.is_symlink() or root.parent.is_symlink():
        raise ValueError("Refusing to clean through a symlink")
    outputs = {
        "references": rf"({'|'.join(LAYERS)}|report)\.json",
        "preview_rear": r"(upper|middle|dimensions|parts|roots|planting)\.json|test_\w+\.png",
        **{f"preview_{layer}": r"(above|below)\.png|blender\.log" for layer in LAYERS},
    }
    if not (root / "references").is_symlink():
        outputs["references/grids"] = r"[a-f0-9]{16}\.jpg"
    for name, pattern in outputs.items():
        folder = root / name
        if not folder.is_dir() or folder.is_symlink():
            continue
        for path in folder.iterdir():
            if (
                re.fullmatch(pattern, path.name)
                and path.is_file()
                and not path.is_symlink()
            ):
                yield path


def clean(root, apply=None):
    paths = sorted(scratch(root))
    snapshots = {p: receipts.signature(p) for p in paths}
    inventory = receipts.describe(root, paths)
    token = hashlib.sha256(json.dumps(inventory, sort_keys=True).encode()).hexdigest()[:24]
    for path in paths:
        print(f"{snapshots[path][2]:,} bytes  {path}")
    print(f"{len(paths)} scratch files, {sum(row['bytes'] for row in inventory.values()):,} logical bytes")
    if apply is None:
        print("Dry run. All files kept.")
        if paths:
            print(f"Plan ID {token}")
        return token
    if not paths or apply != token:
        raise ValueError("Changed or empty plan. Review make clean again.")
    if paths != sorted(scratch(root)) or any(receipts.signature(p) != snapshots[p] for p in paths):
        raise ValueError("Files changed during review")
    for path in paths:
        path.unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply")
    clean(STUDY, parser.parse_args().apply)
