"""Blender-side deterministic assembly, geometry diagnostics and matched rendering."""
import json
import math
from pathlib import Path
import sys
from types import SimpleNamespace

import bpy
import numpy as np
from mathutils import Quaternion, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
from study import build as study
from study import check

phase, directory = sys.argv[sys.argv.index("--") + 1:]
work = Path(directory)
recipe = json.loads((work / "recipe.json").read_text())
scene = bpy.context.scene
profile = recipe.get("render_profile", "rear" if scene.objects.get("CAM_REAR_A") else "campus")


def assemble():
    if recipe["build"] == "rear":
        from src.rear import finish, landscape, masonry_detail
        from src.rear.foreground import assemble as rear

        if scene.objects.get("CAM_REAR_A") is None or any(
            o.name.startswith(finish.PREFIX) for o in scene.objects
        ):
            raise ValueError("Rear rebuild requires the camera-equipped campus before rear shells")
        rear.build_shells(scene, work)
        pre_names = {o.name for o in scene.objects}
        pre_sig = finish.signature(scene)
        scene["pass5_variant"] = "revision"
        finish.finish(scene, work)
        assert (
            finish.signature(SimpleNamespace(objects=[o for o in scene.objects if o.name in pre_names]))
            == pre_sig
        )
        scene["rear_geometry"] = finish.base_signature(scene)
        study.lights(scene, True)
        scene.camera = scene.objects["CAM_REAR_A"]
        if recipe.get("replant", False):
            landscape.plant(scene, work)
            planting = bpy.data.collections[landscape.GROUP]
        else:
            with bpy.data.libraries.load(str(work / "baseline.blend"), link=False) as (source, target):
                if landscape.GROUP not in source.collections:
                    raise ValueError("Baseline lacks the reviewed planting collection")
                target.collections = [landscape.GROUP]
            planting = target.collections[0]
            scene.collection.children.link(planting)
            if masonry_detail.CORNER_OBJ not in scene.objects:
                masonry_detail.build_corners(scene, test_only=False, replace=True)
        bpy.context.view_layer.update()
        assert scene["rear_geometry"] == finish.base_signature(scene)
        scene["approach_full_signature"] = finish.signature(scene)
    elif recipe["build"] == "campus":
        study.build(scene, list(study.LAYERS))
        study.view(scene, "above", 1)
    else:
        raise ValueError("External candidates are imported by the host")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(work / "candidate.blend"), compress=True)


def evening(dusk):
    """Relight the existing sky and atmosphere. study.view resets them for each shot."""
    key = scene.objects["SUN_Key"]
    key.data.energy = 0.31 if dusk else 0.091
    key.data.angle = math.radians(18 if dusk else 10)
    key.data.color = (0.52, 0.73, 1.0)
    key.rotation_euler = study._sun_rotation_from_az_el(148 if dusk else 92, 27)
    fill = scene.objects["SUN_SoftFill"]
    fill.data.energy = 0.048 if dusk else 0.009
    scatter = scene.objects["STUDY_ValleyAir"].active_material.node_tree.nodes["Moisture"]
    scatter.inputs["Density"].default_value = 0.00057 if dusk else 0.00135
    scatter.inputs["Anisotropy"].default_value = 0.15
    nodes = scene.world.node_tree.nodes
    sky = next(node for node in nodes if node.type == "BACKGROUND")
    sky.inputs["Strength"].default_value = 0.056 if dusk else 0.009
    horizon = next(node for node in nodes if node.type == "MIX_RGB")
    horizon.inputs[2].default_value = (0.38, 0.64, 1.0, 1.0)
    ramp = next(node for node in nodes if node.type == "VALTORGB")
    lo, hi = ramp.color_ramp.elements
    lo.color, hi.color = (0.07, 0.21, 0.42, 1.0), (0.41, 0.67, 1.0, 1.0)


def set_view(view):
    light = view["light"]
    night_study = light in ("dusk", "night")
    study.view(scene, "below" if night_study else light, 1)
    if night_study:
        evening(light == "dusk")
    if "camera" in view:
        scene.camera = scene.objects[view["camera"]]
    else:
        cam = bpy.data.objects.get("Refinement inspection")
        if cam is None:
            cam = bpy.data.objects.new("Refinement inspection", bpy.data.cameras.new("Refinement inspection"))
            scene.collection.objects.link(cam)
        pos, look, lens = view["pose"]
        cam.location = pos
        aim = (Vector(look) - Vector(pos)).to_track_quat("-Z", "Y")
        # This camera is reused. Reset every optical setting when switching
        # between a fitted gate and a conventional centred inspection.
        fit = view.get("inspection")
        if fit:
            cam.rotation_mode = "QUATERNION"
            cam.rotation_quaternion = aim @ Quaternion((0, 0, 1), math.radians(fit["roll_deg"]))
            dx, dy = fit["principal_offset_px"]
            cam.data.shift_x = -dx / view["size"][0]
            cam.data.shift_y = dy / view["size"][0]
            cam.data.sensor_fit = "HORIZONTAL"
        else:
            cam.rotation_mode = "XYZ"
            cam.rotation_euler = aim.to_euler()
            cam.data.shift_x = cam.data.shift_y = 0
            cam.data.sensor_fit = "AUTO"
        cam.data.sensor_width = 36
        cam.data.lens = lens
        cam.data.clip_end = 32000 if fit else 3000
        scene.camera = cam
    w, h = view["size"]
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    cam = scene.camera
    if cam.data.type != "PERSP":
        raise ValueError("Refinement views require a perspective camera")
    matrix = cam.calc_matrix_camera(deps, x=w, y=h) @ cam.matrix_world.inverted()
    return np.asarray(matrix).tolist()


def structure():
    from greybox.plate_visibility import evaluated_triangles

    prefixes = (
        "FOL_",
        "STUDY_Foliage_",
        "STUDY_Ground_ValleyCanopy",
        "STUDY_ValleyAir",
        "STUDY_Slate_",
        "STUDY_Ascent_FOL_",
        "STUDY_Timber_",
        "STUDY_Iron_",
        "STUDY_Masonry_",
    )
    rear_planting = bpy.data.collections.get("Study • Rear planting")
    objects = [o for o in scene.objects if not o.name.startswith(prefixes) and (
        rear_planting is None or o.name not in rear_planting.objects)]
    return evaluated_triangles(SimpleNamespace(objects=objects), bpy.context.evaluated_depsgraph_get())


def measured_east_translation(expected):
    """Require both tower tips at the nominated offset before probing their glass."""
    from greybox import promoted_layout as pl

    for name, xy, peak in (
        ("STR_EastConicalTower", pl.EAST_CONICAL_XY, pl.EAST_CONICAL_PEAK_Z),
        ("STR_EastSpireTower", pl.EAST_SPIRE_XY, pl.EAST_SPIRE_PEAK_Z),
    ):
        obj = scene.objects[name].evaluated_get(bpy.context.evaluated_depsgraph_get())
        coords = np.empty(len(obj.data.vertices) * 3, np.float32)
        obj.data.vertices.foreach_get("co", coords)
        transform = np.asarray(obj.matrix_world)
        xyz = coords.reshape(-1, 3) @ transform[:3, :3].T + transform[:3, 3]
        tip = xyz[xyz[:, 2] > xyz[:, 2].max() - 0.001].mean(axis=0)
        np.testing.assert_allclose(tip - [*xy, peak], expected, atol=0.001, rtol=0,
                                   err_msg=f"Unexpected east tower displacement in {name}")
    return expected


def diagnose(out):
    # Existing route/socket probes run against actual reopened geometry.
    rc = check.audit.SceneRaycaster(exclude_humans=True)
    checks = {
        "route": check.audit.audit_gate2_walkthrough(check.SPEC, rc),
        "sockets": check.audit.audit_gate3_interior_sockets(check.SPEC, rc),
        "joins": check.exterior_joins(rc, scene["study_layers"].split(",")),
    }
    field = {"solid-before": "baseline_east_translation_m", "solid-after": "candidate_east_translation_m"}[phase]
    if field in recipe:
        delta = measured_east_translation(recipe[field])
        checks["joins_at_promoted_sites"] = checks["joins"]
        checks["east_translation_m"] = delta
        checks["joins"] = check.exterior_joins(rc, scene["study_layers"].split(","), east_translation=delta)
        if not {"cone", "spire"} <= checks["joins"]["probes"].keys():
            raise ValueError("East placement checks require the skyline layer")
    del rc
    geometry = structure()
    np.savez(out / "geometry.npz", **geometry)
    if recipe.get("rear_probes", False):
        from src.rear.foreground import assemble as rear
        checks["rear"] = rear.probes(geometry, "revision")
    (out / "checks.json").write_text(json.dumps(checks, indent=2, default=str) + "\n")


def render(out, view):
    study.configure_render_engine(scene, "CYCLES", view["samples"], require_gpu=True)
    scene.cycles.seed = 173
    if profile == "campus":
        scene.cycles.transparent_max_bounces = 12
        scene.cycles.sample_clamp_indirect = 3.0
        scene.cycles.adaptive_threshold = 0.032
    r = scene.render
    w, h = view["size"]
    x, y, right, bottom = view["crop"]
    r.use_border = r.use_crop_to_border = (view["crop"] != [0, 0, w, h])
    if r.use_border:
        r.border_min_x = (x + 0.01) / w
        r.border_max_x = min(1, (right + 0.01) / w)
        r.border_min_y = (h - bottom + 0.01) / h
        r.border_max_y = min(1, (h - y + 0.01) / h)
    r.filepath = str(out / f"cycles-{view['name']}.png")
    hidden = []
    if view.get("planting", "scene") == "bare":
        prefixes = ("FOL_", "STUDY_Foliage_", "STUDY_Ground_ValleyCanopy", "STUDY_Ascent_FOL_")
        planting = bpy.data.collections.get("Study • Rear planting")
        hidden = [o for o in scene.objects if not o.hide_render and (
            o.name.startswith(prefixes) or (planting and o.name in planting.objects)
        )]
        for obj in hidden:
            obj.hide_render = True
        bpy.context.view_layer.update()
    lamps = []
    try:
        # Both sides receive identical physical sources from the frozen recipe.
        for x, y, z, watts, radius in view.get("lamps", ()):
            source = bpy.data.lights.new("Inspection lamp", "POINT")
            source.energy = watts
            source.color = (1.0, 0.475, 0.16)
            source.shadow_soft_size = radius
            lamp = bpy.data.objects.new(source.name, source)
            lamps.append((lamp, source))
            scene.collection.objects.link(lamp)
            lamp.location = (x, y, z)
        bpy.ops.render.render(write_still=True)
    finally:
        for lamp, source in lamps:
            bpy.data.objects.remove(lamp, do_unlink=True)
            bpy.data.lights.remove(source)
        for obj in hidden:
            obj.hide_render = False
        bpy.context.view_layer.update()


if phase == "build":
    assemble()
else:
    kind, side = phase.split("-")
    out = work / side
    if kind == "solid":
        diagnose(out)
    else:
        if side == "after" and (work / "before/cycles-profile.txt").read_text().strip() != profile:
            raise ValueError("Set one explicit render_profile for both scenes")
        (out / "cycles-profile.txt").write_text(profile + "\n")
    matrices = {}
    for view in recipe["views"]:
        matrices[view["name"]] = set_view(view)
        if kind == "cycles":
            # Compare the projection before spending time rendering the candidate.
            if side == "after":
                before = json.loads((work / "before/cycles-cameras.json").read_text())
                np.testing.assert_allclose(matrices[view["name"]], before[view["name"]], rtol=0, atol=1e-5)
            render(out, view)
    (out / f"{kind}-cameras.json").write_text(json.dumps(matrices))
