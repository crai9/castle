"""Compile platform-sensitive local coordinates and UVs from a fresh Q replay."""
from pathlib import Path
import sys

# ruff: noqa: E402
# Blender needs the project path before importing local modules.
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.z2.reference import REVISION, replay
from src.incremental.store import Study, STEMS, require


def main():
    db = Study()
    row = db.manifest("Z2")
    require(row["sha256"] == REVISION, "Wrong Z2")
    replay.gpu()
    for stem in STEMS:
        scene = replay.open_file(db.control(stem, "blend"))
        replay.apply(db, scene, row, stem)
        arrays = {}
        for name, op in row["models"][stem]["write"].items():
            obj = scene.objects[name]
            mesh = obj.data
            if op["op"] == "put" and not np.array_equal(obj.matrix_world, np.eye(4)):
                arrays["co:" + name] = replay.fetch(mesh.vertices, "co", 3, "f")
            if stem == "candidate" and op["op"] != "instance" and "Study_Metres" in mesh.uv_layers:
                arrays["uv:" + name] = replay.fetch(mesh.uv_layers["Study_Metres"].data, "uv", 2, "f")
        with (ROOT / "build/z2-portable" / (stem + ".npz")).open("xb") as f:
            np.savez_compressed(f, **arrays)
        print(stem, len(arrays), flush=True)


if __name__ == "__main__":
    main()
