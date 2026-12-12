"""Render player-height (1.65m eye) transition checks and plan/oblique views for Formal Garden v2."""

from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
out = ROOT / "build/qa/garden"
out.mkdir(parents=True, exist_ok=True)

scene = bpy.context.scene
cam = scene.camera.copy()
cam.data = cam.data.copy()
scene.collection.objects.link(cam)
scene.camera = cam
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 8
scene.render.resolution_x, scene.render.resolution_y = 1280, 720
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

# 1. Player-height (1.65m) view approaching & looking through the hedge entrance into the upper garden
# 2. Player-height view from the lower landing looking up at the retaining stair & left-edge curved arch
# 3. Player-height view from the mid promenade looking down the retaining stair to the lower landing
views = [
    ("eye_hedge_entrance", "PERSP", 28.0, (-40.2, 52.8, 65.1 + 1.65), (-40.2, 66.5, 65.4 + 1.55)),
    ("eye_lower_landing", "PERSP", 26.0, (-56.2, 54.0, 63.6 + 1.65), (-50.5, 53.5, 64.8)),
    ("eye_top_of_stair", "PERSP", 26.0, (-48.0, 52.1, 65.1 + 1.65), (-54.8, 56.5, 64.2)),
    ("plan_upper_beds", "ORTHO", 44.0, (-41.5, 67.5, 115.0), (-41.5, 67.5, 65.4)),
]

for name, ctype, val, eye, target in views:
    cam.data.type = ctype
    if ctype == "PERSP":
        cam.data.lens = val
    else:
        cam.data.ortho_scale = val
    cam.location = eye
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(out / f"{name}.png")
    bpy.ops.render.render(write_still=True)
print("Saved eye-level and plan views to", out)
