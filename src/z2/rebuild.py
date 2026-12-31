"""Independent Z2 materialization. Requires the private, one-revision checkout."""
import hashlib
import gc
import os
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
import numpy as np

# ruff: noqa: E402
# Blender needs the project path before importing local modules.
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.z2.reference import REVISION, inventory
from src.incremental import blender as replay
from src.incremental.store import STEMS, Study, canonical, fingerprint, geometry_hash, read, require
from src.verify import audit_phase1 as audit

MODEL = ROOT / "model"
OUT = MODEL / "Z2"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


class Inputs:
    get = Study.get

    def pool(self, key):
        require(len(key) == 64 and all(c in '0123456789abcdef' for c in key), "Bad mesh key")
        return ROOT / "data/objects" / (key + ".npz")


def validate_objects(scene, expected):
    actual = inventory(scene)
    require(actual.keys() == expected.keys(), "Object names changed")
    worst = 0.
    for name, item in actual.items():
        control = expected[name]
        matrix = np.array(item.pop("matrix"))
        require(item == {k: v for k, v in control.items() if k != "matrix"},
                f"Mesh, materials, UV, visibility or light changed: {name}")
        difference = matrix - control["matrix"]
        if np.any(difference):
            obj = scene.objects[name]
            # The norm of this affine difference is bounded by its maximum at a box corner.
            corners = np.array(obj.bound_box) if obj.type == "MESH" else np.eye(3)
            error = np.linalg.norm(corners @ difference[:3, :3].T + difference[:3, 3], axis=1).max()
            require(error <= 0.0001 and np.max(abs(difference[:3, :3])) < 1e-6,
                    f"Transform changed: {name} {error}")
            worst = max(worst, float(error))
    return worst


def verify_cameras(scene, expected):
    cameras = replay.locks(scene)
    require(cameras.keys() == expected.keys(), "Camera set changed")
    for name, lock in cameras.items():
        ref = expected[name]
        require(lock[:-1] == ref[:-1] and np.allclose(lock[-1], ref[-1], rtol=0, atol=1e-6),
                "Camera drift: " + name)
    return len(cameras)


def compiled_channels(scene, stem):
    # Pins are computed from Q + edits in compile.py on the reference machine.
    # Windows and Apple Silicon can round matrix inversion and UV projection differently.
    worst = 0.
    with np.load(ROOT / "data" / (stem + ".npz"), allow_pickle=False) as arrays:
        for key, values in arrays.items():
            channel, name = key.split(":", 1)
            mesh = scene.objects[name].data
            if channel == "co":
                data = mesh.vertices
                local = replay.fetch(data, "co", 3, "f")
                error = float(np.max(abs(local - values)))
                require(error < .0001, f"Local geometry mismatch {name}: {error}")
                worst = max(worst, error)
            else:
                require(channel == "uv", "Unknown channel")
                data = mesh.uv_layers["Study_Metres"].data
            data.foreach_set(channel, values)
            mesh.update()
    bpy.context.view_layer.update()
    return worst


def rebuild(row, stem, control):
    model = row["models"][stem]
    path = MODEL / "inputs/Q" / (stem + ".blend")
    require(digest(path) == model["base_sha256"] and model["reference_sha256"] == control["original"],
            "Wrong base or comparison")
    scene = replay.open_file(path)
    require(not bpy.data.libraries and scene.unit_settings.scale_length == 1., "Incorrect Q scene")
    verify_cameras(scene, control["locks"])
    # A matrix can round differently on a second architecture. Compare each local mesh,
    # appearance and bounded world displacement independently after reopening below.
    ops = {**row, "models": {stem: {**model, "signature": None}}}
    replay.apply(Inputs(), scene, ops, stem)
    rounding = compiled_channels(scene, stem)
    signature = fingerprint({o.name: replay.signature(o) for o in scene.objects})
    dest = OUT / (stem + ".blend")
    bpy.context.preferences.filepaths.save_version = 0
    require(not os.path.lexists(dest), "Output already exists")
    require("FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(dest), copy=True, compress=True,
                                                      relative_remap=False), "Save failed")
    scene = replay.open_file(dest)
    require(not bpy.data.libraries and len(bpy.data.scenes) == 1 and scene.unit_settings.scale_length == 1.
            and scene["delta_sha256"] == REVISION and not any(o.is_missing for o in scene.objects),
            "Incomplete saved scene")
    require(fingerprint({o.name: replay.signature(o) for o in scene.objects}) == signature,
            "Saved mesh or transform changed")
    worst = validate_objects(scene, control["objects"])
    cameras = verify_cameras(scene, control["locks"])
    geo = replay.structural(scene, stem)
    triangles = len(geo["f"])
    structural = geometry_hash(geo)
    # Native BLAS, Blender transforms and polygon tessellation can vary across CPUs.
    # Polygon loops, vertices and appearance have already been checked independently.
    # Check every evaluated vertex here, recording any change in triangle indices.
    with np.load(ROOT / "data" / (stem + "-check.npz"), allow_pickle=False) as ref:
        require(triangles == control["triangles"] and np.array_equal(geo["names"], ref["names"])
                and np.array_equal(geo["ids"], ref["ids"]) and geo["v"].shape == ref["v"].shape,
                "Changed structural inventory")
        error = float(np.linalg.norm(geo["v"].astype(float) - ref["v"], axis=1).max())
        same_faces = hashlib.sha256(geo["f"].tobytes()).hexdigest() == str(ref["faces"])
        require(error <= .0001, f"Structural drift {stem}: {error} m")
        require(sys.platform == "win32" or structural == model["geometry_sha256"],
                "Reference platform structural mismatch")
    del geo
    spec = read(ROOT / "specs/masterplan.json")
    rc = audit.SceneRaycaster(exclude_humans=True)
    walk = audit.audit_gate2_walkthrough(spec, rc)
    sockets = audit.audit_gate3_interior_sockets(spec, rc)
    del rc
    gc.collect()
    require(walk["passed"] and walk["samples_checked"] == 825 and sockets["passed"]
            and sockets["sockets_passed"] == 9 and sockets["interior_volumes_count"] == 7, "Route failure")
    with (OUT / (stem + "-walk.json")).open("xb") as out:
        out.write(canonical(dict(route=walk, sockets=sockets)))
    result = dict(sha256=digest(dest), base=model["base_sha256"], original=control["original"],
                  geometry=structural, exact_triangles=same_faces, max_world_error_m=error,
                  signature=signature, exact_signature=signature == model["signature"],
                  objects=len(scene.objects), max_transform_error_m=worst, local_roundoff_m=rounding, triangles=triangles,
                  locks=cameras, walk=825, sockets=9, reserves=7)
    print("REOPENED", stem, result, flush=True)
    return result


def inspect(stem, expected):
    path = MODEL / "review/linked" / ("Z2-" + stem + "-link.blend")
    replay.open_file(path)
    require(len(bpy.data.libraries) == 1 and
            Path(bpy.path.abspath(bpy.data.libraries[0].filepath)).resolve() == OUT / (stem + ".blend"),
            "Camera library did not resolve to rebuilt model")
    deck = read(ROOT / "data/poses.json")
    require(len(deck) == 28 and not any(o.is_missing for o in bpy.data.objects), "Missing views or objects")
    worst, count = 0., 0
    for key, v in deck.items():
        scene = bpy.data.scenes[v["name"]]
        bpy.context.window.scene = scene
        cam = scene.camera
        require(cam.name == v["id"] and set(scene.objects.keys()) == set(expected) | {cam.name},
                "Wrong model in " + key)
        if v["with_background"]:
            image = cam.data.background_images[0].image
            require(list(image.size) == v["size"] and
                    Path(bpy.path.abspath(image.filepath)).resolve() == MODEL / "inputs/ref" / v["source"]
                    and digest(MODEL / "inputs/ref" / v["source"]) == v["sha256"], "Missing reference " + key)
        bpy.context.view_layer.update()
        w, h = v["size"]
        for uv, point in v["checks"]:
            x, y, depth = world_to_camera_view(scene, cam, Vector(point))
            error = float(np.linalg.norm(np.array([x*w, (1-y)*h]) - uv))
            require(depth > 0 and error < .01, f"Projection {key} changed by {error} px")
            worst = max(worst, error)
            count += 1
    require(count == 420, "Incomplete projection controls")
    return dict(views=len(deck), checks=count, max_error_px=worst)


def main():
    require(bpy.app.version == (5, 3, 1) and bpy.app.build_hash == b"6dba84d904e6", "Wrong Blender build")
    if sys.platform == "win32":
        import msvcrt
        lock = (ROOT.parent.parent / "render.lock").open("a+b")
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
    report = dict(revision=REVISION, platform=sys.platform, blender=bpy.app.version_string,
                  build=bpy.app.build_hash.decode(), device=replay.gpu(), models={})
    require(not os.path.lexists(OUT), "Use a clean checkout without model/Z2")
    index = ROOT / "inputs.json"
    for name, pin in read(index).items():
        path = ROOT / name
        require(path.resolve() == path and path.is_relative_to(ROOT) and digest(path) == pin,
                "Missing or changed input " + name)
    report["inputs"] = digest(index)
    row = read(ROOT / "data/delta.json")
    pin = row.pop("sha256")
    require(pin == REVISION == fingerprint(row) and row["name"] == "Z2" and not row["parent"], "Wrong Z2")
    row["sha256"] = pin
    original = read(ROOT / "data/original.json")
    require(original["revision"] == pin, "Wrong original inventory")
    OUT.mkdir()
    for stem in STEMS:
        report["models"][stem] = rebuild(row, stem, original["models"][stem])
    for stem in STEMS:
        report["models"][stem]["inspection"] = inspect(stem, original["models"][stem]["objects"])
    with (OUT / "verified.json").open("xb") as f:
        f.write(canonical(report))
    print("VERIFIED Z2", report["device"], flush=True)


if __name__ == "__main__":
    main()
