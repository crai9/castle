"""Reopen a study, verify it and draw the structural edges on both native plates."""
# ruff: noqa: E402 -- Blender scripts must add the project packages to sys.path.

import gc
import hashlib
import json
from pathlib import Path
import struct
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from greybox.build_greybox import build_reference_overlay_composite
from greybox.plate_visibility import evaluated_triangles
from study.build import SPEC, CAMERAS
from study import portal, provenance
from verify import audit_phase1 as audit


def structure_overlays(scene, out):
    """Show architectural edges without foliage, single slate laps or the air boundary."""
    excluded = [
        o
        for o in scene.objects
        if not o.hide_render
        and (
            o.name.startswith(("STUDY_Foliage_", "STUDY_Ground_ValleyCanopy", "FOL_"))
            or o.name == "STUDY_ValleyAir"
            or o.name.startswith("STUDY_Slate_")
        )
    ]
    try:
        for o in excluded:
            o.hide_render = True
        bpy.context.view_layer.update()
        tri = evaluated_triangles(scene, bpy.context.evaluated_depsgraph_get())
        for name, camera in CAMERAS.items():
            build_reference_overlay_composite(
                ROOT / camera["reference_image"],
                out / f"{name}_edges.png",
                bpy.data.objects[camera["id"]],
                tri,
            )
    finally:
        for o in excluded:
            o.hide_render = False


def check_images(out):
    files = {}
    built = Path(bpy.data.filepath).stat().st_mtime_ns
    for name, camera in CAMERAS.items():
        for suffix in ("", "_edges"):
            path = out / f"{name}{suffix}.png"
            size = None
            if path.is_file():
                with path.open("rb") as stream:
                    header = stream.read(24)
                if header.startswith(b"\x89PNG\r\n\x1a\n") and len(header) == 24:
                    size = list(struct.unpack(">II", header[16:]))
            fresh = path.is_file() and path.stat().st_mtime_ns >= built
            files[path.name] = {
                "size": size,
                "fresh": fresh,
                "passed": fresh and size == camera["resolution_px"],
            }
    return {"files": files, "passed": all(f["passed"] for f in files.values())}


def meadow_roots():
    """Reproject the planting anchors against the two previously missed root bands."""
    from mathutils import Vector

    inventory = json.loads((ROOT / "specs/phase1/below_trees.json").read_text())
    cam = bpy.data.objects[inventory["camera_id"]]
    w, h = inventory["resolution_px"]
    matrix = (
        cam.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(), x=w, y=h)
        @ cam.matrix_world.inverted()
    )
    terrain = bpy.data.objects["TER_MainCliffCampus"]
    rows = {}
    for target in inventory["trees"]:
        key = target["id"]
        if key not in {"T01", "T02", "T04", "T05", "T06", "T07"}:
            continue
        trunk = bpy.data.objects["FOL_Tree_" + key + "_Trunk"]
        vertices = [trunk.matrix_world @ v.co for v in trunk.data.vertices]
        x, y = [sum(axis) / len(axis) for axis in list(zip(*vertices))[:2]]
        z = min(v.z for v in vertices) + 1.80
        hit, p, _, _ = terrain.ray_cast((x, y, 100), (0, 0, -1))
        v = matrix @ Vector((x, y, z, 1))
        projection = [(1 + v.x / v.w) * w / 2, (1 - v.y / v.w) * h / 2]
        errors = [abs(a - b) for a, b in zip(projection, target["root_px"])]
        rows[key] = {
            "target_px": target["root_px"],
            "projected_px": [round(n, 2) for n in projection],
            "height_m": round(z, 3),
            "support_delta_m": round(z - p.z, 4) if hit else None,
            "in_band": all(
                d <= bound for d, bound in zip(errors, target["root_uncertainty_px"])
            ),
        }
    return {
        "passed": len(rows) == 6
        and all(v["in_band"] for v in rows.values())
        and all(
            rows[k]["support_delta_m"] is not None
            and abs(rows[k]["support_delta_m"]) < 0.01
            for k in ("T01", "T02")
        ),
        "anchors": rows,
    }


def exterior_joins(rc, layers, *, east_translation=(0.0, 0.0, 0.0)):
    """Probe the ramp and east lancets, keeping promotion checks at the approved sites.

    A placement study may provide the measured translation of the two east
    lanterns. Both the obstruction ray and the local material ray must follow
    the same window. The lower ramp stays in world space.
    """
    hits = {}
    if "ascent" in layers:
        # A terrain quad broke through the paved edge just inside the first kerb.
        origin = Vector((13.801, -88.863, 15))
        _, _, _, _, name, _ = rc.ray_cast(origin, Vector((0, 0, -1)), 2)
        hits["lower_ramp"] = {
            "first_surface": name,
            "passed": name == "STR_AscentWalkway_Lower",
        }
    if "skyline" in layers:
        # A misplaced taper can bury the glazed surrounds inside an intact
        # tower. Look through the middle of each south-facing lancet using the
        # shared promoted east-tower positions (1:1 world metres).
        from greybox import promoted_layout as pl

        probes = (
            ("cone", pl.EAST_CONICAL_XY[0], pl.EAST_CONICAL_XY[1] - 6.0, 79.30),
            ("spire", pl.EAST_SPIRE_XY[0], pl.EAST_SPIRE_XY[1] - 6.0, 85.40),
        )
        for tower, x, y, z in probes:
            ray = Vector((0, 1, 0))
            origin = Vector((x, y, z)) + Vector(east_translation)
            _, _, _, _, name, _ = rc.ray_cast(origin, ray, 8)
            material = None
            if name == "STUDY_Skyline_EastLanterns":
                obj = bpy.data.objects[name]
                ok, _, _, face = obj.ray_cast(obj.matrix_world.inverted() @ origin, ray)
                if ok:
                    material = obj.data.materials[obj.data.polygons[face].material_index].name
            hits[tower] = {
                "first_surface": name,
                "material": material,
                "passed": material == "MAT_Greybox_Glass_Window",
            }
    return {"passed": all(hit["passed"] for hit in hits.values()), "probes": hits}


def main():
    scene = bpy.context.scene
    if not scene.get("study_source"):
        raise RuntimeError("Open the generated castle_study.blend")
    out = Path(bpy.data.filepath).parent
    layers = scene["study_layers"].split(",")
    base = ROOT / "build/castle_greybox.blend"
    gates = {}
    gates["checkpoint"] = {
        "passed": hashlib.sha256(base.read_bytes()).hexdigest() == scene["study_source"]
        and hashlib.sha256((ROOT / "specs/masterplan.json").read_bytes()).hexdigest()
        == scene["study_spec"]
        and scene.get("study_model") == provenance.model(layers)
    }
    swatches = sorted(
        img.name
        for img in bpy.data.images
        if img.name.startswith(("Study_", "STUDY_")) and img.packed_file
    )
    expected = {"Study_Ashlar", "Study_Slate", "Study_Flags", "Study_Freestone"}
    if {"ground", "foliage"}.intersection(layers):
        expected.add("STUDY_Foliage_Bough")
    gates["packed_images"] = {"passed": expected <= set(swatches), "images": swatches}
    gates["mesh"] = audit.audit_gate1_mesh_hygiene(SPEC)
    rc = audit.SceneRaycaster(exclude_humans=True)
    gates["route"] = audit.audit_gate2_walkthrough(SPEC, rc)
    gates["sockets"] = audit.audit_gate3_interior_sockets(SPEC, rc)
    gates["exterior_joins"] = exterior_joins(rc, layers)
    if "ascent" in layers:
        gates["meadow_roots"] = meadow_roots()
    if "hall" in layers:
        gates["west_approach"] = portal.check(rc)
    del rc
    gc.collect()
    gates["cameras_and_phase1_renders"] = audit.audit_gate4_cameras_and_renders(SPEC)
    if "--geometry-only" not in sys.argv:
        structure_overlays(scene, out)
        gates["study_renders"] = check_images(out)
    card_objects = [o for o in scene.objects if o.get("foliage_cards")]
    report = {
        "overall_pass": all(gate["passed"] for gate in gates.values()),
        "blender": bpy.app.version_string,
        "base_sha256": scene["study_source"],
        "masterplan_sha256": scene["study_spec"],
        "layers": layers,
        "model_sha256": scene.get("study_model"),
        "verification_sha256": provenance.verification(),
        "leaf_quads": sum(len(o.data.polygons) for o in card_objects),
        "roof_slates": sum(o.get("slate_count", 0) for o in scene.objects),
        "gates": gates,
    }
    (out / "checks.json").write_text(json.dumps(report, indent=2) + "\n")
    print("Study checks", {name: gate["passed"] for name, gate in gates.items()})
    if not report["overall_pass"]:
        raise RuntimeError(f"Read {out / 'checks.json'} for failing checks")


if __name__ == "__main__":
    main()
