"""Render the open scene and export evaluated triangles for native-pixel visibility tests."""
import json
import sys
from pathlib import Path
import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from greybox import build_greybox as build

args = sys.argv[sys.argv.index('--') + 1:]
stage = args[0]
out = ROOT / 'renders/phase1/comparison' / stage
cache = ROOT / 'build' / ('comparison_' + stage)
if len(args) > 1:
    out = cache = Path(args[1])
out.mkdir(parents=True, exist_ok=True)
cache.mkdir(exist_ok=True)
scene = bpy.context.scene
spec = json.loads(build.SPEC_PATH.read_text())
rig = dict(sun_obj=bpy.data.objects['SUN_Key'], fill_obj=bpy.data.objects['SUN_SoftFill'])
deps = bpy.context.evaluated_depsgraph_get()
from greybox.plate_visibility import evaluated_triangles
np.savez(cache / 'scene.npz', **evaluated_triangles(scene,deps))
poses = {}
for cam in spec['reference_cameras']:
    side = cam['id'].split('_')[-1].lower()
    w,h = (4280,2148) if side == 'above' else (1683,935)
    c = scene.objects[cam['id']]
    if stage == "calibrated":
        c.location = cam["location_xyz"]
        build.aim_object_at(c, cam["location_xyz"], cam["target_xyz"])
        c.data.lens = cam["lens_mm"]
        bpy.context.view_layer.update()
    scene.camera = c
    build.apply_lighting_preset(scene,cam['lighting_preset'],spec,rig)
    scene.render.resolution_x,scene.render.resolution_y = w,h
    scene.render.resolution_percentage = 100
    mat = c.calc_matrix_camera(deps,x=w,y=h) @ c.matrix_world.inverted()
    poses[side] = dict(world=list(map(list,c.matrix_world)), view_projection=list(map(list,mat)),
                       resolution=[w,h], lens=c.data.lens)
    (cache / (side+'.json')).write_text(json.dumps(list(map(list,mat))))
    scene.eevee.taa_render_samples = 4
    scene.render.filepath = str(out / (side+'.png'))
    bpy.ops.render.render(write_still=True)

(cache / 'cameras.json').write_text(json.dumps(poses, indent=2))
