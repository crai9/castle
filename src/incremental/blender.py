"""Apply a pinned revision in the shared Mac Blender queue. Never render or save in place."""

# ruff: noqa: E402
# Blender runs this file as a script and needs the checkout's package paths first.
from collections import defaultdict
import hashlib
import os
from pathlib import Path
import sys
from types import SimpleNamespace

import bmesh
import bpy
from mathutils import Matrix, Vector
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(ROOT / "src/verify")]
from src.greybox.plate_visibility import evaluated_triangles
from src.incremental.store import DETAIL_ONLY, STEMS, Study, canonical, fingerprint, geometry_hash, mesh_checked, read, require
from src.study import surfaces
from src.verify.linked_blender import gpu, open_file

LANDMARKS = read(ROOT / "studies/lake/reconstruction/landmarks.json")


def landmark(key):
    for prefix, tag in (("HighLantern", "HL"), ("Lantern", "HL"), ("IvyGallery", "IG"), ("IvyReturn", "IG"),
                        ("IvyDoor", "IV"), ("NorthDoor", "NT"), ("Shoulder", "RW"), ("Keep", "RK"),
                        ("Curve", "HG"), ("Entry", "SR"), ("Clerestory", "CR")):
        if key.startswith("R4_" + prefix):
            return tag
    return max(((len(t), i) for i, g in LANDMARKS.items() for t in g["match"] if key.startswith(t)),
               default=(0, None))[1]


def fetch(seq, key, width, dtype):
    a = np.empty(len(seq) * width, dtype)
    seq.foreach_get(key, a)
    return a


def signature(obj):
    """Same fingerprint as the frozen R4 edit reports, including the transform."""
    h = hashlib.sha256(np.asarray(obj.matrix_world).tobytes())
    if obj.type == "MESH":
        h.update(fetch(obj.data.vertices, "co", 3, "f"))
        h.update(fetch(obj.data.loops, "vertex_index", 1, "i"))
    return h.hexdigest()


def appearance(obj):
    fields = [obj.type, obj.hide_render, obj.hide_viewport, obj.get("landmark_id")]
    h = hashlib.sha256(canonical(fields))
    if obj.type == "MESH":
        mesh = obj.data
        h.update(canonical([m.name if m else None for m in mesh.materials]))
        for key in ("material_index", "loop_total"):
            h.update(fetch(mesh.polygons, key, 1, "i"))
        for layer in mesh.uv_layers:
            h.update(layer.name.encode())
            h.update(fetch(layer.data, "uv", 2, "f"))
    return h.hexdigest()


def locks(scene):
    return {o.name: [list(o.location), o.data.lens, o.data.clip_start, o.data.clip_end,
                     o.data.sensor_width, o.data.shift_x, o.data.shift_y, np.asarray(o.matrix_world).tolist()]
            for o in scene.objects if o.type == "CAMERA"}


def local_children(collection):
    """Copy collection membership, keeping all mesh and object datablocks linked."""
    for child in list(collection.children):
        local = child.copy()
        collection.children.unlink(child)
        collection.children.link(local)
        local_children(local)


def linked(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    gpu()
    blank = bpy.context.scene
    with bpy.data.libraries.load(str(path), link=True) as (available, using):
        require(len(available.scenes) == 1, "Expected one model scene")
        using.scenes = available.scenes[:]
    base = using.scenes[0]
    scene = base.copy()
    bpy.context.window.scene = scene
    bpy.data.scenes.remove(blank)
    local_children(scene.collection)
    # A linked scene itself would reopen as an extra view of Q. Only its objects are dependencies.
    bpy.data.scenes.remove(base)
    scene.name = "Scene"
    scene.use_fake_user = True
    bpy.context.view_layer.update()
    gpu()
    require(all(o.library and not o.is_missing for o in scene.objects), "Incomplete linked source")
    return scene


def put(obj, arrays):
    mesh = obj.data
    v = arrays["v"]
    xyz = fetch(mesh.vertices, "co", 3, "f").reshape(-1, 3)
    require(xyz.shape == v.shape, f"Vertex count changed for {obj.name}")
    pose = np.asarray(obj.matrix_world)
    delta = np.asarray(v, float) - (xyz @ pose[:3, :3].T + pose[:3, 3])
    # Transfer world displacements. Preserve every untouched local vertex exactly.
    coords = xyz + delta @ np.linalg.inv(pose[:3, :3]).T
    mesh.vertices.foreach_set("co", np.ascontiguousarray(coords, dtype=np.float32).ravel())
    mesh.update()
    if "sel" in arrays:
        mask = arrays["sel"]
        b = bmesh.new()
        try:
            b.from_mesh(mesh)
            bmesh.ops.delete(b, geom=[v for v in b.verts if not mask[v.index]], context="VERTS")
            b.to_mesh(mesh)
        finally:
            b.free()
        mesh.update()
        require(len(mesh.vertices) == int(mask.sum()), f"Invalid vertex selection {obj.name}")


def create_mesh(name, arrays, spec):
    mesh_checked(arrays, len(spec["materials"]))
    v, f, mi = (arrays[k] for k in ("v", "f", "mi"))
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(v))
    mesh.vertices.foreach_set("co", np.ascontiguousarray(v, dtype=np.float32).ravel())
    mesh.loops.add(f.size)
    mesh.loops.foreach_set("vertex_index", np.ascontiguousarray(f, dtype=np.int32).ravel())
    mesh.polygons.add(len(f))
    mesh.polygons.foreach_set("loop_start", np.arange(0, f.size, 3, dtype=np.int32))
    mesh.update(calc_edges=True)
    require(not mesh.validate(), f"Blender repaired mesh {name}")
    for slot in spec["materials"]:
        mesh.materials.append(bpy.data.materials[slot])
    mesh.polygons.foreach_set("material_index", mi)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj["r3_solid_count"] = spec["solids"]
    obj["r3_finish_only"] = spec["decor"]
    return obj


def shade(obj, op, historical):
    mesh = obj.data
    if op["op"] == "mesh" or (op["op"] == "put" and not op["source"].startswith(
            ("FOL_", "TER_", "STUDY_Slate", "P3_Rock", "P5_Rock", "L2_"))):
        if any(m and m.name in surfaces.FINISHES for m in mesh.materials) and "STUDY_LanternGlass" not in mesh.materials:
            layer = mesh.uv_layers.get("Study_Metres")
            if layer:
                mesh.uv_layers.remove(layer)
            surfaces.project(obj)
    if historical and op["op"] == "mesh" and not obj.name.startswith("STUDY_Foliage"):
        for i, mat in enumerate(mesh.materials):
            weathered = bpy.data.materials.get("R3 • Weathered " + mat.name)
            if weathered:
                mesh.materials[i] = weathered
    if historical and obj.name == "R3_S04_Lights":
        for i, mat in enumerate(mesh.materials):
            if mat.name == "Rear_WarmGlass":
                mesh.materials[i] = bpy.data.materials["MAT_Greybox_Glass_Window"]


def apply(db, scene, row, stem):
    model = row["models"][stem]
    write, remove = model["write"], set(model["remove"])
    members = dict(scene.objects.items())
    touched = remove | (members.keys() & write.keys())
    require(remove <= members.keys() and not remove & write.keys(), "Invalid retirement set")
    require(len(members) - len(touched) == model["reused"], "Unexpected input inventory")
    collections = defaultdict(list)
    for group in [scene.collection, *scene.collection.children_recursive]:
        require(not group.library, "Cannot edit a linked collection")
        for obj in group.objects:
            collections[obj.name].append(group)
    before = {key: signature(obj) for key, obj in members.items() if key not in touched}
    copies = {}
    for name, op in write.items():
        if op["op"] == "mesh":
            continue
        source = members[op["source"]]
        require(source.type == "MESH" and not source.parent and not source.modifiers and not source.constraints,
                f"Unsupported inherited transform {name}")
        obj = source.copy()
        if op["op"] == "put":
            obj.data = source.data.copy()
            put(obj, db.get(op["blob"]))
        elif op["op"] == "instance":
            obj.matrix_world = Matrix(op["matrix"]) @ source.matrix_world
            obj["source_tree"] = source.name
            obj["r4_plant_anchor"] = op["anchor"]
        else:
            require(op["op"] == "move", "Unknown operation")
            obj.matrix_world = Matrix.Translation(Vector(op["delta"])) @ source.matrix_world
        copies[name] = obj
    for key in touched:
        old = members[key]
        require(old.type == "MESH", f"Cannot remove protected {key}")
        for group in collections[key]:
            group.objects.unlink(old)
        if not old.library:
            bpy.data.objects.remove(old, do_unlink=True)
    new_groups = {}
    for name, op in write.items():
        if op["op"] == "mesh":
            obj = create_mesh(name, db.get(op["blob"]), op)
            key = op["group"]
            if key not in new_groups:
                new_groups[key] = bpy.data.collections.new(key)
                scene.collection.children.link(new_groups[key])
            new_groups[key].objects.link(obj)
        else:
            obj = copies[name]
            obj.name = name
            for group in collections[op["source"]]:
                group.objects.link(obj)
        require(obj.name == name, f"Unexpected name collision {name}")
        if op.get("landmark"):
            obj["landmark_id"] = op["landmark"]
        elif not row["parent"] and stem == "candidate" and name.startswith("R4_"):
            obj["landmark_id"] = landmark(name)
    bpy.context.view_layer.update()
    if stem == "candidate":
        for name, op in write.items():
            shade(scene.objects[name], op, not row["parent"])
    scene["r4_variant"] = row["name"]
    scene["delta_sha256"] = row["sha256"]
    bpy.context.view_layer.update()
    actual = {o.name: signature(o) for o in scene.objects}
    require(set(actual) == before.keys() | write.keys() and len(actual) == len(scene.objects),
            "Duplicate or missing scene object")
    require(all(actual[k] == v for k, v in before.items()), "Unrequested edit")
    if model.get("signature"):
        require(fingerprint(actual) == model["signature"], f"R4 object mismatch in {row['name']}/{stem}")
    return fingerprint(actual)


def structural(scene, stem):
    objects = scene.objects
    if stem == "candidate":
        skip = {"Study • Rear planting"}
        objects = [o for o in objects if not o.name.startswith(DETAIL_ONLY)
                   and not any(c.name in skip for c in o.users_collection)]
    return evaluated_triangles(SimpleNamespace(objects=objects), bpy.context.evaluated_depsgraph_get())


def validate(db, scene, row, stem, preview, expected):
    model = row["models"][stem]
    known = read(db.control(stem, "raw"))
    require(locks(scene) == known["locks"] and scene.unit_settings.scale_length == 1.0, "Camera or scale drift")
    require(scene.get("delta_sha256") == row["sha256"] and len(bpy.data.scenes) == 1,
            f"Wrong saved revision in {scene.name}, {list(bpy.data.scenes.keys())}")
    require(all(not o.is_missing and (not o.data or not o.data.is_missing) for o in scene.objects),
            "Unresolved library dependency")
    require(fingerprint({o.name: signature(o) for o in scene.objects}) == expected, "Output signature mismatch")
    shared = {o.name for o in scene.objects if o.library}
    if preview:
        require(len(shared) == model["reused"] and not shared.intersection(model["write"]),
                "Changed geometry must be local")
        require(all(lib.filepath.startswith("//") for lib in bpy.data.libraries), "Absolute library dependency")
    else:
        require(not bpy.data.libraries and not shared, "Materialized file still depends on a library")
    actual = structural(scene, stem)
    delta = 0.
    if geometry_hash(actual) != model["geometry_sha256"]:
        # A new translation is applied to the object transform in Blender. Host scoring applies
        # the same metres to measured float32 world positions, with one extra rounding step.
        desired = db.arrays(row["name"], stem)
        require(row["parent"] and all(np.array_equal(actual[key], desired[key]) for key in ("names", "ids", "f")),
                "Evaluated geometry differs from scoring geometry")
        delta = float(np.max(np.abs(actual["v"] - desired["v"])))
        require(delta <= 0.0001, f"Scoring geometry differs by {delta} m")
    return dict(signature=expected, linked=len(shared), objects=len(scene.objects), cameras=len(known["locks"]),
                triangles=len(actual["f"]), max_error_m=delta, geometry_sha256=geometry_hash(actual))


def build_scene(db, chain, stem, destination, preview, compare):
    row = chain[-1]
    q = db.control(stem, "blend")
    parent = preview and row["parent"]
    source = (db.folder(parent) / "preview" / (stem + ".blend")) if parent else q
    raw = read(db.control(stem, "raw"))
    if parent:
        prior = read(db.safe(source.parent / "result.json"))
        require(prior["delta"] == chain[-2]["sha256"] and prior["models"][stem]["sha256"] == db.digest(source),
                "Parent preview has changed")
        initial = prior["models"][stem]["signature"]
    else:
        initial = fingerprint(raw["signature"])
    scene = linked(source) if preview else open_file(source)
    require(locks(scene) == raw["locks"] and fingerprint({o.name: signature(o) for o in scene.objects}) == initial,
            "Source object or camera drift")
    for item in (chain[-1:] if preview else chain):
        expected = apply(db, scene, item, stem)
    for library in bpy.data.libraries:
        library.filepath = "//" + os.path.relpath(bpy.path.abspath(library.filepath), destination.parent)
    bpy.context.preferences.filepaths.save_version = 0
    require(not os.path.lexists(destination), f"Existing output {destination}")
    saved = bpy.ops.wm.save_as_mainfile(filepath=str(destination), copy=True, compress=True, relative_remap=False)
    require("FINISHED" in saved, "Blender could not save the preview")
    scene = open_file(destination)
    report = validate(db, scene, row, stem, preview, expected)
    report.update(bytes=destination.stat().st_size, sha256=db.digest(destination))
    if compare:
        original = db.study / row["name"] / (stem + ".blend")
        require(db.digest(original) == row["models"][stem]["reference_sha256"], "Changed historical oracle")
        visual = {o.name: appearance(o) for o in scene.objects}
        ref = open_file(original)
        mismatch = [o.name for o in ref.objects if visual.get(o.name) != appearance(o)]
        require(not mismatch, f"Material, UV or visibility drift ({len(mismatch)}) {mismatch[:12]}")
        report["appearance_checked"] = len(visual)
    print("Verified", row["name"], stem, report, flush=True)
    return report


def main(folder, name, mode, against):
    gpu()
    db = Study()
    chain = db.layers(name)
    row = chain[-1]
    directory = db.safe(folder)
    require(directory.parent == db.folder(name) and directory.name.startswith(".stage-"),
            "Expected temporary incremental work area")
    require(mode in ("preview", "materialized"), "Unexpected bake mode")
    report = dict(delta=row["sha256"], name=name, mode=mode, models={})
    for stem in STEMS:
        path = directory / (stem + ".blend")
        report["models"][stem] = build_scene(db, chain, stem, path, mode == "preview", against == "compare")
    with (directory / "result.json").open("xb") as out:
        out.write(canonical(report) + b"\n")


if __name__ == "__main__":
    main(*sys.argv[sys.argv.index("--") + 1:])
