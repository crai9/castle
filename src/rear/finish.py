"""Recover named solids in the saved revision. Only edit slots and corner data."""

# ruff: noqa: E402
from collections import defaultdict, Counter
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
from study import build, surfaces, masonry
from src.rear import finish_upper, finish_middle, finish_lower
from src.rear.upper.common import MAT_PAVING, MAT_RETAINING, MAT_WALL, MAT_SLATE
from src.rear.foreground import assemble as assembly
from src.rear.mass import xy
from src.rear.geometry.steps import UPPER_FLIGHT

OUT = ROOT / "build/study/rear_finish"
SOURCE = ROOT / "build/study/pass5/revision/pass5.blend"
SPECIAL = {
    "GLASS": masonry.PANE,
    "METAL": masonry.LEAD,
    "WOOD": "STUDY_Hall_Oak",
    "VOID": "Rear_Recess",
}
PREFIX = ("P2Ctx_", "P3_", "P4_", "P5_")


def materials():
    # A few occupied chambers, independent of the brighter path lamps.
    g = surfaces.Graph(bpy.data.materials.new("Rear_WarmGlass"))
    g.link(g.bsdf, "Emission Color", (1.0, 0.46, 0.14, 1.0))
    grain = g.noise(g.node("NewGeometry", -4).outputs["Position"], 2.5)
    g.link(g.bsdf, "Emission Strength", g.scalar("ADD", 0.22, grain))
    g.link(g.bsdf, "IOR", 1.51)
    g.finish((0.064, 0.037, 0.019, 1), 0.24)

    g = surfaces.Graph(bpy.data.materials.new(SPECIAL["VOID"]))
    grain = g.noise(g.node("NewGeometry", -4).outputs["Position"], 4.0)
    g.finish(g.mix(grain, (0.003, 0.003, 0.004, 1), (0.016, 0.013, 0.011, 1)), 0.98)
    # Keep the exact deck silhouette. Use the packed lapped slate height field
    # at the exposed gauge of roofing._courses, with the study's riven grain.
    g = surfaces.Graph(bpy.data.materials.new("Rear_Slate"))
    tex = g.node("TexImage", -4, image=bpy.data.images["Study_Slate"])
    pos = g.node("NewGeometry", -5).outputs["Position"]
    grain = g.noise(g.stretch(pos, (0.77, 0.77, 2.6)), 17.0, 4)
    clouds = g.noise(pos, 0.54, 6)
    tone = g.mix(
        g.spread(clouds, 0.25, 0.73), (0.73, 0.85, 0.94, 1), (1.96, 1.94, 1.79, 1)
    )
    colour = g.mix(1, tex.outputs["Color"], tone, 0, "MULTIPLY")
    g.bump(g.mix(0.13, tex.outputs["Alpha"], grain), 0.034)
    g.finish(colour, 0.65)


def inventory():
    groups = defaultdict(list)
    for factory, bucket, resolve in [
        (assembly.upper_parts, assembly.p3_asm._bucket_name, finish_upper.role),
        (assembly.approach_parts, assembly.p4_asm._p4_bucket_name, finish_middle.role),
        (assembly.foreground_parts, assembly._p5_bucket_name, finish_lower.role),
    ]:
        builder = factory()
        for name, (v, f) in builder.parts.items():
            orig = builder.materials[name]
            groups[bucket(name)].append((name, v, f, orig, resolve(name, orig)))
    return groups


def signature(scene):
    """Hash positions, topology and cameras independently of material slots."""
    h = hashlib.sha256()
    for ob in sorted(scene.objects, key=lambda ob: ob.name):
        if ob.type == "LIGHT":
            continue
        h.update(ob.name.encode())
        h.update(np.asarray(ob.matrix_world, dtype="f").tobytes())
        if ob.type == "CAMERA":
            h.update(
                str(
                    (
                        ob.data.lens,
                        ob.data.shift_x,
                        ob.data.shift_y,
                        ob.data.sensor_width,
                    )
                ).encode()
            )
        if ob.type == "MESH":
            mesh = ob.data
            for seq, key, n, dtype in [
                (mesh.vertices, "co", 3, "f"),
                (mesh.loops, "vertex_index", 1, "i"),
                (mesh.polygons, "loop_total", 1, "i"),
            ]:
                data = np.empty(len(seq) * n, dtype=dtype)
                seq.foreach_get(key, data)
                h.update(data)
    return h.hexdigest()


def map_part(mesh, faces, name, role):
    # Unroll successive horizontal loft edges in metres. One closure seam,
    # even on a many-sided drum. Vertical beds share world Z across solids.
    uv = mesh.uv_layers["Study_Metres"].data
    run = 0.0
    last = None
    for face in faces:
        mat = mesh.materials[face.material_index].name
        if mat not in surfaces.FINISHES:
            continue
        kind = surfaces.FINISHES[mat][0]
        width, height = surfaces.SWATCHES[kind][:2]
        n = face.normal
        pts = [mesh.vertices[i].co for i in face.vertices]
        if mat == MAT_SLATE and 0.001 < n.z < 0.99999:
            u = Vector((-n.y, n.x, 0)).normalized()
            v = n.cross(u)
            origin = min(pts, key=lambda p: p.z)
            for i, p in zip(face.loop_indices, pts):
                uv[i].uv = (p.dot(u) / width, (p - origin).dot(v) / (22 * 0.189))
        elif abs(n.z) < 0.0001 and len(pts) == 4 and abs(pts[0].z - pts[1].z) < 0.0001:
            a, b = pts[:2]
            if last is None or (last - a).length > 0.001:
                run = a.x * 0.64 + a.y * 0.77
            for i, p in zip(face.loop_indices, pts):
                uv[i].uv = (
                    (run + (p - a).dot((b - a).normalized())) / width,
                    p.z / height,
                )
            run += (b - a).length
            last = b


def step_finish(mesh, faces, name):
    """Follow each local stair run, including the two swept flights."""
    # Ramp and deck flags share a continuous metric grid along each run.
    # Use a transverse section away from the mitre for the direction.
    if name.startswith(("LowerSteps_Flag", "LowerShelf_Flag")):
        uv = mesh.uv_layers["Study_Metres"].data
        from src.rear.geometry.traverse import LEFT
        from src.rear.mass import FRAME

        across = Vector(
            (*(LEFT @ FRAME if name.startswith("LowerSteps") else FRAME[1]), 0)
        )
        for face in faces:
            if face.normal.z < 0.98:
                continue
            run = across.cross(face.normal).normalized()
            for i, j in zip(face.loop_indices, face.vertices):
                p = mesh.vertices[j].co
                uv[i].uv = (p.dot(across) / 7.8, p.dot(run) / 7.8)
        return
    if not name.startswith(
        (
            "TerraceSteps_Flag",
            "TerraceSteps_Nose",
            "Retaining_RockToeStep",
            "LowerSteps_HillFlag",
        )
    ):
        return
    for attr in ("Study_Nosing", "Study_Riser"):
        if attr not in mesh.attributes:
            mesh.attributes.new(attr, "FLOAT", "CORNER")
    uv = mesh.uv_layers["Study_Metres"].data
    for face in faces:
        if face.normal.z < 0.999 or len(face.vertices) != 4:
            continue
        points = [mesh.vertices[i].co for i in face.vertices]
        front = {6, 7} if name.startswith("Terrace") else {5, 6}
        start = min(i for f in faces for i in f.vertices)
        front = {start + i for i in front}
        a, b = [p for p, i in zip(points, face.vertices) if i in front]
        along = (b - a).normalized()
        row = round(a.z * 5.4)
        kind = surfaces.FINISHES[mesh.materials[face.material_index].name][0]
        w, h, rows, *_ = surfaces.SWATCHES[kind]
        for other in faces:
            if other.index != face.index and not front.issubset(other.vertices):
                continue
            for i, j in zip(other.loop_indices, other.vertices):
                p = mesh.vertices[j].co
                down = a.z - p.z
                dist = (p - a).cross(along).length
                mesh.attributes["Study_Nosing"].data[i].value = 1 - dist / 0.11
                mesh.attributes["Study_Riser"].data[i].value = down
                if (
                    mesh.materials[other.material_index].name
                    == mesh.materials[face.material_index].name
                ):
                    uv[i].uv = (
                        p.dot(along) / w,
                        (row + 0.35) / rows
                        + (dist if other.index == face.index else -down) / h,
                    )


def bell_metal(obj):
    """Weathered bronze on the casting, burnished edges on raised mouldings."""
    mesh = obj.data
    assert len(mesh.materials) == 1 and mesh.materials[0].name == masonry.LEAD
    for name, dark, bright, rough, metallic in (
        ("Rear_CastBell", (0.08, 0.047, 0.027, 1), (0.28, 0.21, 0.11, 1), 0.42, 0.72),
        ("Rear_BellLip", (0.33, 0.20, 0.077, 1), (0.64, 0.47, 0.21, 1), 0.29, 0.81),
    ):
        material = bpy.data.materials.new(name)
        g = surfaces.Graph(material)
        grain = g.noise(g.node("NewGeometry", -4).outputs["Position"], 9.0, 4)
        g.bump(grain, 0.005)
        g.finish(g.mix(g.spread(grain, 0.3, 0.7), dark, bright), rough, metallic)
        mesh.materials.append(material)

    for face in mesh.polygons:
        x, y, z = obj.matrix_world @ face.center
        radius = np.hypot(x - 65, y - 16)
        if radius < 0.35:
            continue  # Keep the darker clapper and spindle.
        polished = (radius > 1.68 and z < 112.58) or (
            radius > 1 and (112.69 < z < 112.77 or 114.54 < z < 114.78)
        )
        face.material_index = 2 if polished else 1


def finish(scene, out=OUT):
    groups = inventory()
    assert set(groups) == {o.name for o in scene.objects if o.name.startswith(PREFIX)}
    materials()
    bell_metal(scene.objects["Rear_Bell"])
    audit = {}
    for key, parts in groups.items():
        ob = scene.objects[key]
        mesh = ob.data
        actual = np.empty(len(mesh.vertices) * 3, dtype="f")
        mesh.vertices.foreach_get("co", actual)
        np.testing.assert_array_equal(
            actual, np.vstack([p[1] for p in parts]).astype("f").ravel()
        )
        offset = base = 0
        ranges = []
        counts = Counter()
        for name, v, f, orig, role in parts:
            faces = mesh.polygons[offset : offset + len(f)]
            offset += len(f)
            for face, indices in zip(faces, f):
                assert list(face.vertices) == [base + i for i in indices], (key, name)
                assert mesh.materials[face.material_index].name == orig, (
                    key,
                    name,
                    orig,
                    mesh.materials[face.material_index].name,
                )
                mat = SPECIAL.get(role, role)
                if role == MAT_SLATE and abs(face.normal.z) < 0.0001:
                    mat = MAT_WALL
                if (
                    role == MAT_PAVING
                    and face.normal.z < 0.7
                    and (
                        np.ptp(v[list(indices), 2]) > 0.4
                        or name.startswith(("LowerShelf_", "LowerSteps_"))
                    )
                ):
                    mat = MAT_RETAINING
                if mat not in mesh.materials:
                    mesh.materials.append(bpy.data.materials[mat])
                face.material_index = mesh.materials.find(mat)
                counts["Rear_Slate" if mat == MAT_SLATE else mat] += 1
            base += len(v)
            ranges.append((faces, name, role))
        assert offset == len(mesh.polygons)
        if key == "P3_GardenArcadeRear":
            ob["study_patina"] = 1.0
        surfaces.project(ob)
        for faces, name, role in ranges:
            if role in surfaces.FINISHES:
                map_part(mesh, faces, name, role)
                step_finish(mesh, faces, name)
        if MAT_SLATE in mesh.materials:
            mesh.materials[mesh.materials.find(MAT_SLATE)] = bpy.data.materials[
                "Rear_Slate"
            ]
        for idx in reversed(range(len(mesh.materials))):
            if not any(p.material_index == idx for p in mesh.polygons):
                mesh.materials.pop(index=idx)
        audit[key] = {"solids": len(parts), "faces": dict(counts)}
    (out / "parts.json").write_text(json.dumps(audit, indent=2))


def views():
    s, d, z = UPPER_FLIGHT[-1]
    bend = assembly.p4_road.ROAD_CENTRELINE[41]
    lp = assembly.descent.LOWER_FLIGHT
    return {
        "lantern": ([70, 207, 99], [0, 139, 94], 23),
        "middle": ([123, 207, 93], [62, 125, 72], 32),
        "roofs": ([33, 98, 123], [62, 77, 84], 38),
        "join": ([-48, 66, 115], [4, 123, 80], 35),
        "terraces": ([53, 190, 83], [12, 146, 71], 45),
        "slates": ([19, 148, 137], [6, 130, 125], 42),
        "road": ([*xy(*bend[:2]), bend[2] + 1.65], [85, 44, 75], 22),
        "stair": ([*xy(s, d), z + 1.65], [*xy(33, 206), 65.3], 19),
        "walk": ([*xy(-24, 171.05), 51.65], [*xy(-6, 170.5), 55], 21),
        "descent": (
            [*xy(*lp[-1, :2]), lp[-1, 2] + 1.65],
            [*xy(*lp[0, :2]), lp[0, 2] + 0.65],
            25,
        ),
        "gate": ([*xy(-22, 152), 53.4615 + 1.65], [*xy(-18, 172), 63], 22),
    }


def render(scene, names, preview, out=OUT, scale=1.0):
    build.configure_render_engine(scene, "CYCLES", 4 if preview else 16)
    scene.render.use_persistent_data = True
    cam = bpy.data.objects.new(
        "Rear inspection", bpy.data.cameras.new("Rear inspection")
    )
    scene.collection.objects.link(cam)
    previous = None
    for name in names:
        overcast = name in (
            "A",
            "B",
            "walk",
            "middle",
            "gate",
            "lantern",
            "terraces",
            "stair",
            "descent",
            "below",
            "road",
            "roofs",
            "slates",
        )
        if previous != overcast:
            build.view(scene, "below" if overcast else "above", 1)
            previous = overcast
        scene.cycles.samples = (
            4 if preview else (12 if name in ("A", "B", "above", "below") else 16)
        )
        if name in ("A", "B"):
            scene.camera = scene.objects["CAM_REAR_" + name]
            w, h = 6356, 3256
        elif name in ("above", "below"):
            build.view(scene, name, 1)
            w, h = scene.render.resolution_x, scene.render.resolution_y
        else:
            p, q, lens = views()[name]
            cam.location = p
            cam.rotation_euler = (
                (Vector(q) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
            )
            cam.data.lens = lens
            cam.data.clip_end = 2000
            scene.camera = cam
            w, h = 1920, 1080
        if preview:
            w, h = 640, round(h * 640 / w)
        scene.render.resolution_x = round(w * scale)
        scene.render.resolution_y = round(h * scale)
        scene.render.filepath = str(
            out / (("test_" if preview else "") + name + ".png")
        )
        bpy.ops.render.render(write_still=True)


def verify(scene):
    """Check saved assignments, metric beds, slate pitch and rear contacts."""
    from src.rear.approach import belfry

    belfry.verify(scene)
    parts = json.loads((OUT / "parts.json").read_text())
    assert set(parts) == {ob.name for ob in scene.objects if ob.name.startswith(PREFIX)}
    stats = Counter()
    for key, record in parts.items():
        mesh = scene.objects[key].data
        counts = Counter()
        for mat in mesh.materials:
            assert mat and mat.node_tree and len(mat.node_tree.nodes) > 2, (key, mat)
        for face in mesh.polygons:
            mat = mesh.materials[face.material_index].name
            counts[mat] += 1
            slate = mat == "Rear_Slate"
            if mat not in surfaces.FINISHES and not slate:
                continue
            layer = mesh.uv_layers["Study_Metres"]
            assert layer.active_render
            uv = [layer.data[i].uv for i in face.loop_indices]
            assert all(np.isfinite(x) for pair in uv for x in pair)
            if face.area < 1e-6:
                continue
            if slate and 0.001 < face.normal.z < 0.99999:
                pitch = Vector((0, 0, 1)) - face.normal * face.normal.z
                axis = pitch.normalized()
                pts = [mesh.vertices[i].co for i in face.vertices]
                for p, t in zip(pts, uv):
                    assert (
                        abs((p - pts[0]).dot(axis) - (t.y - uv[0].y) * 22 * 0.189)
                        < 0.001
                    ), key
                stats["slopes"] += 1
            elif mat in (MAT_WALL, MAT_RETAINING) and abs(face.normal.z) < 0.0001:
                for i, t in zip(face.vertices, uv):
                    assert abs(mesh.vertices[i].co.z - t.y * 6) < 0.025, (
                        key,
                        face.index,
                    )
                stats["walls"] += 1
            stats["mapped_faces"] += 1
        assert counts == record["faces"], (key, counts, record)
        stats["solids"] += record["solids"]
    assert stats["slopes"] and stats["walls"]
    print("Reopened finishes", stats, flush=True)
    omit = (
        "FOL_",
        "STUDY_Foliage_",
        "STUDY_Ground_ValleyCanopy",
        "STUDY_ValleyAir",
        "STUDY_Slate_",
        "STUDY_Ascent_FOL_",
    )
    objects = [o for o in scene.objects if not o.name.startswith(omit)]
    data = assembly.evaluated_triangles(
        assembly.SimpleNamespace(objects=objects), bpy.context.evaluated_depsgraph_get()
    )
    assembly.p3_asm.write_json(OUT / "probes.json", assembly.probes(data, "revision"))
    assert json.loads((OUT / "probes.json").read_text()) == json.loads(
        (SOURCE.parent / "probes.json").read_text()
    )
    assembly.p3_asm.write_json(
        OUT / "coverage.json",
        dict(stats, meshes=len(parts), geometry=scene["rear_geometry"]),
    )
    sys.argv.append("--geometry-only")
    assembly.check.main()


def main(args):
    scene = bpy.context.scene
    OUT.mkdir(exist_ok=True)
    if args[0] == "build":
        assert Path(bpy.data.filepath) == SOURCE
        digest = signature(scene)
        finish(scene)
        assert signature(scene) == digest
        scene["rear_geometry"] = digest
        scene.render.filepath = "//A.png"
        build.lights(scene, True)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(
            filepath=str(OUT / "rear_finish.blend"), compress=True
        )
        args = args[1:]
    if args:
        assert scene["rear_geometry"] == signature(scene)
        if args[0] == "verify":
            verify(scene)
        else:
            render(scene, args[1:], args[0] == "preview")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1 :])
