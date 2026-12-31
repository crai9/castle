"""Assemble opt-in visual layers on the saved Phase 1 scene. See docs/visual_study.md."""
# ruff: noqa: E402 -- Blender scripts must add the project packages to sys.path.

import argparse
import hashlib
import importlib
import json
import math
from pathlib import Path
import sys
import time

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from greybox.build_greybox import configure_render_engine, _sun_rotation_from_az_el
from study import provenance, roofing, surfaces

SPEC = json.loads((ROOT / "specs/masterplan.json").read_text())
CAMERAS = {cam["id"].split("_")[-1].lower(): cam for cam in SPEC["reference_cameras"]}
LAYERS = ("hall", "court", "range", "skyline", "ascent", "foliage", "ground")


def atmosphere(scene, overcast):
    """Single scattering through a finite layer of valley air in metres."""
    name = "STUDY_ValleyAir"
    air = scene.objects.get(name)
    if air is None:
        # Bound the medium beyond both the treeline and the highest turret.
        # Wire display keeps the viewport and the walkable solids accessible.
        shell = bpy.data.meshes.new(name)
        shell.from_pydata(
            [
                (x, y, z)
                for z in (-42, 205)
                for x, y in ((-420, -350), (360, -350), (360, 390), (-420, 390))
            ],
            [],
            [
                (3, 2, 1, 0),
                (4, 5, 6, 7),
                (0, 1, 5, 4),
                (1, 2, 6, 5),
                (2, 3, 7, 6),
                (3, 0, 4, 7),
            ],
        )
        shell.update()
        air = bpy.data.objects.new(name, shell)
        group = bpy.data.collections.new("Study • Atmosphere")
        scene.collection.children.link(group)
        group.objects.link(air)
        air.display_type = "WIRE"
        air.hide_select = True
        mat = bpy.data.materials.new(name)
        mat.cycles.volume_sampling = "DISTANCE"
        shell.materials.append(mat)
        tree = mat.node_tree
        tree.nodes.clear()
        output = tree.nodes.new("ShaderNodeOutputMaterial")
        medium = tree.nodes.new("ShaderNodeVolumeScatter")
        medium.name = "Moisture"
        medium.location = (-280, 0)
        tree.links.new(medium.outputs[0], output.inputs["Volume"])
    scatter = air.active_material.node_tree.nodes["Moisture"]
    scatter.inputs["Density"].default_value = 0.00032 if overcast else 0.000145
    scatter.inputs["Anisotropy"].default_value = 0.26 if overcast else 0.18
    scatter.inputs["Color"].default_value = (
        (0.84, 0.91, 1, 1) if overcast else (0.52, 0.73, 1, 1)
    )


def lights(scene, overcast):
    """Broad diffuse cloud cover from the lawn, warm low western sun over the Hall."""
    key = bpy.data.objects["SUN_Key"]
    fill = bpy.data.objects["SUN_SoftFill"]
    fill.rotation_euler = _sun_rotation_from_az_el(161, 29)
    fill.data.energy = 0.0 if overcast else 0.43
    fill.data.angle = math.radians(50)
    fill.data.color = (0.73, 0.89, 1.0)
    key.rotation_euler = (
        _sun_rotation_from_az_el(227, 51)
        if overcast
        else _sun_rotation_from_az_el(268.48, 18.75)
    )
    key.data.angle = math.radians(38 if overcast else 0.93)
    key.data.energy = 1.92 if overcast else 12.15
    key.data.color = (1.0, 0.954, 0.86) if overcast else (1.0, 0.705, 0.397)
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.06 if overcast else 0.16
    atmosphere(scene, overcast)
    tree = scene.world.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputWorld")
    bg = tree.nodes.new("ShaderNodeBackground")
    tree.links.new(bg.outputs[0], out.inputs["Surface"])
    bg.location = (-260, 0)
    # A sky dome gives the glass a real horizon to reflect in either mood.
    tc = tree.nodes.new("ShaderNodeTexCoord")
    noise = tree.nodes.new("ShaderNodeTexNoise")
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    tc.location, noise.location, ramp.location = (-1100, 0), (-875, 0), (-600, 0)
    for name, val in (
        ("Scale", 6.8 if overcast else 3.4),
        ("Detail", 6.0),
        ("Roughness", 0.55),
    ):
        noise.inputs[name].default_value = val
    lo, hi = ramp.color_ramp.elements
    lo.position, hi.position = (0.22, 0.79) if overcast else (0.42, 0.69)
    if overcast:
        lo.color, hi.color = (0.39, 0.422, 0.479, 1), (1.37, 1.445, 1.57, 1)
    else:
        lo.color, hi.color = (0.12, 0.243, 0.482, 1.0), (0.71, 0.68, 0.64, 1.0)
    # Long, uneven cloud bands, with a bright horizon below high, cooler sky.
    scale = tree.nodes.new("ShaderNodeVectorMath")
    scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = (0.89, 0.87, 1.8) if overcast else (1.1, 1, 1.5)
    scale.location, tc.location = (-1100, 0), (-1320, -100)
    tree.links.new(tc.outputs["Normal"], scale.inputs[0])
    tree.links.new(scale.outputs[0], noise.inputs["Vector"])
    tree.links.new(noise.outputs["Fac"], ramp.inputs[0])
    z = tree.nodes.new("ShaderNodeSeparateXYZ")
    z.location = (-875, -480)
    horizon = tree.nodes.new("ShaderNodeMapRange")
    horizon.location = (-625, -440)
    horizon.inputs[1].default_value = 0
    horizon.inputs[2].default_value = -0.62
    horizon.inputs[3].default_value = 0.31 if overcast else 0.28
    horizon.inputs[4].default_value = 0.0
    sky = tree.nodes.new("ShaderNodeMixRGB")
    sky.location = (-385, -160)
    sky.inputs[2].default_value = (
        (1.16, 1.2, 1.24, 1) if overcast else (0.8, 0.67, 0.52, 1)
    )
    bg.location, out.location = (-115, -60), (130, 0)
    bg.inputs[1].default_value = 0.975 if overcast else 0.76
    tree.links.new(tc.outputs["Normal"], z.inputs[0])
    tree.links.new(z.outputs["Z"], horizon.inputs[0])
    tree.links.new(horizon.outputs[0], sky.inputs[0])
    tree.links.new(ramp.outputs[0], sky.inputs[1])
    tree.links.new(sky.outputs[0], bg.inputs[0])


# Three 1.65 m walking views, followed by elevated detail studies in metres.
DETAILS = {
    "entry": ((-63.31, 18.65, 65.65), (-59.04, 20.0, 65.81), 23),
    "court": ((-37.0, -12.2, 62.25), (-38.0, 10.0, 72.7), 24),
    "garden": ((-48.2, 52.1, 66.75), (-39.0, 56.0, 67.82), 26),
    "lancets": ((-67.9, 11.1, 77.26), (-58.30, 18.05, 76.84), 46),
    "flyers": ((-60.61, 4.0, 78.28), (-44.03, 10.20, 77.8), 42),
    "bridge": ((-3.7, -41.62, 76.18), (21.74, 33.0, 102.5), 41),
}


def inspection_cameras(scene):
    """Keep useful perspective bookmarks separate from the locked camera collection."""
    from mathutils import Vector

    group = bpy.data.collections.new("Study • Inspection")
    scene.collection.children.link(group)
    for key, (loc, target, lens) in DETAILS.items():
        label = "CAM_STUDY_" + key.upper()
        cam = bpy.data.objects.new(label, bpy.data.cameras.new(label))
        group.objects.link(cam)
        cam.location = loc
        direction = Vector(target) - cam.location
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        cam.data.display_size = 0.33
        if key in {"lancets", "flyers", "bridge"}:
            cam.data.dof.use_dof = True
            cam.data.dof.focus_distance = direction.length
            cam.data.dof.aperture_fstop = 4.0


def view(scene, name, scale):
    if name in DETAILS:
        cam = bpy.data.objects["CAM_STUDY_" + name.upper()]
        scene.camera, w, h, overcast = cam, 1920, 1080, name == "bridge"
    elif name in CAMERAS:
        spec = CAMERAS[name]
        scene.camera = bpy.data.objects[spec["id"]]
        w, h = spec["resolution_px"]
        overcast = name == "below"
    else:
        stops = SPEC["playable_walkthrough_path"]
        key = name.lower()
        if key.startswith("wp") and len(key) == 3:
            key = "wp0" + key[2]
        step = next(
            (
                i
                for i, stop in enumerate(stops, 1)
                if stop["label"].lower().split("_")[0] == key
            ),
            None,
        )
        if step is None:
            raise ValueError("Unknown walkthrough stop " + name)
        scene.frame_set(step)
        scene.camera = bpy.data.objects["CAM_PLAYER_EYE"]
        w, h = 1920, 1080
        overcast = step <= 9
    lights(scene, overcast)
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = round(w * scale)
    scene.render.resolution_y = round(h * scale)
    scene.render.use_border = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.film_transparent = False


def build(scene, layers):
    source = Path(bpy.data.filepath)
    if source.name != "castle_greybox.blend" or scene.get("study_source"):
        raise ValueError(
            "Start with the saved castle_greybox.blend, or pass --render-only on a study."
        )
    scene["study_source"] = hashlib.sha256(source.read_bytes()).hexdigest()
    scene["study_spec"] = hashlib.sha256(
        (ROOT / "specs/masterplan.json").read_bytes()
    ).hexdigest()
    scene["study_layers"] = ",".join(layers)
    scene["study_model"] = provenance.model(layers)
    scene["study_status"] = "Phase 1 visual experiment. No production export."
    for layer in layers:
        group = bpy.data.collections.new("Study • " + layer.title())
        scene.collection.children.link(group)
        start = time.monotonic()
        importlib.import_module("study." + layer).build(group)
        bpy.context.view_layer.update()
        print(
            f"{layer}: {len(group.all_objects)} objects in {time.monotonic() - start:.1f}s",
            flush=True,
        )
    if "hall" in layers:
        # Preview daylight bouncing in through the opaque window proxies.
        # Keep the reserved interior bare, with a readable threshold and doors.
        from mathutils import Vector

        for index, (loc, target, power) in enumerate(
            [
                ((-55.0, 17.0, 70.0), (-56.0, 20.0, 64.0), 430.0),
                ((-58.0, 20.0, 66.7), (-58.0, 20.0, 64.0), 31.0),
                ((-46.5, 23.0, 73.0), (-40.5, 16.0, 64.0), 2150.0),
            ]
        ):
            light = bpy.data.lights.new(f"Window bounce {index + 1}", type="AREA")
            light.energy, light.size, light.color = (
                power,
                (4.0 if index == 0 else 1.7),
                (0.75, 0.85, 1.0),
            )
            obj = bpy.data.objects.new(light.name, light)
            bpy.data.collections["Study • Hall"].objects.link(obj)
            obj.location = loc
            obj.rotation_euler = (
                (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
            )
    inspection_cameras(scene)
    if scene.get("structure_version"):
        from src.structure.blender import dress

        dress(scene)
    roofing.build(scene)
    surfaces.build()


def cpu_preview(scene):
    """Separate coincident block faces in memory, only for explicit CPU previews.

    CPU rays can hit the same surface twice at distance zero. Translate whole
    connected blocks, preserving their normals, shape and UVs. Never run this
    on the file written to disk or on the meshes used to measure the plates.
    """
    import bmesh
    from mathutils import Vector
    from random import Random

    rng = Random(481)
    for obj in scene.objects:
        if (
            obj.type != "MESH"
            or obj.hide_render
            or not obj.name.startswith(("STR_", "STUDY_Court_", "STUDY_Hall_", "TER_"))
        ):
            continue
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        seen = set()
        for start in bm.verts:
            if start in seen:
                continue
            offset = Vector(rng.uniform(-0.0005, 0.0005) for _ in range(3))
            stack = [start]
            while stack:
                v = stack.pop()
                if v in seen:
                    continue
                seen.add(v)
                v.co += offset
                stack.extend(edge.other_vert(v) for edge in v.link_edges)
        bm.to_mesh(obj.data)
        bm.free()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--layers", nargs="*", choices=LAYERS, default=list(LAYERS))
    p.add_argument("--views", nargs="*", default=list(CAMERAS))
    p.add_argument(
        "--name", help="Subfolder under build/study (default campus or preview)"
    )
    p.add_argument("--scale", type=float, default=1.0)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--render-only", action="store_true")
    p.add_argument(
        "--cpu",
        action="store_true",
        help="CPU preview only, separates coincident blocks by submillimetre offsets in memory after saving",
    )
    p.add_argument("--no-save", action="store_true")
    args = p.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    )
    if args.name is None:
        partial = (
            args.scale != 1.0 or set(args.layers) != set(LAYERS) or args.render_only
        )
        args.name = "cpu_preview" if args.cpu else "preview" if partial else "campus"
    if not args.name.isidentifier() or args.scale <= 0 or args.samples < 1:
        p.error("Use a simple folder name, positive scale and at least one sample.")
    args.layers = [name for name in LAYERS if name in args.layers]
    out = ROOT / "build/study" / args.name
    out.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    configure_render_engine(
        scene,
        "CYCLES",
        args.samples,
        require_gpu=bool(args.views) and not args.cpu,
        allow_cpu=args.cpu,
    )
    scene.cycles.max_bounces = 6
    scene.cycles.transparent_max_bounces = 12
    scene.cycles.diffuse_bounces = 3
    scene.cycles.adaptive_threshold = 0.032
    scene.cycles.seed = 173
    scene.render.use_persistent_data = True
    scene.cycles.sample_clamp_indirect = 3.0
    if not args.render_only:
        build(scene, args.layers)
        if not args.no_save:
            view(scene, "above", 1.0)
            scene.render.filepath = "//above.png"
            bpy.context.preferences.filepaths.save_version = 0
            for screen in bpy.data.screens:
                for area in screen.areas:
                    if area.type == "VIEW_3D":
                        space = area.spaces.active
                        space.region_3d.view_perspective = "CAMERA"
                        space.region_3d.view_camera_zoom = 11.0
                        space.shading.type = "SOLID"
                        space.shading.color_type = "MATERIAL"
                        space.shading.show_cavity = True
                        space.shading.cavity_type = "WORLD"
                        space.overlay.show_overlays = False
            bpy.ops.wm.save_as_mainfile(
                filepath=str(out / "castle_study.blend"), compress=True
            )
    elif not scene.get("study_source"):
        p.error("--render-only requires a previously assembled study")
    if args.cpu and args.views:
        cpu_preview(scene)
    for name in args.views:
        if not name.isidentifier():
            p.error("Use a view name or walkthrough label")
        view(scene, name, args.scale)
        scene.render.filepath = str(out / f"{name}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
