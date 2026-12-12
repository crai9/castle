"""Blender regression. Delete the cap in memory, save a disposable copy and reopen."""

# ruff: noqa: E402 -- Bootstrap packages inside Blender.
import json
import sys
from pathlib import Path
import bmesh
import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "src/verify")]
from greybox.plate_visibility import evaluated_triangles
from mesh_features import bay_cap, HALL


def geometry():
    return evaluated_triangles(bpy.context.scene, bpy.context.evaluated_depsgraph_get())


target = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
if target == Path(bpy.data.filepath).resolve() or target.name != "without_cap.blend":
    raise ValueError("Expected a separate without_cap.blend")
assert bay_cap(geometry()) is not None, "Positive control failed"
hall = bpy.data.objects[HALL]
bm = bmesh.new()
bm.from_mesh(hall.data)
bay = next(
    s
    for z in json.loads((ROOT / "specs/masterplan.json").read_text())["zones"]
    for s in z["structures"]
    if s["id"] == HALL
)["architectural_features"]["west_bay"]
# Independent deletion by slate material and the authored cap levels.
cap_verts = {
    v
    for face in bm.faces
    if "Roof_Slate" in hall.data.materials[face.material_index].name
    and all(
        min(abs(v.co.z - bay[key]) for key in ("cap_eave_z", "cap_ridge_z")) < 0.001
        for v in face.verts
    )
    for v in face.verts
}
assert len(cap_verts) == 8, f"Expected eight slate roof vertices, found {len(cap_verts)}"
bmesh.ops.delete(bm, geom=list(cap_verts), context="VERTS")
bm.to_mesh(hall.data)
bm.free()
target.parent.mkdir(parents=True, exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(target))
bpy.ops.wm.open_mainfile(filepath=str(target))
negative = geometry()
assert bay_cap(negative) is None, "A residual Hall edge passed for the deleted cap"
print("Reopened disposable scene: bay_cap_corner absent")
