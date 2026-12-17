"""Build, reopen, verify and probe the isolated Pass 4 scene in Blender.

Starts from build/study/rear/rear.blend (read-only), reproduces Pass 3 Refined
(Alternative A high northern range + Alternative B foundation/plateau cuts + sculpted terrain),
replaces the Pass 2 left-approach and middle-roof context blockouts & road bench with Pass 4
architectural shells, retains Pass 2's foreground enclosure and lower descent as isolated
context for Pass 5, and writes build/study/pass4/refined/pass4.blend.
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
from src.rear.pass3 import assemble as p3_asm
from src.rear.pass3 import block as p3_block
from src.rear.pass3 import gallery as p3_gallery
from src.rear.pass3 import terrain as p3_terrain
from src.rear.pass3 import towers as p3_towers
from src.rear.pass3.common import (
    MAT_PAVING,
    MAT_RETAINING,
    MAT_ROCK,
    MAT_WALL,
    ShellBuilder,
    VIEW_ANGLE,
    point,
    rect_ring,
)
from src.rear.pass4 import left_approach, middle_roofs, middle_spire, road
from src.rear.pass4.common import DEST, P4_DATUMS

SOURCE = ROOT / "build/study/rear/rear.blend"

# Pass 2 context parts that belong to Pass 5 foreground enclosure (plus unchanged provisional BellPeak).
# Left-approach and middle-roof Pass 2 blockouts are replaced by Pass 4 shells.
PASS5_CONTEXT_KEEP = {
    "BellPeak",
    "BellPeakCap",
    "LowRoof",
    "LowRoofRoof",
    "ChimneyGable",
    "ChimneyGableRoof",
    "Chimney",
    "Drum",
    "FrontWall",
    "Projection",
    "ProjectionCap",
    "ShortReturn",
    "Cluster0",
    "Cluster1",
    "Cluster2",
    "Cluster3",
}

P4_BUCKET_RULES = [
    ("ApproachRoad_Deck", "P4_ApproachRoad"),
    ("ApproachRoad_RockBench", "P4_ApproachRockBench"),
    ("ApproachRoad_ArrivalSeat", "P4_ApproachRockBench"),
    ("ApproachRoad_Crag", "P4_ApproachRockBench"),
    ("ApproachRoad_", "P4_ApproachParapets"),
    ("WestConeCap", "P4_WestConeCap"),
    ("WestCone", "P4_WestCone"),
    ("InnerConeCap", "P4_InnerConeCap"),
    ("InnerCone", "P4_InnerCone"),
    ("EastWingReturn", "P4_EastWingReturn"),
    ("LeftLanternCap", "P4_LeftLanternCap"),
    ("LeftLantern", "P4_LeftLantern"),
    ("LeftGableRoof", "P4_LeftGableRoof"),
    ("LeftGable_RearLinkRoof", "P4_LeftGableRoof"),
    ("LeftGable", "P4_LeftGable"),
    ("LeftShoulderRoof", "P4_LeftShoulderRoof"),
    ("LeftShoulder", "P4_LeftShoulder"),
    ("MiddleRoof", "P4_MiddleRoof"),
    ("Middle_RightReturnRoof", "P4_MiddleRoof"),
    ("MiddleSpireCap", "P4_MiddleSpireCap"),
    ("MiddleSpire", "P4_MiddleSpire"),
    ("Middle", "P4_Middle"),
    ("BackRoofRoof", "P4_BackRoofRoof"),
    ("BackRoof", "P4_BackRoof"),
    ("StepRoof", "P4_StepRoof"),
    ("Step_RightShoulderRoof", "P4_StepRoof"),
    ("Step", "P4_Step"),
    ("CrossRoof", "P4_CrossRoof"),
    ("Cross_ForeBayRoof", "P4_CrossRoof"),
    ("Cross", "P4_Cross"),
    ("EndGableRoof", "P4_EndGableRoof"),
    ("EndGable_RightBayRoof", "P4_EndGableRoof"),
    ("EndGable", "P4_EndGable"),
    ("RightLinkRoof", "P4_RightLinkRoof"),
    ("RightLink", "P4_RightLink"),
]


def _p4_bucket_name(part_name):
    for prefix, bucket in P4_BUCKET_RULES:
        if part_name.startswith(prefix):
            return bucket
    return "P4_" + part_name


def _add_pass5_lower_descent_context(b):
    """Retain Pass 2's lower descent context (Pass 5 scope) without the replaced road bench."""
    p3_terrain._stair_solid(b, "Ctx_LowerSteps", shelves.LOWER, shelves.LOW_PROFILE, base_z=36.0, width=3.4, mat=MAT_PAVING)
    b.groups["Ctx_LowerSteps"] = "Context"
    lo = rect_ring(*xy(62, 160), 13.0, 11.0, VIEW_ANGLE + 31.0)
    hi = rect_ring(*xy(62, 160), 8.0, 6.0, VIEW_ANGLE + 31.0)
    b.loft("Ctx_RockLowerFoot", [(x, y, 30.0) for x, y in lo], [(x, y, 43.68) for x, y in hi], MAT_ROCK, "Context")
    b.box("Ctx_LowerShelf", *xy(98.5, 173), 27, 3.4, 39, 48.9, VIEW_ANGLE, MAT_PAVING, "Context")
    p3_terrain._wall_seg(b, "Ctx_LowerRetaining", (86, 171), (110, 171), 38, 49.55, width=0.9, mat=MAT_RETAINING)
    b.groups["Ctx_LowerRetaining"] = "Context"
    b.groups["Ctx_LowerRetaining_Coping"] = "Context"


def _add_pass5_foreground_context(scene):
    """Retain Pass 2 foreground enclosure & provisional BellPeak as isolated Pass 5 context."""
    ctx_col = bpy.data.collections.new("Rear • Pass 2 • Context")
    scene.collection.children.link(ctx_col)
    m = Masses()
    fronts.build(m, "A")
    mat_wall = bpy.data.materials.get(MAT_WALL)
    mat_slate = bpy.data.materials.get("MAT_Greybox_Roof_Slate")
    kept = []
    for name, (v, f) in m.parts.items():
        if name not in PASS5_CONTEXT_KEEP:
            continue
        kept.append(name)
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
    assert set(kept) == PASS5_CONTEXT_KEEP, (set(kept) ^ PASS5_CONTEXT_KEEP)


def assemble(scene, variant, out):
    """Assemble Pass 4 ('refined') over Pass 3 Refined in an open copy of rear.blend."""
    assert variant == "refined", f"Pass 4 builds the refined arrangement; got {variant}"
    p3_asm._apply_altB_cuts(scene)

    # 1. Build unchanged Pass 3 high range, towers, right-hand block & refined terrain
    b3 = ShellBuilder(prefix="P3_")
    p3_gallery.build(b3)
    p3_towers.build(b3)
    p3_block.build(b3)
    p3_terrain.build(b3, ground_mode="refined", include_context=False)
    _add_pass5_lower_descent_context(b3)

    p3_cols = {}
    for gname in ("HighRange", "Towers", "RightBlock", "Terrain", "Context"):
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

    # 2. Build Pass 4 left approach, road, middle roofs & central spire
    b4 = ShellBuilder(prefix="P4_")
    road.build(b4)
    left_approach.build(b4)
    middle_roofs.build(b4)
    middle_spire.build(b4)

    p4_cols = {}
    for gname in ("ApproachRoad", "LeftApproach", "MiddleRoofs", "MiddleSpire"):
        c = bpy.data.collections.new(f"Rear • Pass 4 • {gname}")
        scene.collection.children.link(c)
        p4_cols[gname] = c

    p4_buckets = defaultdict(list)
    p4_bucket_group = {}
    for part_name, (v, f) in b4.parts.items():
        bname = _p4_bucket_name(part_name)
        p4_buckets[bname].append((v, f, b4.materials[part_name]))
        p4_bucket_group.setdefault(bname, b4.groups[part_name])
    for bname, items in sorted(p4_buckets.items()):
        p3_asm._create_merged_object(bname, items, p4_cols[p4_bucket_group[bname]])

    # 3. Retain Pass 2 foreground enclosure & provisional BellPeak as Pass 5 context
    _add_pass5_foreground_context(scene)

    p3_asm.write_json(out / "dimensions.json", b4.dimensions)
    scene["pass4_variant"] = variant
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version = 0
    blend_path = out / "pass4.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path), copy=True, compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    assert bpy.context.scene["pass4_variant"] == variant


def probes(data, variant):
    """Run all Pass 3 probes plus Pass 4 foundation, road, bend clearance and return probes."""
    names = data["names"]
    ground = np.array(
        [
            s.startswith(("TER_", "P3_Rock", "P3_Ctx_Rock", "P4_ApproachRockBench"))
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

    # 1. Foundation support probes beneath every Pass 3 and Pass 4 ground-bearing architectural mass
    foundations = {}
    check_objs = [
        # Pass 3 retained baseline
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
        # Pass 4 new masses
        "P4_ApproachRoad",
        "P4_ApproachParapets",
        "P4_WestCone",
        "P4_InnerCone",
        "P4_EastWingReturn",
        "P4_LeftLantern",
        "P4_LeftGable",
        "P4_LeftShoulder",
        "P4_Middle",
        "P4_BackRoof",
        "P4_Step",
        "P4_Cross",
        "P4_MiddleSpire",
        "P4_EndGable",
        "P4_RightLink",
    ]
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

    # 2. Circulation & walkway probes (Pass 4 smooth approach road + Pass 3 stairs/courtyard/arch/lower)
    def strip(points, spread, heights=(0.35, 1.20, 1.80)):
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
        for p, q in zip(points, points[1:]):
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

    # Dense Pass 4 approach road samples (subdivide centreline further for thorough check)
    r_ctrl = road.ROAD_CENTRELINE
    road_pts = np.vstack(
        [np.linspace(p, q, 6, endpoint=False) for p, q in zip(r_ctrl, r_ctrl[1:])]
        + [r_ctrl[-1:]]
    )
    for i, j in [(0, 1), (-1, -2)]:
        vec = road_pts[j] - road_pts[i]
        road_pts[i] += vec * 0.12 / np.linalg.norm(vec[:2])

    # Pass 4 middle alley check (4.0 m open service strip between Middle D=232 and BackRoof D=236)
    middle_alley = np.array([[*xy(s, 234.0), 64.0] for s in np.linspace(-56.0, -45.0, 25)])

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

    # 5. Exact 2D clearances: Pass 3 lantern-to-landing + Pass 4 road-to-WestCone & road-to-LeftLantern
    ln_c = point(-6.0, 32.70)
    ln_poly = rect_ring(ln_c[0], ln_c[1], 8.60, 8.20, -90.0)
    top_sd = p3_terrain.UPPER_FLIGHT[0, :2]
    next_sd = p3_terrain.UPPER_FLIGHT[1, :2]
    v_dir = (top_sd - next_sd) / np.linalg.norm(top_sd - next_sd)
    perp = np.array([-v_dir[1], v_dir[0]])
    half_l = (p3_terrain.UPPER_PROFILE[0][1] - p3_terrain.UPPER_PROFILE[0][0]) / 2.0
    landing_tread = np.array(
        [xy(*(top_sd + half_l * i * v_dir + 1.70 * j * perp)) for i, j in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
    )
    landing_cheek = np.array(
        [xy(*(top_sd + half_l * i * v_dir + 2.18 * j * perp)) for i, j in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
    )

    # Road bend clearance to InnerCone, WestCone & LeftLantern plinths (at Z=70..74 m)
    road_world = world_sd(road_pts)
    wc_obj = bpy.context.scene.objects["P4_WestCone"]
    wc_v = np.array([wc_obj.matrix_world @ p.co for p in wc_obj.data.vertices])
    wc_ring = wc_v[(wc_v[:, 2] >= 70.0) & (wc_v[:, 2] <= 74.0)][:, :2]
    wc_centre_dist = float(np.linalg.norm(road_world[:, None, :2] - wc_ring[None, :, :], axis=-1).min())

    ic_obj = bpy.context.scene.objects["P4_InnerCone"]
    ic_v = np.array([ic_obj.matrix_world @ p.co for p in ic_obj.data.vertices])
    ic_ring = ic_v[(ic_v[:, 2] >= 70.0) & (ic_v[:, 2] <= 74.0)][:, :2]
    ic_centre_dist = float(np.linalg.norm(road_world[:, None, :2] - ic_ring[None, :, :], axis=-1).min())

    ll_obj = bpy.context.scene.objects["P4_LeftLantern"]
    ll_v = np.array([ll_obj.matrix_world @ p.co for p in ll_obj.data.vertices])
    ll_ring = ll_v[(ll_v[:, 2] >= 67.0) & (ll_v[:, 2] <= 74.0)][:, :2]
    ll_centre_dist = float(np.linalg.norm(road_world[:, None, :2] - ll_ring[None, :, :], axis=-1).min())

    # Road lateral clearance from parapets & masonry at eye height Z+1.65 along entire road
    road_wide_obs = set()
    w_pts = world_sd(road.ROAD_CENTRELINE)
    for i in range(len(w_pts) - 1):
        p, q = w_pts[i], w_pts[i + 1]
        vec = q - p
        if np.linalg.norm(vec[:2]) < 1e-6:
            continue
        side_v = np.array([-vec[1], vec[0], 0.0])
        side_v /= np.linalg.norm(side_v)
        for off_m in (-1.45, 0.0, 1.45):
            for h in (0.60, 1.65, 2.20):
                a = Vector(p + side_v * off_m + np.array([0, 0, h]))
                dvec = Vector(vec)
                _, _, idx, _ = whole.ray_cast(a, dvec.normalized(), dvec.length)
                if idx is not None:
                    road_wide_obs.add(str(names[data["ids"][idx]]))

    # EastWingReturn solid join with STR_EastGothicWing via BVH overlap at Z=75 m
    ew_mask = np.array([s == "STR_EastGothicWing" for s in names])[data["ids"]]
    er_mask = np.array([s == "P4_EastWingReturn" for s in names])[data["ids"]]
    ew_tree = tree(ew_mask)
    er_tree = tree(er_mask)
    ew_er_overlap_pairs = len(ew_tree.overlap(er_tree))

    return dict(
        variant=variant,
        arcade_foot_z=arcade_min_z,
        arcade_min_embed=arcade_min_embed,
        lantern_to_landing_tread_m=round(p3_asm._poly_dist(ln_poly, landing_tread), 4),
        lantern_to_landing_cheek_m=round(p3_asm._poly_dist(ln_poly, landing_cheek), 4),
        upper_stair_tread_m=round(float(p3_terrain.UPPER_TREAD), 4),
        road_metrics=road.road_metrics(),
        road_centre_to_west_cone_m=round(wc_centre_dist, 3),
        road_centre_to_inner_cone_m=round(ic_centre_dist, 3),
        road_centre_to_left_lantern_m=round(ll_centre_dist, 3),
        road_corridor_obstacles=sorted(road_wide_obs),
        east_wing_return_overlap_tris=int(ew_er_overlap_pairs),
        foundations=foundations,
        stairs=strip(world_sd(p3_terrain.UPPER_FLIGHT), 1.35),
        courtyard=strip(inter_courtyard, 1.35),
        third_arch=strip(third_arch, 1.35),
        road=strip(road_world, 1.45),
        middle_alley=strip(middle_alley, 1.20),
        lower=strip(world_sd(shelves.LOWER), 1.35),
        door_blockers=doors,
        slab_ground_z={str(y): round(bed_z(39.7, y), 4) for y in (51.99, 52.01, 65.99, 66.01, 75.0)},
    )


def run(variant="refined"):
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
    p3_asm.write_json(out / "probes.json", probes(data, variant))

    # Run full Gate 1–4 study audit on the reopened Pass 4 scene
    sys.argv.append("--geometry-only")
    check.main()


if __name__ == "__main__":
    variant = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "refined"
    run(variant)
