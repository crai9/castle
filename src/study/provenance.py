"""Fingerprint inputs shared by Blender, the review publisher and offline CI."""

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def digest(path):
    with (ROOT / path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def group(paths):
    # Include relative names so a rename or a missing source is observable.
    h = hashlib.sha256()
    for path in sorted(paths):
        h.update(f"{path}\0{digest(path)}\n".encode())
    return h.hexdigest()


def model(layers):
    modules = {"build", "surfaces", "roofing", "masonry", *layers}
    if {"ascent", "court"}.intersection(modules):
        modules.add("hall")  # Shared lantern glass.
    if "ground" in modules:
        modules.add("foliage")
    return group(
        [
            "src/greybox/build_greybox.py",
            "src/greybox/campus_massing.py",
            "src/greybox/promoted_layout.py",
            "src/greybox/terrain_and_ascent.py",
            *(f"src/study/{name}.py" for name in modules),
        ]
    )


def verification():
    return group(
        [
            "src/study/check.py",
            "src/study/portal.py",
            "src/verify/audit_phase1.py",
            "src/greybox/plate_visibility.py",
            "src/verify/visible_faces.c",
            "specs/phase1/below_trees.json",
            "reference/above.png",
            "reference/below.png",
            *(
                p.relative_to(ROOT).as_posix()
                for p in (ROOT / "renders/phase1").glob("*.png")
            ),
        ]
    )
