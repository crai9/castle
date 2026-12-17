"""Install and verify the two diagnostic cameras in an ignored copy only."""

import json
from pathlib import Path
import sys

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.rear.calibrate import BELL, TALL, OUT, SPEC, W, H, View  # noqa: E402

source = ROOT / "build/study/rear_campus/castle_study.blend"
if Path(bpy.data.filepath) != source:
    raise ValueError("Run against the saved study")
poses = json.loads((SPEC / "cameras.json").read_text())
scene = bpy.context.scene
original = {
    o.name: (np.array(o.matrix_world), o.data.lens)
    for o in scene.objects
    if o.type == "CAMERA"
}
scene.render.resolution_x = W
scene.render.resolution_y = H
scene.render.resolution_percentage = 100
group = bpy.data.collections.new("Rear • Pass 1")
scene.collection.children.link(group)
plate = bpy.data.images.load(str(ROOT / "reference/rear-winter.png"))
for key, pose in poses.items():
    name = "CAM_REAR_" + key
    view = View(**pose)
    cam = bpy.data.cameras.new(name)
    cam.sensor_fit = "HORIZONTAL"
    cam.sensor_width = 36
    cam.lens = pose["lens"]
    cam.clip_end = 2000
    bg = cam.background_images.new()
    bg.image = plate
    bg.display_depth = "FRONT"
    bg.alpha = 0.5
    cam.show_background_images = False
    obj = bpy.data.objects.new(name, cam)
    group.objects.link(obj)
    obj.matrix_world = Matrix(view.axes.T @ np.diag([1, -1, -1])).to_4x4()
    obj.location = pose["origin"]
scene.camera = bpy.data.objects["CAM_REAR_A"]
bpy.context.view_layer.update()
dest = OUT / "rear.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(dest), copy=True, compress=True)
bpy.ops.wm.open_mainfile(filepath=str(dest))
scene = bpy.context.scene
assert scene.camera.name == "CAM_REAR_A"
assert (scene.render.resolution_x, scene.render.resolution_y) == (W, H)
for name, (matrix, lens) in original.items():
    old = scene.objects[name]
    np.testing.assert_allclose(old.matrix_world, matrix, atol=1e-5)
    assert old.data.lens == lens
for key, pose in poses.items():
    cam = scene.objects["CAM_REAR_" + key]
    for point in [BELL, TALL, [7.2, 26, 142.14], [-17, 106, 93.49], [120, 20, 115]]:
        u, v, _ = world_to_camera_view(scene, cam, Vector(point))
        np.testing.assert_allclose(
            [u * W, (1 - v) * H], View(**pose).project(point), rtol=0, atol=0.01
        )
print("Reopened cameras passed", dest)
