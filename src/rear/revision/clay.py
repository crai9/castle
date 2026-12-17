"""Matched, texture-free lighting study. Never saves the in-memory overrides."""

import sys
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from greybox.build_greybox import configure_render_engine  # noqa: E402

scene = bpy.context.scene
assert scene["pass5_variant"] in ("refined", "revision")
configure_render_engine(scene, "CYCLES", 10)
scene.camera = scene.objects["CAM_REAR_A"]
scene.render.resolution_percentage = 50
scene.render.film_transparent = False
scene.view_settings.exposure = -0.47
scene.view_settings.look = "AgX - Medium High Contrast"
scene.cycles.seed = 241
scene.cycles.max_bounces = 3
scene.cycles.diffuse_bounces = 2
scene.render.use_compositing = False
scene.world = bpy.data.worlds.new("Clay sky")
scene.world.color = (0.73, 0.82, 0.96)
sky = scene.world.node_tree
if sky:
    sky.nodes.get("Background").inputs[0].default_value = (0.73, 0.82, 0.96, 1)


def clay(name, rgb):
    mat = bpy.data.materials.new("Clay " + name)
    mat.diffuse_color = (*rgb, 1)
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Roughness"].default_value = 0.92
    return mat


stone = clay("wall", (0.49, 0.445, 0.384))
cap = clay("trim", (0.615, 0.57, 0.5))
dark = clay("recess", (0.045, 0.053, 0.068))
slate = clay("roof", (0.142, 0.174, 0.21))
earth = clay("slope", (0.277, 0.319, 0.309))
crag = clay("crag", (0.223, 0.25, 0.255))
old = clay("campus", (0.355, 0.39, 0.42))
for ob in list(scene.objects):
    if ob.type == "LIGHT" or ob.name.startswith(
        (
            "FOL_",
            "STUDY_Foliage_",
            "STUDY_Ground_ValleyCanopy",
            "STUDY_ValleyAir",
            "STUDY_Slate_",
            "STUDY_Ascent_FOL_",
        )
    ):
        ob.hide_render = True
    if ob.type != "MESH" or ob.hide_render:
        continue
    if not ob.data.materials:
        ob.data.materials.append(old)
    for slot in ob.material_slots:
        name = slot.name.lower()
        if ob.name.startswith(("P3_Rock", "TER_", "P4_ApproachRockBench", "P5_Rock")):
            mat = crag if "crag" in name or "Crag" in ob.name else earth
        elif ob.name.startswith(("P3_", "P4_", "P5_")):
            mat = (
                dark
                if "dark" in name
                else slate
                if "slate" in name
                else cap
                if "trim" in name
                else stone
            )
        else:
            mat = (
                slate
                if "slate" in name or "roof" in name or ob.name.startswith("P2Ctx")
                else old
            )
        slot.link = "OBJECT"
        slot.material = mat

light = bpy.data.lights.new("Study daylight", "SUN")
light.energy = 3.35
light.angle = 0.095
light.color = (1.0, 0.925, 0.826)
sun = bpy.data.objects.new("Study daylight", light)
scene.collection.objects.link(sun)
sun.rotation_euler = Vector((-1.0, 0.18, -0.85)).to_track_quat("-Z", "Y").to_euler()
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.filepath = str(Path(bpy.data.filepath).parent / "clay.png")
bpy.ops.render.render(write_still=True)

if scene["pass5_variant"] == "revision":
    # Keep A fixed. Only render the enhanced crop at full plate resolution.
    scene.render.resolution_percentage = 100
    scene.render.use_border = scene.render.use_crop_to_border = True
    scene.render.border_min_x = 3666 / 6356
    scene.render.border_max_x = 5925 / 6356
    scene.render.border_min_y = 1 - 1998 / 3256
    scene.render.border_max_y = 1
    scene.render.filepath = str(Path(bpy.data.filepath).parent / "lantern.png")
    bpy.ops.render.render(write_still=True)
