"""Build, reopen, verify and probe the isolated Pass 5 scene in Blender.

Starts from build/study/rear/rear.blend (read-only), reproduces Pass 3 Refined
(high northern range + Alt B cuts + sculpted terrain) and Pass 4 Refined (left approach,
road & middle roofs), replaces Pass 2's foreground enclosure and lower descent context
with Pass 5 architectural shells and sculpted rock shelves, retains only the provisional
BellPeak cap (deferred clock-tower discrepancy), and writes build/study/pass5/refined/pass5.blend.
"""

# ruff: noqa: E402 -- Blender loads the project modules from this checkout.
from collections import defaultdict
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
from src.rear import fronts
from src.rear.mass import Masses, xy
from src.rear.pass3 import assemble as p3_asm
from src.rear.pass3 import block as p3_block
from src.rear.pass3 import gallery as p3_gallery
from src.rear.pass3 import terrain as p3_terrain
from src.rear.pass3 import towers as p3_towers
from src.rear.pass3.common import MAT_WALL, ShellBuilder, point, rect_ring
from src.rear.pass4 import assemble as p4_asm
from src.rear.pass4 import left_approach as p4_left
from src.rear.pass4 import middle_roofs as p4_middle
from src.rear.pass4 import middle_spire as p4_spire
from src.rear.pass4 import road as p4_road
from src.rear.pass5 import descent, enclosure
from src.rear.pass5.common import DEST

SOURCE = ROOT / "build/study/rear/rear.blend"

# Only the provisional BellPeak cap remains from Pass 2 context (clock-tower crown deferred).
PASS2_BELL_KEEP = {"BellPeak", "BellPeakCap"}

P5_BUCKET_RULES = [
    ("DrumLeftBastion", "P5_DrumLeftBastion"),
    ("Drum", "P5_Drum"),
    ("FrontWall", "P5_FrontWall"),
    ("ProjectionCap", "P5_ProjectionCap"),
    ("Projection", "P5_Projection"),
    ("ChimneyGableRoof", "P5_ChimneyGableRoof"),
    ("ChimneyGable", "P5_ChimneyGable"),
    ("LowRoofRoof", "P5_LowRoofRoof"),
    ("LowRoof", "P5_LowRoof"),
    ("ShortReturn", "P5_ShortReturn"),
    ("Cluster0", "P5_Cluster0"),
    ("Cluster1", "P5_Cluster1"),
    ("Cluster2", "P5_Cluster2"),
    ("Cluster3", "P5_Cluster3"),
    ("RightBastion", "P5_RightBastion"),
    ("RightLowDrum", "P5_RightLowDrum"),
    ("Enclosure_Crag", "P5_RockEnclosureCrags"),
    ("RetainingArcade", "P5_RetainingArcade"),
    ("LowerSteps_FootApron", "P5_LowerSteps"),
    ("LowerSteps", "P5_LowerSteps"),
    ("LowerShelf", "P5_LowerShelf"),
    ("LowerRetaining", "P5_LowerRetaining"),
    ("MidSlopeRetaining", "P5_MidSlopeRetaining"),
    ("DescentCrag", "P5_RockDescentCrags"),
]


def _p5_bucket_name(part_name):
    for prefix, bucket in P5_BUCKET_RULES:
        if part_name.startswith(prefix):
            return bucket
    return "P5_" + part_name


def _add_provisional_bell_cap(scene):
    """Retain only Pass 2's provisional BellPeak cap so existing clock-tower skyline remains unchanged."""
    ctx_col = bpy.data.collections.new("Rear • Pass 2 • Context")
    scene.collection.children.link(ctx_col)
    m = Masses()
    fronts.build(m, "A")
    mat_wall = bpy.data.materials.get(MAT_WALL)
    mat_slate = bpy.data.materials.get("MAT_Greybox_Roof_Slate")
    for name, (v, f) in m.parts.items():
        if name not in PASS2_BELL_KEEP:
            continue
        mesh = bpy.data.meshes.new("P2Ctx_" + name)
        mesh.from_pydata(v.tolist(), [], f)
        mesh.materials.append(mat_slate if mat_slate else mat_wall)
        mesh.update()
        assert not mesh.validate(), f"BellPeak mesh failed: {name}"
        obj = bpy.data.objects.new(mesh.name, mesh)
        ctx_col.objects.link(obj)


def pass3_parts(revised):
    if revised:
        from src.rear.revision import terrain, towers, ranges, block

    b3 = ShellBuilder(prefix="P3_")
    (ranges if revised else p3_gallery).build(b3)
    (towers if revised else p3_towers).build(b3)
    (block if revised else p3_block).build(b3)
    if revised:
        terrain.build(b3)
    else:
        p3_terrain.build(b3, ground_mode="refined", include_context=False)
    return b3


def pass4_parts(revised):
    if revised:
        from src.rear.revision import middle

    b4 = ShellBuilder(prefix="P4_")
    p4_road.build(b4)
    p4_left.build(b4)
    if revised:
        middle.build(b4)
    else:
        p4_middle.build(b4)
        p4_spire.build(b4)
    return b4


def pass5_parts(revised):
    if revised:
        from src.rear.revision import enclosure as foreground, banks

    b5 = ShellBuilder(prefix="P5_")
    (foreground if revised else enclosure).build(b5)
    if revised:
        banks.apron(b5)
        descent._build_lower_descent_and_shelves(b5)
    else:
        descent.build(b5)
    return b5


def assemble(scene, variant, out):
    """Assemble Pass 5 ('refined') over Pass 3 + Pass 4 Refined in an open copy of rear.blend."""
    assert variant in {"refined", "revision"}
    revised = variant == "revision"
    p3_asm._apply_altB_cuts(scene)

    # 1. Pass 3 approved baseline (unchanged high range, towers, right block & refined terrain; no Pass 2 ctx)
    b3 = pass3_parts(revised)
    p3_cols = {}
    for gname in ("HighRange", "Towers", "RightBlock", "Terrain"):
        c = bpy.data.collections.new(f"Rear • Pass 3 • {gname}")
        scene.collection.children.link(c)
        p3_cols[gname] = c
    p3_buckets = defaultdict(list)
    p3_bucket_group = {}
    for part_name, (v, f) in b3.parts.items():
        bname = p3_asm._bucket_name(part_name)
        p3_buckets[bname].append((v, f, b3.materials[part_name]))
        p3_bucket_group.setdefault(bname, b3.groups[part_name])
    for bname, items in sorted(p3_buckets.items()):
        p3_asm._create_merged_object(bname, items, p3_cols[p3_bucket_group[bname]])

    # 2. Pass 4 approved baseline (unchanged road, left approach, middle roofs & central spire)
    b4 = pass4_parts(revised)
    p4_cols = {}
    for gname in ("ApproachRoad", "LeftApproach", "MiddleRoofs", "MiddleSpire"):
        c = bpy.data.collections.new(f"Rear • Pass 4 • {gname}")
        scene.collection.children.link(c)
        p4_cols[gname] = c
    p4_buckets = defaultdict(list)
    p4_bucket_group = {}
    for part_name, (v, f) in b4.parts.items():
        bname = p4_asm._p4_bucket_name(part_name)
        p4_buckets[bname].append((v, f, b4.materials[part_name]))
        p4_bucket_group.setdefault(bname, b4.groups[part_name])
    for bname, items in sorted(p4_buckets.items()):
        p3_asm._create_merged_object(bname, items, p4_cols[p4_bucket_group[bname]])

    # 3. Pass 5 foreground enclosure & lower descent
    b5 = pass5_parts(revised)
    p5_cols = {}
    for gname in ("ForegroundEnclosure", "LowerDescent"):
        c = bpy.data.collections.new(f"Rear • Pass 5 • {gname}")
        scene.collection.children.link(c)
        p5_cols[gname] = c
    p5_buckets = defaultdict(list)
    p5_bucket_group = {}
    for part_name, (v, f) in b5.parts.items():
        bname = _p5_bucket_name(part_name)
        p5_buckets[bname].append((v, f, b5.materials[part_name]))
        p5_bucket_group.setdefault(bname, b5.groups[part_name])
    for bname, items in sorted(p5_buckets.items()):
        p3_asm._create_merged_object(bname, items, p5_cols[p5_bucket_group[bname]])

    # 4. Retain provisional BellPeak cap untouched
    _add_provisional_bell_cap(scene)

    p3_asm.write_json(out / "dimensions.json", b5.dimensions)
    if revised:
        p3_asm.write_json(out / "upper.json", b3.dimensions)
        p3_asm.write_json(out / "middle.json", b4.dimensions)
    scene["pass5_variant"] = variant
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version = 0
    blend_path = out / "pass5.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path), copy=True, compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    assert bpy.context.scene["pass5_variant"] == variant


def probes(data, variant, visit_strip=None):
    """Run all Pass 3/4 probes plus Pass 5 foundation, joint-resolution, enclosure & descent probes."""
    names = data["names"]
    ground = np.array(
        [
            s.startswith(("TER_", "P3_Rock", "P4_ApproachRockBench", "P5_Rock"))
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
        hit_pt = bed.ray_cast((x, y, 155.0), (0, 0, -1), 200.0)[0]
        return float(hit_pt.z) if hit_pt else -100.0

    # 1. Foundation support probes beneath every Pass 3, Pass 4 and Pass 5 ground-bearing mass
    foundations = {}
    check_objs = [
        # Pass 3
        "P3_HighRange", "P3_HighLantern", "P3_HighCone", "P3_HighFarPeak",
        "P3_HighBlock", "P3_HighBlockOutshot", "P3_RetainingWalls",
        "P3_TerraceSteps", "P3_UpperLanding", "P3_IntermediateCourtyard",
        # Pass 4
        "P4_ApproachRoad", "P4_ApproachParapets", "P4_WestCone", "P4_InnerCone",
        "P4_EastWingReturn", "P4_LeftLantern", "P4_LeftGable", "P4_LeftShoulder",
        "P4_Middle", "P4_BackRoof", "P4_Step", "P4_Cross",
        "P4_MiddleSpire", "P4_EndGable", "P4_RightLink",
        # Pass 5
        "P5_Drum", "P5_DrumLeftBastion", "P5_FrontWall", "P5_Projection",
        "P5_ChimneyGable", "P5_LowRoof", "P5_ShortReturn",
        "P5_Cluster0", "P5_Cluster1", "P5_Cluster2", "P5_Cluster3",
        "P5_RightBastion", "P5_RightLowDrum",
        "P5_RetainingArcade", "P5_LowerSteps", "P5_LowerShelf",
        "P5_LowerRetaining", "P5_MidSlopeRetaining",
    ]
    if variant == "revision":
        check_objs.append("P3_GardenArcadeRear")
    for oname in check_objs:
        o = bpy.context.scene.objects.get(oname)
        if not o:
            continue
        v = np.array([o.matrix_world @ p.co for p in o.data.vertices])
        zmin = float(v[:, 2].min())
        low_pts = v[v[:, 2] <= zmin + 2.5]
        if len(low_pts) > 80:
            idx = np.linspace(0, len(low_pts) - 1, 80, dtype=int)
            low_pts = low_pts[idx]
        centre = low_pts[:, :2].mean(0)
        dz = np.array([bed_z(*(pt[:2] * 0.998 + centre * 0.002)) - pt[2] for pt in low_pts])
        foundations[oname] = dict(
            min_z=zmin,
            samples=len(low_pts),
            max_air=float(max(0.0, -dz.min())),
            min_embed=float(dz.min()),
            max_embed=float(dz.max()),
        )

    # 2. Circulation & threshold strip probes (including reverse-direction check on stairs!)
    def strip(points, spread, heights=(0.35, 1.20, 1.80)):
        if visit_strip is not None:
            visit_strip(points, spread)
        samples = []
        for i, p in enumerate(points):
            vec = points[min(i + 1, len(points) - 1), :2] - points[max(0, i - 1), :2]
            normal = np.array([-vec[1], vec[0]]) / max(np.linalg.norm(vec), 1e-8)
            for u in (-spread, 0.0, spread):
                x, y = p[:2] + normal * u
                hit_pt, _, idx, _ = whole.ray_cast((x, y, p[2] + 2.6), (0, 0, -1), 10.0)
                if hit_pt is None:
                    samples.append((i, u, -10.0, "missing"))
                else:
                    samples.append((i, u, float(hit_pt.z - p[2]), str(names[data["ids"][idx]])))
        obstacles = set()
        for seq in (points, points[::-1]):  # Probe both travel directions
            for p, q in zip(seq, seq[1:]):
                for h in heights:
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

    r_ctrl = p4_road.ROAD_CENTRELINE
    road_pts = np.vstack(
        [np.linspace(p, q, 6, endpoint=False) for p, q in zip(r_ctrl, r_ctrl[1:])]
        + [r_ctrl[-1:]]
    )
    for i, j in [(0, 1), (-1, -2)]:
        vec = road_pts[j] - road_pts[i]
        road_pts[i] += vec * 0.12 / np.linalg.norm(vec[:2])

    middle_alley = np.array([[*xy(s, 234.0), 64.0] for s in np.linspace(-56.0, -45.0, 25)])
    # Pass 5 enclosure inner walk behind FrontWall (at S=-24..-10, D=171.0, Z=50.02 -> verifies 1.8m clearance!)
    enclosure_walk = np.array([[*xy(s, 171.05), 50.02] for s in np.linspace(-23.0, -11.8, 25)])
    # Pass 5 lower retaining shelf walkway (S=85.5..114.5, D=173.2, Z=48.90)
    lower_shelf = np.array([[*xy(s, 173.2), 48.90] for s in np.linspace(85.5, 114.5, 41)])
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
    feet = [arcade.matrix_world @ v.co for v in arcade.data.vertices if (arcade.matrix_world @ v.co).z < 60.0]
    arcade_min_z = float(min(p.z for p in feet))
    arcade_min_embed = float(min(bed_z(p.x, p.y) - p.z for p in feet))

    # 5. Pass 3 lantern-to-landing clearance
    ln_c = point(-6.0, 32.70)
    ln_poly = rect_ring(ln_c[0], ln_c[1], 8.60, 8.20, -90.0)
    stairs = p3_terrain
    if variant == "revision":
        from src.rear.revision import steps as stairs
    top_sd = stairs.UPPER_FLIGHT[0, :2]
    next_sd = stairs.UPPER_FLIGHT[1, :2]
    v_dir = (top_sd - next_sd) / np.linalg.norm(top_sd - next_sd)
    perp = np.array([-v_dir[1], v_dir[0]])
    half_l = stairs.RUNS[0]/2 if variant == "revision" else (p3_terrain.UPPER_PROFILE[0][1] - p3_terrain.UPPER_PROFILE[0][0]) / 2.0
    landing_tread = np.array([xy(*(top_sd + half_l * i * v_dir + 1.70 * j * perp)) for i, j in ((1, 1), (1, -1), (-1, -1), (-1, 1))])
    landing_cheek = np.array([xy(*(top_sd + half_l * i * v_dir + 2.18 * j * perp)) for i, j in ((1, 1), (1, -1), (-1, -1), (-1, 1))])

    secondary_stairs = {}
    if variant == "revision":
        from src.rear.revision import curtain
        secondary_stairs["east_stairs"] = strip(world_sd(curtain.FLIGHT), 1.35)

    # 6. Pass 5 resolved enclosure joint probes (replacing Pass 2's 3 joint defects)
    def overlap_count(name_a, name_b):
        ta = tree(np.array([s == name_a for s in names])[data["ids"]])
        tb = tree(np.array([s == name_b for s in names])[data["ids"]])
        return int(len(ta.overlap(tb)))

    # Only intersect the physical walls. Roof overhangs can mask a gap in plan.
    links = {}
    if variant == "revision":
        pairs = (
            ("P3_HighRange", "P3_HighBlock"),
            ("P3_HighRange", "P3_HighLantern"),
            ("P3_GardenArcadeRear", "P3_HighCone"),
            ("P3_GardenArcadeRear", "P3_HighFarPeak"),
            ("P3_GardenArcadeRear", "STUDY_Range_GardenArcade"),
        )
        def wall_tree(name):
            index = list(names).index(name)
            faces = data["f"][data["ids"] == index]
            verts = data["v"][faces]
            faces = faces[(verts[:,:,2].min(axis=1) < 86) & (verts[:,:,2].max(axis=1) > 68)]
            points, lookup = np.unique(faces.ravel(), return_inverse=True)
            return BVHTree.FromPolygons(data["v"][points].tolist(), lookup.reshape(-1, 3).tolist(), all_triangles=True)

        walls = {name: wall_tree(name) for pair in pairs for name in pair}
        links = {a + " / " + b: len(walls[a].overlap(walls[b])) for a, b in pairs}

    # Clear gap between FrontWall back face (Z=55..63) and ChimneyGable front face (D=172.0) across S=-23..-12
    fw_obj = bpy.context.scene.objects["P5_FrontWall"]
    cg_obj = bpy.context.scene.objects["P5_ChimneyGable"]
    fw_v = np.array([fw_obj.matrix_world @ p.co for p in fw_obj.data.vertices])
    cg_v = np.array([cg_obj.matrix_world @ p.co for p in cg_obj.data.vertices])
    # Measure exact horizontal distance at Z=55..64 (excluding Z=50.02 paved apron)
    from src.rear.mass import sd as to_sd
    fw_wall_pts = fw_v[(fw_v[:, 2] >= 55.0) & (fw_v[:, 2] <= 64.5)]
    fw_sd = np.array([to_sd(p[0], p[1]) for p in fw_wall_pts])
    # Filter to S range opposite ChimneyGable (-23.5..-11.5)
    fw_opp = fw_sd[(fw_sd[:, 0] >= -23.5) & (fw_sd[:, 0] <= -11.5)]
    cg_pts = cg_v[(cg_v[:, 2] >= 55.0) & (cg_v[:, 2] <= 66.5)]
    cg_sd = np.array([to_sd(p[0], p[1]) for p in cg_pts])
    # FrontWall back face max D in front of ChimneyGable vs ChimneyGable front face min D
    fw_max_d = float(fw_opp[:, 1].max()) if len(fw_opp) else 170.0
    cg_min_d = float(cg_sd[:, 1].min())
    fw_cg_gap_m = round(cg_min_d - fw_max_d, 3)

    return dict(
        variant=variant,
        range_wall_intersections=links,
        arcade_foot_z=arcade_min_z,
        arcade_min_embed=arcade_min_embed,
        lantern_to_landing_tread_m=round(p3_asm._poly_dist(ln_poly, landing_tread), 4),
        lantern_to_landing_cheek_m=round(p3_asm._poly_dist(ln_poly, landing_cheek), 4),
        upper_stair_tread_m=round(float(stairs.UPPER_TREAD), 4),
        road_metrics=p4_road.road_metrics(),
        east_wing_return_overlap_tris=overlap_count("STR_EastGothicWing", "P4_EastWingReturn"),
        enclosure_joints=dict(
            drum_to_front_wall_overlap_tris=overlap_count("P5_Drum", "P5_FrontWall"),
            front_wall_to_projection_overlap_tris=overlap_count("P5_FrontWall", "P5_Projection"),
            projection_to_short_return_overlap_tris=overlap_count("P5_Projection", "P5_ShortReturn"),
            chimney_gable_to_low_roof_overlap_tris=overlap_count("P5_ChimneyGable", "P5_LowRoof"),
            front_wall_to_chimney_gable_gap_m=fw_cg_gap_m,
        ),
        foundations=foundations,
        stairs=strip(world_sd(stairs.UPPER_FLIGHT), 1.35),
        **secondary_stairs,
        courtyard=strip(inter_courtyard, 1.35),
        third_arch=strip(third_arch, 1.35),
        road=strip(world_sd(road_pts), 1.45),
        middle_alley=strip(middle_alley, 1.20),
        enclosure_walk=strip(enclosure_walk, 0.55),
        lower=strip(world_sd(descent.LOWER_FLIGHT), 1.35),
        lower_shelf=strip(lower_shelf, 1.10),
        door_blockers=doors,
        slab_ground_z={str(y): round(bed_z(39.7, y), 4) for y in (51.99, 52.01, 65.99, 66.01, 75.0)},
    )


def run(variant="refined"):
    if Path(bpy.data.filepath) != SOURCE:
        raise ValueError(f"Must start in {SOURCE}, got {bpy.data.filepath}")
    src = bpy.context.scene
    locked = {o.name: (np.array(o.matrix_world), o.data.lens) for o in src.objects if o.type == "CAMERA"}
    out = DEST / variant
    out.mkdir(parents=True, exist_ok=True)
    assemble(src, variant, out)

    scene = bpy.context.scene
    for name, (pose, lens) in locked.items():
        obj = scene.objects[name]
        np.testing.assert_allclose(pose, obj.matrix_world, atol=1e-5)
        assert lens == obj.data.lens, (name, lens, obj.data.lens)

    omit = ("FOL_", "STUDY_Foliage_", "STUDY_Ground_ValleyCanopy", "STUDY_ValleyAir", "STUDY_Slate_", "STUDY_Ascent_FOL_")
    objects = [o for o in scene.objects if not o.name.startswith(omit)]
    data = evaluated_triangles(SimpleNamespace(objects=objects), bpy.context.evaluated_depsgraph_get())
    mat_names, mat_lookup, tri_mats = [], {}, []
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
    p3_asm.write_json(out / "probes.json", probes(data, variant))

    # Run full Gate 1–4 study audit on the reopened Pass 5 scene
    sys.argv.append("--geometry-only")
    check.main()


if __name__ == "__main__":
    variant = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "refined"
    run(variant)
