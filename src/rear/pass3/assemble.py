"""Build, reopen, verify and probe isolated Pass 3 scenes in Blender.

Starts from build/study/rear/rear.blend (read-only), keeps the authoritative greybox,
existing detailed study and Pass 2 alternatives completely untouched, and writes
Pass 3 variants under build/study/pass3/{refined,groundA}/pass3.blend.
"""

# ruff: noqa: E402 -- Blender loads the project modules from this checkout.
from collections import defaultdict
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from greybox.plate_visibility import evaluated_triangles
from study import check
from src.rear import fronts, shelves
from src.rear.mass import Masses, xy
from src.rear.pass3.common import (
    DEST,
    MAT_WALL,
    ShellBuilder,
    point,
    rect_ring,
)
from src.rear.pass3 import block, gallery, terrain, towers

SOURCE = ROOT / "build/study/rear/rear.blend"

# Bucket fine architectural parts into clean, logical multi-material Blender objects.
# Keeps named landmarks (caps, ridges, stair, rock solids) individually inspectable
# in projections.csv and scene trees while keeping object counts clean and fast.
BUCKET_RULES = [
    ("HighRidge", "P3_HighRidge"),
    ("HighLeftRidge", "P3_HighLeftRidge"),
    ("GardenArcadeRear", "P3_GardenArcadeRear"),
    ("HighRange", "P3_HighRange"),
    ("HighLanternCap", "P3_HighLanternCap"),
    ("HighLantern", "P3_HighLantern"),
    ("HighConeCap", "P3_HighConeCap"),
    ("HighCone", "P3_HighCone"),
    ("HighFarPeakCap", "P3_HighFarPeakCap"),
    ("HighFarPeak", "P3_HighFarPeak"),
    ("HighNeedleCap", "P3_HighNeedleCap"),
    ("HighNeedle", "P3_HighNeedle"),
    ("HighBlock_Outshot", "P3_HighBlockOutshot"),
    ("HighBlock_CragTurret", "P3_HighBlockOutshot"),
    ("HighBlock", "P3_HighBlock"),
    ("RockSlabShoulder", "P3_RockSlabShoulder"),
    ("RockHill", "P3_RockHill"),
    ("RockCrag", "P3_RockCrags"),
    ("RockUpperBend", "P3_RockUpperBend"),
    ("RockStepFoot", "P3_RockStepFoot"),
    ("TerraceSteps", "P3_TerraceSteps"),
    ("UpperLanding", "P3_UpperLanding"),
    ("Intermediate", "P3_IntermediateCourtyard"),
    ("NWLanding", "P3_NWLanding"),
    ("NWApron", "P3_NWLanding"),
    ("Retaining", "P3_RetainingWalls"),
    ("Ctx_Rock", "P3_Ctx_Rock"),
    ("Ctx_ApproachRoad", "P3_Ctx_ApproachRoad"),
    ("Ctx_LowerSteps", "P3_Ctx_LowerSteps"),
    ("Ctx_LowerShelf", "P3_Ctx_LowerShelf"),
    ("Ctx_LowerRetaining", "P3_Ctx_LowerRetaining"),
]


def _bucket_name(part_name):
    for prefix, bucket in BUCKET_RULES:
        if part_name.startswith(prefix):
            return bucket
    return "P3_" + part_name


def write_json(path, record):
    path.write_text(
        json.dumps(record, indent=2, default=lambda a: np.asarray(a).round(5).tolist())
        + "\n"
    )


def _apply_altB_cuts(scene):
    """Apply Alternative B's plateau slab cut (-14 m) and arcade footing cut (+65 m)."""
    slab = scene.objects["STR_CampusPlateauSlabs"]
    wall = [
        p
        for p in slab.data.polygons
        if all(
            abs((slab.matrix_world @ slab.data.vertices[i].co).y - 66.0) < 0.001
            for i in p.vertices
        )
        and (slab.matrix_world @ p.center).x > 0
    ]
    ids = {i for p in wall for i in p.vertices}
    assert len(ids) == 4, f"Expected 4 northern slab vertices, found {len(ids)}"
    for i in ids:
        slab.data.vertices[i].co.y -= 14.0
    slab.data.update()

    arcade = scene.objects["STUDY_Range_GardenArcade"]
    foot = [v for v in arcade.data.vertices if (arcade.matrix_world @ v.co).z < 0.0]
    assert len(foot) == 68, f"Expected 68 deep arcade footing vertices, found {len(foot)}"
    for v in foot:
        v.co.z += 65.0
    arcade.data.update()


def _create_merged_object(name, items, collection):
    """Build one multi-material Blender mesh object from a list of (v, faces, mat_name)."""
    verts = []
    faces = []
    face_mats = []
    mat_slots = []
    mat_index = {}

    offset = 0
    for v, f, mat_name in items:
        if mat_name not in mat_index:
            mat_index[mat_name] = len(mat_slots)
            mat_slots.append(mat_name)
        m_idx = mat_index[mat_name]
        verts.extend(v.tolist())
        for poly in f:
            faces.append(tuple(i + offset for i in poly))
            face_mats.append(m_idx)
        offset += len(v)

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    for mat_name in mat_slots:
        mat = bpy.data.materials.get(mat_name) or bpy.data.materials.get(MAT_WALL)
        mesh.materials.append(mat)
    for poly, m_idx in zip(mesh.polygons, face_mats):
        poly.material_index = m_idx
    mesh.update()
    assert not mesh.validate(), f"Mesh validation failed on {name}"
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    return obj


def _add_pass2_context(scene):
    """Retain Pass 2 left approach, middle roofs & foreground enclosure as toggleable context."""
    ctx_col = bpy.data.collections.new("Rear • Pass 2 • Context")
    scene.collection.children.link(ctx_col)
    m = Masses()
    fronts.build(m, "A")
    mat_wall = bpy.data.materials.get(MAT_WALL)
    mat_slate = bpy.data.materials.get("MAT_Greybox_Roof_Slate")
    for name, (v, f) in m.parts.items():
        mesh = bpy.data.meshes.new("P2Ctx_" + name)
        mesh.from_pydata(v.tolist(), [], f)
        is_roof = name.endswith(("Roof", "Cap", "Peak"))
        if is_roof and mat_slate:
            mesh.materials.append(mat_slate)
        elif mat_wall:
            mesh.materials.append(mat_wall)
        mesh.update()
        assert not mesh.validate(), f"Context mesh failed: {name}"
        obj = bpy.data.objects.new(mesh.name, mesh)
        ctx_col.objects.link(obj)


def assemble(scene, variant, out):
    """Assemble Pass 3 variant ('refined' or 'groundA') in the open rear.blend copy."""
    ground_mode = "refined" if variant == "refined" else "altA"
    if ground_mode == "refined":
        _apply_altB_cuts(scene)

    b = ShellBuilder()
    gallery.build(b)
    towers.build(b)
    block.build(b)
    terrain.build(b, ground_mode=ground_mode, include_context=True)

    # Organize into module collections for clean inspection in Blender
    cols = {}
    for gname in ("HighRange", "Towers", "RightBlock", "Terrain", "Context"):
        c = bpy.data.collections.new(f"Rear • Pass 3 • {gname}")
        scene.collection.children.link(c)
        cols[gname] = c

    buckets = defaultdict(list)
    bucket_group = {}
    for part_name, (v, f) in b.parts.items():
        bname = _bucket_name(part_name)
        buckets[bname].append((v, f, b.materials[part_name]))
        bucket_group.setdefault(bname, b.groups[part_name])

    for bname, items in sorted(buckets.items()):
        _create_merged_object(bname, items, cols[bucket_group[bname]])

    _add_pass2_context(scene)

    write_json(out / "dimensions.json", b.dimensions)
    scene["pass3_variant"] = variant
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version = 0
    blend_path = out / "pass3.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path), copy=True, compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    assert bpy.context.scene["pass3_variant"] == variant


def _poly_dist(p, q):
    def d1(a_, b_):
        edge = np.roll(b_, 1, axis=0) - b_
        t = np.sum((a_[:, None] - b_) * edge, axis=-1) / np.sum(edge * edge, axis=-1)
        return float(
            np.linalg.norm(a_[:, None] - b_ - edge * t.clip(0, 1)[:, :, None], axis=-1).min()
        )
    return min(d1(p, q), d1(q, p))


def probes(data, variant):
    """Run foundation, terrain support, stair, courtyard, doorway and lantern clearance probes."""
    names = data["names"]
    ground = np.array(
        [
            s.startswith(("TER_", "P3_Rock", "P3_Ctx_Rock"))
            or s == "STR_CampusPlateauSlabs"
            for s in names
        ]
    )

    def tree(mask):
        return BVHTree.FromPolygons(
            data["v"].tolist(), data["f"][mask].tolist(), all_triangles=True
        )

    bed = tree(ground[data["ids"]])
    whole = tree(np.ones(len(data["ids"]), bool))

    def bed_z(x, y):
        hit = bed.ray_cast((x, y, 155.0), (0, 0, -1), 200.0)[0]
        return float(hit.z) if hit else -100.0

    # 1. Foundation support probes beneath every Pass 3 architectural mass (corners, edges, interior)
    foundations = {}
    check_objs = [
        "P3_HighRange",
        "P3_HighLantern",
        "P3_HighCone",
        "P3_HighFarPeak",
        "P3_HighBlock",
        "P3_HighBlockOutshot",
        "P3_RetainingWalls",
        "P3_TerraceSteps",
        "P3_UpperLanding",
        "P3_IntermediateCourtyard",
    ]
    for oname in check_objs:
        o = bpy.context.scene.objects.get(oname)
        if not o:
            continue
        v = np.array([o.matrix_world @ p.co for p in o.data.vertices])
        zmin = float(v[:, 2].min())
        # Sample all vertices within 2.5 m of the object's lowest foundation plane
        low_pts = v[v[:, 2] <= zmin + 2.5]
        # Subsample evenly if large, keeping bounding extremes
        if len(low_pts) > 80:
            idx = np.linspace(0, len(low_pts) - 1, 80, dtype=int)
            low_pts = low_pts[idx]
        centre = low_pts[:, :2].mean(0)
        dz = np.array(
            [
                bed_z(*(pt[:2] * 0.998 + centre * 0.002)) - pt[2]
                for pt in low_pts
            ]
        )
        foundations[oname] = dict(
            min_z=zmin,
            samples=len(low_pts),
            max_air=float(max(0.0, -dz.min())),
            min_embed=float(dz.min()),
            max_embed=float(dz.max()),
        )

    # 2. Circulation & walkway probes (upper stair, intermediate courtyard, third arch, lantern bypass, context road/lower)
    def strip(points, spread):
        samples = []
        for i, p in enumerate(points):
            vec = points[min(i + 1, len(points) - 1), :2] - points[max(0, i - 1), :2]
            normal = np.array([-vec[1], vec[0]]) / max(np.linalg.norm(vec), 1e-8)
            for u in (-spread, 0.0, spread):
                x, y = p[:2] + normal * u
                hit, _, idx, _ = whole.ray_cast((x, y, p[2] + 2.6), (0, 0, -1), 10.0)
                if hit is None:
                    samples.append((i, u, -10.0, "missing"))
                else:
                    samples.append((i, u, float(hit.z - p[2]), str(names[data["ids"][idx]])))
        obstacles = set()
        for p, q in zip(points, points[1:]):
            for h in (0.35, 1.20, 1.80):
                a = Vector(p) + Vector((0, 0, h))
                vec = Vector(q - p)
                if vec.length < 1e-6:
                    continue
                _, _, idx, _ = whole.ray_cast(a, vec.normalized(), vec.length)
                if idx is not None:
                    obstacles.add(str(names[data["ids"][idx]]))
        return dict(
            centre_obstacles=sorted(obstacles),
            samples=len(samples),
            max_abs_dz=float(max(abs(s[2]) for s in samples)),
            misses=[s for s in samples if abs(s[2]) > 0.19],
        )

    def world_sd(path):
        return np.array([[*xy(s, d), z] for s, d, z in path])

    road = np.vstack(
        [np.linspace(p, q, 21, endpoint=False) for p, q in zip(shelves.ROAD, shelves.ROAD[1:])]
        + [shelves.ROAD[-1:]]
    )
    for i, j in [(0, 1), (-1, -2)]:
        vec = road[j] - road[i]
        road[i] += vec * 0.1 / np.linalg.norm(vec[:2])

    third_arch = np.array([[*point(15.795, t), 64.0] for t in np.linspace(-9.3, 4.0, 55)])
    inter_courtyard = np.array([[*point(u, 12.20), 64.0] for u in np.linspace(-24.0, 11.0, 71)])

    # 3. 3 m exterior doorway approach probes for all 9 interior sockets
    doors = {}
    for s in check.SPEC["interior_sockets"]:
        origin = Vector(s["position_xyz"])
        n = Vector((*s["normal_xy"], 0)).normalized()
        blocked = set()
        for side in (-0.34, 0.0, 0.34):
            for z in (0.35, 1.0, 1.8):
                pt = origin + Vector((-n.y, n.x, 0)) * side + Vector((0, 0, z))
                _, _, idx, _ = whole.ray_cast(pt + n * 3.0, -n, 3.5)
                if idx is not None:
                    blocked.add(str(names[data["ids"][idx]]))
        doors[s["id"]] = sorted(blocked)

    # 4. Existing garden arcade footing embedment check
    arcade = bpy.context.scene.objects["STUDY_Range_GardenArcade"]
    feet = [
        arcade.matrix_world @ v.co
        for v in arcade.data.vertices
        if (arcade.matrix_world @ v.co).z < 60.0
    ]
    arcade_min_z = float(min(p.z for p in feet))
    arcade_min_embed = float(min(bed_z(p.x, p.y) - p.z for p in feet))

    # 5. Exact 2D clear gap between lantern Z=64 plinth and 3.2 m upper landing (tread & cheek)
    ln_c = point(-6.0, 32.70)
    ln_poly = rect_ring(ln_c[0], ln_c[1], 8.60, 8.20, -90.0)
    top_sd = terrain.UPPER_FLIGHT[0, :2]
    next_sd = terrain.UPPER_FLIGHT[1, :2]
    v_dir = (top_sd - next_sd) / np.linalg.norm(top_sd - next_sd)
    perp = np.array([-v_dir[1], v_dir[0]])
    half_l = (terrain.UPPER_PROFILE[0][1] - terrain.UPPER_PROFILE[0][0]) / 2.0
    landing_tread = np.array(
        [xy(*(top_sd + half_l * i * v_dir + 1.70 * j * perp)) for i, j in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
    )
    landing_cheek = np.array(
        [xy(*(top_sd + half_l * i * v_dir + 2.18 * j * perp)) for i, j in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
    )

    return dict(
        variant=variant,
        arcade_foot_z=arcade_min_z,
        arcade_min_embed=arcade_min_embed,
        lantern_to_landing_tread_m=round(_poly_dist(ln_poly, landing_tread), 4),
        lantern_to_landing_cheek_m=round(_poly_dist(ln_poly, landing_cheek), 4),
        upper_stair_tread_m=round(float(terrain.UPPER_TREAD), 4),
        foundations=foundations,
        stairs=strip(world_sd(terrain.UPPER_FLIGHT), 1.35),
        courtyard=strip(inter_courtyard, 1.35),
        third_arch=strip(third_arch, 1.35),
        road=strip(world_sd(road), 1.35),
        lower=strip(world_sd(shelves.LOWER), 1.35),
        door_blockers=doors,
        slab_ground_z={str(y): round(bed_z(39.7, y), 4) for y in (51.99, 52.01, 65.99, 66.01, 75.0)},
    )


def run(variant):
    if Path(bpy.data.filepath) != SOURCE:
        raise ValueError(f"Must start in {SOURCE}, got {bpy.data.filepath}")
    src = bpy.context.scene
    locked = {
        o.name: (np.array(o.matrix_world), o.data.lens)
        for o in src.objects
        if o.type == "CAMERA"
    }
    out = DEST / variant
    out.mkdir(parents=True, exist_ok=True)
    assemble(src, variant, out)

    scene = bpy.context.scene
    for name, (pose, lens) in locked.items():
        obj = scene.objects[name]
        np.testing.assert_allclose(pose, obj.matrix_world, atol=1e-5)
        assert lens == obj.data.lens, (name, lens, obj.data.lens)

    omit = (
        "FOL_",
        "STUDY_Foliage_",
        "STUDY_Ground_ValleyCanopy",
        "STUDY_ValleyAir",
        "STUDY_Slate_",
        "STUDY_Ascent_FOL_",
    )
    objects = [o for o in scene.objects if not o.name.startswith(omit)]
    data = evaluated_triangles(
        SimpleNamespace(objects=objects), bpy.context.evaluated_depsgraph_get()
    )
    # Store per-triangle material name index in exact data["names"] order for role shading
    mat_names = []
    mat_lookup = {}
    tri_mats = []
    deps = bpy.context.evaluated_depsgraph_get()
    by_name = {o.name: o for o in objects if o.type == "MESH" and not o.hide_render}
    for oname in data["names"]:
        o = by_name[str(oname)]
        ev = o.evaluated_get(deps)
        mesh = ev.to_mesh()
        mesh.calc_loop_triangles()
        o_mats = [m.name if m else "" for m in mesh.materials]
        for t in mesh.loop_triangles:
            mname = o_mats[t.material_index] if t.material_index < len(o_mats) else ""
            if mname not in mat_lookup:
                mat_lookup[mname] = len(mat_names)
                mat_names.append(mname)
            tri_mats.append(mat_lookup[mname])
        ev.to_mesh_clear()
    assert len(tri_mats) == len(data["f"]), (len(tri_mats), len(data["f"]))
    data["mat_names"] = np.array(mat_names)
    data["tri_mats"] = np.array(tri_mats, dtype=np.int16)

    np.savez(out / "scene", **data)
    write_json(out / "probes.json", probes(data, variant))

    # Run full Gate 1–4 study audit on the reopened Pass 3 scene
    sys.argv.append("--geometry-only")
    check.main()


if __name__ == "__main__":
    variant = sys.argv[sys.argv.index("--") + 1]
    run(variant)
