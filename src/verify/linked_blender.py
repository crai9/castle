"""Blender implementation for linked_cameras.py. No rendering or writes to the inputs."""

import hashlib
import json
import math
import os
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector
import numpy as np

from linked_cameras import FORMAT, fingerprint, matrix_check, require, resolve, sha, verify_asset
from greybox.build_greybox import select_cycles_gpu
from src.refinement.render_worker import check_device
from src.verify.plate_camera import inspection_quaternion


def gpu():
    require(os.environ.get("WORKERS") == "1", "Run one queued Blender instance with WORKERS=1")
    backend = "OPTIX" if sys.platform == "win32" else "METAL"
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    select_cycles_gpu(scene, require_gpu=True)
    return check_device(scene, backend)


def open_file(path):
    require("FINISHED" in bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=True), f"Cannot open {path}")
    gpu()
    bpy.context.view_layer.update()
    return bpy.context.scene


def id_name(block):
    return block.name if block else None


def transform(obj):
    mode = obj.rotation_mode
    rotation = (obj.rotation_quaternion if mode == "QUATERNION" else
                obj.rotation_axis_angle if mode == "AXIS_ANGLE" else obj.rotation_euler)
    return [list(obj.location), mode, list(rotation), list(obj.scale)]


def fields(obj, names):
    return {name: getattr(obj, name) for name in names.split()}


def camera_properties(cam):
    data = cam.data
    return dict(name=cam.name, data=data.name, transform=transform(cam),
                hidden=[cam.hide_viewport, cam.hide_render], parent=id_name(cam.parent),
                optics=fields(data, "type sensor_fit sensor_width sensor_height lens shift_x shift_y clip_start "
                                    "clip_end display_size passepartout_alpha show_passepartout show_background_images"))


def hierarchy(group):
    return [sorted(group.objects.keys()), {child.name: hierarchy(child) for child in group.children}]


def model_state(scene):
    """Use only actual source objects. A linked scene's unevaluated camera matrices may be stale."""
    nodes = {}
    cameras = {}
    for obj in scene.objects:
        nodes[obj.name] = [obj.type, id_name(obj.data), id_name(obj.parent), transform(obj),
                           obj.hide_render, obj.hide_viewport]
        if obj.type == "CAMERA":
            cameras[obj.name] = dict(camera_properties(obj), world=[list(row) for row in obj.matrix_world])
    return dict(scene=scene.name, active=id_name(scene.camera), world=id_name(scene.world),
                count=len(nodes), object_hash=fingerprint(nodes),
                hierarchy_hash=fingerprint(hierarchy(scene.collection)), locks=cameras)


def compare_model(scene, expected):
    state = model_state(scene)
    for key in state:
        require(state[key] == expected[key], f"Model {key} changed in {scene.name}")


def review_tags(block):
    return {k: block[k] for k in block.keys() if k.startswith(("R3_", "R4_"))
            and isinstance(block[k], (str, int, float, bool))}


def view_state(scene):
    cam = scene.camera
    bg = cam.data.background_images
    slots = []
    for slot in bg:
        values = fields(slot, "source alpha display_depth frame_method show_background_image "
                              "scale rotation use_flip_x use_flip_y")
        slots.append(dict(values, offset=list(slot.offset)))
    return dict(scene=scene.name, camera=camera_properties(cam), slots=slots,
                layers=list(scene.view_layers.keys()), world=id_name(scene.world),
                tags=review_tags(scene), camera_tags=review_tags(cam),
                frame=fields(scene.render, "resolution_x resolution_y resolution_percentage pixel_aspect_x "
                                           "pixel_aspect_y use_border use_crop_to_border"))


def check_membership(scene, model, cam):
    require(scene.camera == cam and cam.type == "CAMERA" and not cam.library,
            f"Unexpected local camera in {scene.name}")
    require(set(scene.objects.keys()) == set(model) | {cam.name} and len(scene.objects) == len(model) + 1,
            f"Object membership changed in {scene.name}")
    require(all(scene.objects[name] == obj for name, obj in model.items()),
            f"Objects are not shared with the base in {scene.name}")


def check_plate(scene, entry, packed=False):
    data = scene.camera.data
    photos = data.background_images
    require(len(photos) == int(entry["with_background"]), f"Unexpected background count in {scene.name}")
    if not photos:
        return
    bg = photos[0]
    require(data.show_background_images and bg.show_background_image and bg.source == "IMAGE"
            and bg.display_depth == "FRONT" and bg.frame_method == "FIT" and bg.image,
            f"Disabled or changed background in {scene.name}")
    if packed:
        plate = bg.image.packed_file
        require(plate and hashlib.sha256(plate.data).hexdigest() == entry["sha256"],
                f"Packed photo mismatch in {scene.name}")


def legacy_state(path, deck, old, expected):
    """Read the actual selection, camera attributes, plates, scene tags and shared membership."""
    current = open_file(path)
    by_scene = {v["name"]: name for name, v in deck.items()}
    require(current.name in by_scene, "The selected legacy scene is absent from its receipt")
    first = by_scene[current.name]
    require(set(bpy.data.scenes.keys()) == set(by_scene) | {expected["scene"]},
            "Legacy file has unrecorded or missing scenes")
    base = bpy.data.scenes[expected["scene"]]
    bpy.context.window.scene = base
    bpy.context.view_layer.update()
    compare_model(base, expected)
    objects = dict(base.objects.items())
    require(len(objects) == old["linked_objects"] and len(expected["locks"]) == old["source_cameras"],
            "Source model or camera inventory differs from packed receipt")
    result = {}
    for key, view in deck.items():
        scene = bpy.data.scenes[view["name"]]
        check_membership(scene, objects, bpy.data.objects[view["id"]])
        check_plate(scene, view, packed=True)
        require(scene.camera.get("R3_source") == view["source"]
                and scene.camera.get("R3_file_hash") == view["sha256"], f"Wrong camera source in {key}")
        result[key] = dict(signature=fingerprint(view_state(scene)), tags=review_tags(scene),
                           output=scene.render.filepath)
    require(set(bpy.data.objects.keys()) == set(objects) | {v["id"] for v in deck.values()},
            "The packed rig contains unexpected objects")
    return first, result


def new_camera(view):
    data = bpy.data.cameras.new(view["id"])
    cam = bpy.data.objects.new(view["id"], data)
    cam.location = view["location"]
    cam.rotation_mode = "QUATERNION"
    if "inspection_target" in view:
        # A matrix round trip changes the low bits of the portable overlay's camera.
        cam.rotation_quaternion = inspection_quaternion(cam.location, view["inspection_target"], view["inspection_roll"])
    else:
        cam.rotation_quaternion = Matrix(view["rotation"]).to_quaternion()
    data.type = "PERSP"
    data.sensor_fit = "HORIZONTAL"
    data.sensor_width = view.get("sensor", 36)
    data.lens = view["lens"]
    data.shift_x, data.shift_y = view["shift"]
    data.clip_start, data.clip_end = .1, 32000
    cam["R3_role"] = view.get("view", "Inspection")
    cam["R3_source"] = view["source"]
    cam["R3_file_hash"] = view["sha256"]
    if view["with_background"]:
        slot = data.background_images.new()
        slot.display_depth = "FRONT"
        slot.frame_method = "FIT"
        slot.alpha = view.get("alpha", .42)
        data.show_background_images = True
    return cam


def read_cameras(legacy, deck):
    """Append only the original camera objects. Their optics, tags and overlay settings survive."""
    if not legacy:
        return {k: new_camera(v) for k, v in deck.items()}
    names = [v["id"] for v in deck.values()]
    with bpy.data.libraries.load(str(legacy), link=False) as (available, using):
        require(set(names) <= set(available.objects), "Missing legacy cameras")
        using.objects = names[:]
    cameras = dict(zip(deck, using.objects, strict=True))
    for key, cam in cameras.items():
        require(cam and cam.type == "CAMERA" and cam.name == deck[key]["id"] and not cam.library,
                f"Failed to append camera {key}")
    return cameras


def prepare_screen():
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.use_local_camera = False
            space.clip_end = 32000
            space.shading.type = "SOLID"
            space.overlay.show_overlays = True
            space.overlay.show_floor = space.overlay.show_axis_x = space.overlay.show_axis_y = False
            space.overlay.show_cursor = space.overlay.show_relationship_lines = False
            space.overlay.show_outline_selected = space.overlay.show_extras = False
            space.show_object_viewport_light = False
            space.region_3d.view_perspective = "CAMERA"
            space.region_3d.view_camera_zoom = 0
            space.region_3d.view_camera_offset = (0, 0)


def assemble(job, report, archived):
    out, inputs, deck = job["output"], job["inputs"], job["deck"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    gpu()
    blank = bpy.context.scene
    source = resolve(inputs["model"]["file"], out.parent)
    with bpy.data.libraries.load(str(source), link=True) as (available, using):
        require(available.scenes[:] == [report["base"]["scene"]], "Expected one model scene")
        using.scenes = available.scenes[:]
    base = using.scenes[0]
    oldpath = resolve(inputs["legacy"]["file"], out.parent) if archived else None
    cameras = read_cameras(oldpath, deck)
    images, packed = {}, set()
    for key, view in deck.items():
        cam = cameras[key]
        scene = base.copy()
        scene.use_fake_user = True
        scene.name = view["name"]
        require(scene.name == view["name"] and cam.name == view["id"], f"Camera or scene collision {key}")
        scene.collection.objects.link(cam)
        scene.camera = cam
        scene.view_layers[0].objects.active = cam
        render = scene.render
        render.resolution_x, render.resolution_y = view["size"]
        render.resolution_percentage = 100
        render.pixel_aspect_x = render.pixel_aspect_y = 1
        render.use_border = render.use_crop_to_border = False
        render.engine = "CYCLES"
        scene.cycles.device = "GPU"
        render.filepath = "//private-renders/" + view["id"]
        if archived:
            for name, value in archived[key]["tags"].items():
                scene[name] = value
            if archived[key]["output"].startswith("//"):
                render.filepath = archived[key]["output"]
        if view["with_background"]:
            slot = cam.data.background_images[0]
            if slot.image:
                packed.add(slot.image)
            name = view["source"]
            if name not in images:
                path = resolve(inputs["images"][name]["file"], out.parent)
                images[name] = bpy.data.images.load(str(path), check_existing=False)
            slot.image = images[name]
        check_plate(scene, view)
        state = fingerprint(view_state(scene))
        if archived:
            require(state == archived[key]["signature"], f"Camera properties changed during migration of {key}")
        report["signatures"][key] = state
    # These are newly appended in-memory IDs. The packed input is never saved or unpacked.
    for image in packed:
        require(not image.library and image.users == 0, f"Unexpected remaining users of {image.name}")
        bpy.data.images.remove(image)
    for name, image in images.items():
        image.filepath = inputs["images"][name]["file"]
    base.library.filepath = inputs["model"]["file"]
    bpy.context.window.scene = bpy.data.scenes[deck[report["first"]]["name"]]
    bpy.data.scenes.remove(blank)
    prepare_screen()


def projection(scene, points):
    w, h = scene.render.resolution_x, scene.render.resolution_y
    camera = scene.camera
    bpy.context.view_layer.update()
    maximum = 0.
    for xy, xyz in points:
        x, y, depth = world_to_camera_view(scene, camera, Vector(xyz))
        require(depth > 0, f"Test point behind {scene.name}")
        maximum = max(maximum, math.dist(xy, (x * w, (1. - y) * h)))
    matrix = camera.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(), x=w, y=h)
    matrix = np.array(matrix @ camera.matrix_world.inverted()).tolist()
    matrix_check(points, matrix, [w, h])
    require(maximum < .01, f"{scene.name} projection error {maximum:.6f} px")
    return matrix, maximum


def reopen(path, report):
    """Run on creation, during explicit verification, and before any identical-output skip."""
    first = report["first"]
    views = report["views"]
    current = open_file(path)
    require(current.name == views[first]["scene"], f"Initial scene changed in {path}")
    require(len(bpy.data.libraries) == 1, "Expected exactly one model library")
    lib = bpy.data.libraries[0]
    require(lib.filepath.replace("\\", "/") == report["source"], f"Wrong model path {lib.filepath}")
    model = report["base"]
    expected = {v["scene"] for v in views.values()} | {model["scene"]}
    require(set(bpy.data.scenes.keys()) == expected and len(bpy.data.scenes) == len(expected),
            f"Missing or extra scene in {path}")
    base = bpy.data.scenes[model["scene"]]
    require(base.library == lib, "Base scene is not linked to the source model")
    compare_model(base, model)
    objects = dict(base.objects.items())
    require(all(o.library == lib and not o.is_missing for o in objects.values()), "Missing or local model object")
    local = {o.name for o in bpy.data.objects if not o.library}
    require(local == {v["camera"] for v in views.values()}, "Extra or missing local objects")
    require(not any(o.is_missing for o in bpy.data.objects), "Unresolved object in linked file")
    require(not any(i.packed_file for i in bpy.data.images if not i.library), "Unexpected packed review image")
    images = {}
    for key, row in views.items():
        scene = bpy.data.scenes[row["scene"]]
        bpy.context.window.scene = scene
        cam = scene.camera
        require(cam and cam.name == row["camera"] and not scene.library, f"Incorrect scene camera in {key}")
        check_membership(scene, objects, cam)
        require(fingerprint(view_state(scene)) == report["signatures"][key], f"Changed camera properties {key}")
        require([scene.render.resolution_x, scene.render.resolution_y] == row["size"], f"Wrong image gate {key}")
        check_plate(scene, dict(with_background=row["has_plate"]))
        if row["has_plate"]:
            photo = row["image"]
            img = cam.data.background_images[0].image
            dependency = report["inputs"]["images"][photo]
            require(not img.library and not img.packed_file and img.filepath.replace("\\", "/") == dependency["file"],
                    f"Background path differs for {key}")
            require(list(img.size) == row["size"], f"Missing or incorrectly sized photograph for {key}")
            require(images.setdefault(photo, img) == img, f"Duplicate image ID {photo}")
        screens = [a.spaces.active for a in bpy.context.screen.areas if a.type == "VIEW_3D"]
        require(screens and all(s.camera == cam and s.overlay.show_overlays and not s.use_local_camera
                                and s.region_3d.view_perspective == "CAMERA" for s in screens),
                f"Viewport did not follow {scene.name}")
        matrix, error = projection(scene, row["checks"])
        if "matrix" in row:
            delta = float(np.max(np.abs(np.array(row["matrix"]) - matrix)))
            require(delta <= 1e-6, f"Projection matrix changed for {key} by {delta}")
        row.update(matrix=matrix, max_error_px=error)
        print("checked", scene.name, row["size"], round(error, 6), flush=True)
    require(set(images) == set(report["inputs"]["images"]), "Photo inventory mismatch")
    return report


def build(job):
    out, inputs, deck = job["output"], job["inputs"], job["deck"]
    source = resolve(inputs["model"]["file"], out.parent)
    gpu()
    original = open_file(source)
    require(len(bpy.data.scenes) == 1, "Expected a source file with a single model scene")
    base = model_state(original)
    require(not {v["id"] for v in deck.values()}.intersection(original.objects.keys()), "Camera name already in base")
    first, archived = job["first"], None
    if job["previous"]:
        old = resolve(inputs["legacy"]["file"], out.parent)
        first, archived = legacy_state(old, deck, job["previous"], base)
    report = dict(format=FORMAT, request=job["request"], inputs=inputs, file=out.name, first=first,
                  source=inputs["model"]["file"], source_sha256=inputs["model"]["sha256"],
                  base=base, source_cameras=len(base["locks"]), linked_objects=base["count"],
                  objects=base["count"], views={}, signatures={})
    for key, v in deck.items():
        row = dict(scene=v["name"], camera=v["id"], size=v["size"], checks=v["checks"],
                   samples=len(v["checks"]), image=v["source"] if v["with_background"] else None,
                   has_plate=v["with_background"])
        if archived:
            row["matrix"] = job["previous"]["views"][key]["matrix"]
        report["views"][key] = row
    assemble(job, report, archived)
    out.parent.mkdir(parents=True, exist_ok=True)
    proof = out.with_suffix(".json")
    require(not os.path.lexists(out) and not os.path.lexists(proof), f"Cannot overwrite {out}")
    bpy.context.preferences.filepaths.save_version = 0
    saved = bpy.ops.wm.save_as_mainfile(filepath=str(out), copy=True, compress=True, relative_remap=False)
    require("FINISHED" in saved and out.is_file(), f"Could not save {out}")
    reopen(out, report)
    for row in [inputs["model"], *inputs["images"].values(), *inputs["decks"]]:
        verify_asset(row, out.parent)
    if archived:
        verify_asset(inputs["legacy"], out.parent)
        verify_asset(inputs["receipt"], out.parent)
    report.update(sha256=sha(out), bytes=out.stat().st_size)
    data = json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False)
    with proof.open("x", encoding="utf-8") as stream:
        stream.write(data + "\n")
    print("VERIFIED", out, len(deck), "cameras", base["count"], "model objects", report["bytes"], "bytes", flush=True)
