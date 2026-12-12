"""Rebuild a disposable layout and compare its geometry with the tracked Blender scene."""
# ruff: noqa: E402 -- Blender needs the project source on sys.path.

from pathlib import Path
import sys
import tempfile

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from greybox import build_greybox


def read_scene(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    meshes = {}
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        mesh = obj.data
        vertices = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
        mesh.vertices.foreach_get("co", vertices)
        indices = np.empty(len(mesh.loops), dtype=np.int32)
        mesh.loops.foreach_get("vertex_index", indices)
        meshes[obj.name] = {
            "transform": np.array(obj.matrix_world),
            "vertices": vertices,
            "indices": indices,
            "face sizes": np.array([p.loop_total for p in mesh.polygons]),
            "material slots": [slot.name for slot in obj.material_slots],
            "materials": np.array([p.material_index for p in mesh.polygons]),
        }
    return meshes


def main():
    if not bpy.app.background or not build_greybox.parse_cli_args().skip_renders:
        raise RuntimeError("Use make base-check to rebuild a temporary layout without rendering")
    base = build_greybox.BLEND_OUT_PATH
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as tmp:
        build_greybox.BLEND_OUT_PATH = Path(tmp) / base.name
        build_greybox.main()
        rebuilt = read_scene(build_greybox.BLEND_OUT_PATH)
        saved = read_scene(base)
    if saved.keys() != rebuilt.keys():
        raise ValueError(f"Layout object mismatch: {sorted(saved.keys() ^ rebuilt.keys())}")
    changed = [
        f"{name} ({field})"
        for name, fields in saved.items()
        for field, value in fields.items()
        if not np.array_equal(value, rebuilt[name][field])
    ]
    if changed:
        raise ValueError("Generators differ from the tracked layout: " + ", ".join(changed[:20]))
    print(f"PASS all {len(saved)} layout meshes match the generators")


if __name__ == "__main__":
    main()
