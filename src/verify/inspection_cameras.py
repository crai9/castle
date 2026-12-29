"""Build and reopen a separate, linked-scene reference file via make reference-cameras."""

import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Quaternion, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from greybox.build_greybox import select_cycles_gpu
from src.refinement.render_worker import check_device
from src.verify.plate_camera import PlateCamera, inspection_views


def add_view(base, stem, spec, number):
    # Resolution belongs to the scene. Share the castle objects across the frames.
    scene = base.copy()
    # An ID copy has no persistent users even when assigned to the background window.
    scene.use_fake_user = True
    scene.name = f"{number:02}  {stem.replace('-', ' ').title()}"
    render = scene.render
    render.resolution_x, render.resolution_y = spec["resolution_px"]
    render.resolution_percentage = 100
    render.pixel_aspect_x = render.pixel_aspect_y = 1
    render.use_border = render.use_crop_to_border = False
    render.filepath = str(ROOT / "build/reference-cameras/renders" / stem)

    data = bpy.data.cameras.new(spec["id"])
    data.sensor_fit = "HORIZONTAL"
    data.sensor_width = spec["sensor_width_mm"]
    data.lens = spec["lens_mm"]
    # Horizontal fit uses frame width for both axes. Reference pixels increase downwards.
    dx, dy = spec.get("principal_offset_px", (0, 0))
    data.shift_x = -dx / render.resolution_x
    data.shift_y = dy / render.resolution_x
    data.clip_end = 32000
    camera = bpy.data.objects.new(spec["id"], data)
    scene.collection.objects.link(camera)
    camera.location = spec["location_xyz"]
    direction = Vector(spec["target_xyz"]) - camera.location
    roll = Quaternion((0, 0, 1), math.radians(spec["roll_deg"]))
    camera.rotation_mode = "QUATERNION"
    camera.rotation_quaternion = direction.to_track_quat("-Z", "Y") @ roll
    scene.camera = camera
    scene.view_layers[0].objects.active = camera

    image = bpy.data.images.load(str(ROOT / "reference" / f"{stem}.png"))
    image.pack()
    bg = data.background_images.new()
    bg.image = image
    bg.display_depth = "FRONT"
    bg.frame_method = "FIT"
    bg.alpha = 0.35
    data.show_background_images = True
    return scene.name


def verify_view(scene, stem, spec, objects):
    camera = scene.camera
    if camera.name != spec["id"] or set(scene.objects.keys()) != objects | {camera.name}:
        raise ValueError(f"Unexpected objects or camera in {scene.name}")
    bg = camera.data.background_images[0]
    if not camera.data.show_background_images or not bg.show_background_image or bg.display_depth != "FRONT":
        raise ValueError(f"Missing reference overlay in {scene.name}")
    image = bg.image
    render = scene.render
    width, height = spec["resolution_px"]
    if (tuple(image.size) != (width, height)
            or (render.resolution_x, render.resolution_y, render.resolution_percentage) != (width, height, 100)
            or hashlib.sha256(image.packed_file.data).hexdigest() != spec["sha256"]):
        raise ValueError(f"Frame or packed original changed in {scene.name}")

    # Compare Blender's native projection with the independent host-side ray calculation.
    bpy.context.window.scene = scene
    bpy.context.view_layer.update()
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            if space.camera != camera or not space.overlay.show_overlays:
                raise ValueError(f"Viewport did not follow {scene.name}")
    host = PlateCamera(stem)
    error = 0
    for point in ((0, 0), (width, 0), (width, height), (0, height), host.centre):
        world = Vector(host.origin + 100 * host.ray(point))
        x, y, z = world_to_camera_view(scene, camera, world)
        if z <= 0:
            raise ValueError(f"Point behind camera in {scene.name}")
        error = max(error, math.dist(point, (width * x, height * (1 - y))))
    if error > 0.01:
        raise ValueError(f"{scene.name} projection differs by {error:.4f} px")
    deps = bpy.context.evaluated_depsgraph_get()
    projection = camera.calc_matrix_camera(deps, x=width, y=height) @ camera.matrix_world.inverted()
    print(f"{scene.name}  {width} x {height}  maximum projection difference {error:.5f} px")
    return {"scene": scene.name, "camera": camera.name, "size": [width, height],
            "max_error_px": error, "matrix": [list(row) for row in projection]}


def main():
    base = bpy.context.scene
    base.render.engine = "CYCLES"
    select_cycles_gpu(base, require_gpu=True)
    check_device(base, "METAL")
    source = bpy.data.filepath
    original = base.name
    objects = set(base.objects.keys())
    views = inspection_views()
    names = {stem: add_view(base, stem, spec, i) for i, (stem, spec) in enumerate(views.items(), 1)}
    bpy.context.window.scene = bpy.data.scenes[next(iter(names.values()))]
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.use_local_camera = False
            space.clip_end = 32000
            space.shading.type = "SOLID"
            # Camera backgrounds need overlays. Keep scene guides out of the frame.
            overlay = space.overlay
            overlay.show_overlays = True
            overlay.show_floor = overlay.show_axis_x = overlay.show_axis_y = overlay.show_axis_z = False
            overlay.show_cursor = overlay.show_relationship_lines = overlay.show_outline_selected = False
            space.show_object_viewport_light = False
            space.region_3d.view_perspective = "CAMERA"
            space.region_3d.view_camera_zoom = 0
            space.region_3d.view_camera_offset = (0, 0)

    folder = ROOT / "build/reference-cameras"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "cameras.blend"
    version = 1
    while path.exists():
        version += 1
        path = folder / f"cameras-{version}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(path), copy=True, compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=True)
    if set(bpy.data.scenes[original].objects.keys()) != objects:
        raise ValueError("Source scene membership changed")
    report = {stem: verify_view(bpy.data.scenes[names[stem]], stem, spec, objects)
              for stem, spec in views.items()}
    path.with_suffix(".json").write_text(json.dumps({"source": source, "views": report}, indent=2) + "\n")
    print(f"Verified reference cameras in {path}")


if __name__ == "__main__":
    main()
