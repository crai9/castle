"""Remove recognised scratch outputs while keeping saved reviews and user files."""

from pathlib import Path
import re

STUDY = Path(__file__).resolve().parents[2] / "build/study"
LAYERS = "hall court range skyline ascent foliage ground".split()


def clean(root):
    if root.is_symlink() or root.parent.is_symlink():
        raise ValueError("Refusing to clean through a symlink")
    outputs = {
        "draft": r"castle_study\.blend|checks\.json",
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
                path.unlink()


if __name__ == "__main__":
    clean(STUDY)
