"""Neutral off-axis oblique inspection views for Formal Gardens & NW Connecting Wing."""
import sys
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
out = ROOT / 'renders/phase1/garden_pass'
out.mkdir(parents=True, exist_ok=True)

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
stage = args[0] if args else 'after'

scene = bpy.context.scene
keep = {'STR_FormalGardens', 'STR_NWConnectingWing', 'STR_HollowRoundTurret',
        'STR_GreatHall', 'TER_MainCliffCampus', 'TER_GardenTrees'}
for obj in scene.objects:
    if obj.type == 'MESH':
        obj.hide_render = not (obj.name in keep or obj.name.startswith('STR_FormalGardens') or obj.name.startswith('STR_NWConnectingWing'))

cam = scene.camera.copy()
cam.data = cam.data.copy()
scene.collection.objects.link(cam)
scene.camera = cam
scene.render.engine = 'BLENDER_WORKBENCH'
scene.display.shading.light = 'STUDIO'
scene.display.shading.color_type = 'MATERIAL'
scene.display.shading.studio_light = 'paint.sl'
scene.display.shading.show_cavity = True
scene.display.shading.cavity_type = 'WORLD'
scene.display.shading.show_shadows = True
scene.render.resolution_x, scene.render.resolution_y = 1200, 900
scene.render.resolution_percentage = 100
cam.data.type = 'ORTHO'

# Neutral off-axis oblique from WNW looking ESE across terraces, stairs, hedge, and relocated wing
views = [
    ('oblique', (-95.0, 22.0, 108.0), (-42.0, 62.0, 66.0), 68.0),
]
for name, eye, target, span in views:
    cam.location = eye
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.ortho_scale = span
    scene.render.filepath = str(out / f'{name}_{stage}.png')
    bpy.ops.render.render(write_still=True)
