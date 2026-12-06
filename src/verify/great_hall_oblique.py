"""Two solid inspection views of the reopened Hall. Camera edits are in memory."""
from pathlib import Path
import sys

import bpy
from mathutils import Vector

out = Path(__file__).resolve().parents[2] / 'renders/phase1/great_hall'
scene = bpy.context.scene
for obj in scene.objects:
    if obj.type == 'MESH':
        obj.hide_render = obj.name != 'STR_GreatHall'
cam = scene.camera.copy()
cam.data = cam.data.copy()
scene.collection.objects.link(cam)
scene.camera = cam
scene.render.engine = 'BLENDER_WORKBENCH'
scene.display.shading.light = 'STUDIO'
scene.display.shading.color_type = 'SINGLE'
scene.display.shading.single_color = (.80,.80,.80)
scene.display.shading.studio_light = 'paint.sl'
scene.display.shading.show_cavity = True
scene.display.shading.cavity_type = 'WORLD'
scene.display.shading.show_shadows = True
scene.render.resolution_x, scene.render.resolution_y = 1000, 800
scene.render.resolution_percentage = 100
cam.data.type = 'ORTHO'
views = [
        ('ledge',(-75,-7,88),(-58.3,19.2,76.9),16),
        ('openings',(-73,-1,84),(-48.3,10,79.9),12)]
if '--hall-depth' in sys.argv:
    out = out.parent/'hall_section'
    views = [('westwork',(-75,-10,97),(-54.9,20.4,87.7),13.7)]
for name,eye,target,span in views:
    cam.location = eye
    cam.rotation_euler = (Vector(target)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale = span
    scene.render.filepath = str(out/f'oblique_{name}.png')
    bpy.ops.render.render(write_still=True)
