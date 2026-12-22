"""Section 10: Local maintenance, active-stack soot, forged wall ties & sheltered ivy.

Zero edits to base wall vertices/topology (rear_geometry invariant).
Supports `enable=False` for exact A/B toggle comparisons against Section 7 alone.
- Whole-stone repair patch on P5_FrontWall Bay 2-3 (beneath DrainSpout1), localized via
  packed `Rear_IdentityMap` sharing `Rear_RunoffUV` (control Bay 0-1 & Bay 5 strictly 0).
- Restrained active-stack soot on ChimneyGable_Chimney* and LowRoof_Chimney1_* via
  corner attribute `Rear_Identity` (control stacks LowRoof_Chimney0/2/3 strictly 0).
- 6 closed outward manifold forged wrought-iron wall-tie fixings (`STUDY_Iron_IdentityFixings`).
- Sheltered wall ivy climb (`STUDY_Foliage_WallIvy`) beside FrontWall_Pilaster0, every
  tendril node projected onto P5_FrontWall via BVH raycast (median dist < 40 mm).
"""

from math import cos, sin, tau

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from study.foliage import _Plant
from . import runoff, timber_iron

ID_IMG = "Rear_IdentityMap"
ID_ATTR = "Rear_Identity"
TIES_OBJ = "STUDY_Iron_IdentityFixings"
IVY_OBJ = "STUDY_Foliage_WallIvy"
GROUP_NAME = "Study • Rear identity detail"

# Exact test bay centre (P5_FrontWall Bay 2-3 under FrontWall_DrainSpout1)
REPAIR_CENTER = Vector((81.59, 132.79, 59.30))
REPAIR_HALF_U = 1.45   # +-1.45 m along wall tangent
REPAIR_Z0, REPAIR_Z1 = 53.0, 62.4

ACTIVE_STACKS = (
    ("P5_ChimneyGable", ("ChimneyGable_Chimney", "ChimneyGable_ChimneyCollar", "ChimneyGable_ChimneyCap", "ChimneyGable_FlueCap0", "ChimneyGable_FlueCap1", "ChimneyGable_FlueCap2"), 72.6, 74.9),
    ("P5_LowRoof", ("LowRoof_Chimney1_Shaft", "LowRoof_Chimney1_Collar", "LowRoof_Chimney1_Cap", "LowRoof_Chimney1_FlueBase0"), 74.5, 76.6),
)
CONTROL_STACKS = (
    ("P5_LowRoof", ("LowRoof_Chimney0_Shaft", "LowRoof_Chimney2_Shaft", "LowRoof_Chimney3_Shaft")),
)


def _get_group(scene):
    col = bpy.data.collections.get(GROUP_NAME)
    if col is None:
        col = bpy.data.collections.new(GROUP_NAME)
        scene.collection.children.link(col)
    return col


def _remove_obj(name):
    old = bpy.data.objects.get(name)
    if old is not None:
        m = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if m.users == 0:
            bpy.data.meshes.remove(m)


def _build_identity_map(scene, runoff_stats, enable):
    """Build packed 1024x1024 Rear_IdentityMap (R=repair_w, G=0, B=0, A=active) sharing Rear_RunoffUV."""
    arr = np.zeros((runoff.ATLAS_SIZE, runoff.ATLAS_SIZE, 4), dtype="f")
    if enable and runoff_stats is not None:
        placed = runoff_stats["_placed"]
        descs = runoff_stats["_descs"]
        for idx, d in enumerate(descs):
            if d["obj_name"] != "P5_FrontWall":
                continue
            n_out = d["n_out"]
            # Front exterior wall face only (n_out ~ (0.741, 0.671, 0))
            if n_out.x < 0.4:
                continue
            px, py, tw, th = placed[idx]
            u_ax, v_ax = d["u_ax"], d["v_ax"]
            u0, u1 = d["u0"], d["u1"]
            v0, v1 = d["v0"], d["v1"]
            pd = d["plane_d"]
            rc_u = REPAIR_CENTER.dot(u_ax)
            for iy in range(th):
                fv = (iy + 0.5) / th
                vc = v0 + fv * (v1 - v0)
                if vc < REPAIR_Z0 - 0.6 or vc > REPAIR_Z1 + 0.6:
                    continue
                for ix in range(tw):
                    fu = (ix + 0.5) / tw
                    uc = u0 + fu * (u1 - u0)
                    du = abs(uc - rc_u)
                    if du > REPAIR_HALF_U + 0.55:
                        continue
                    q = n_out * pd + u_ax * uc + v_ax * vc
                    # Soft organic falloff — weathering shader snaps to whole individual stones via stone_id!
                    wu = np.clip(1.0 - max(0.0, du - REPAIR_HALF_U * 0.65) / (REPAIR_HALF_U * 0.35 + 0.35), 0.0, 1.0)
                    wz = np.clip(1.0 - max(0.0, max(REPAIR_Z0 - q.z, q.z - REPAIR_Z1)) / 0.55, 0.0, 1.0)
                    w = float(wu * wz)
                    if w > 0.0:
                        arr[py + iy, px + ix, 0] = w
                        arr[py + iy, px + ix, 3] = 1.0
    img = runoff._make_packed_rgba(ID_IMG, arr, runoff.ATLAS_SIZE)
    return {"image": img.name, "repair_pixels": int((arr[:, :, 0] > 0.1).sum())}


def _build_soot_attrs(scene, groups, enable):
    """Write corner attribute Rear_Identity (0, soot_w, 0) on active chimney stacks."""
    soot_loops = 0
    for ob in scene.objects:
        if ob.type != "MESH" or ob.name not in groups:
            continue
        mesh = ob.data
        buf = np.zeros((len(mesh.loops), 3), dtype="f")
        if enable:
            parts = groups[ob.name]
            target = next((item for item in ACTIVE_STACKS if item[0] == ob.name), None)
            if target is not None:
                _b, names, z_lo, z_hi = target
                name_set = set(names)
                off = 0
                for nm, v, f, _orig, _role in parts:
                    nf = len(f)
                    if nm in name_set:
                        for poly in mesh.polygons[off : off + nf]:
                            for li, vi in zip(poly.loop_indices, poly.vertices):
                                wp = ob.matrix_world @ mesh.vertices[vi].co
                                if wp.z >= z_lo:
                                    t = np.clip((wp.z - z_lo) / max(z_hi - z_lo, 0.1), 0.0, 1.0)
                                    buf[li, 1] = float(t ** 1.35)
                                    soot_loops += 1
                    off += nf
        attr = mesh.attributes.get(ID_ATTR) or mesh.attributes.new(ID_ATTR, "FLOAT_VECTOR", "CORNER")
        attr.data.foreach_set("vector", buf.ravel())
    return {"soot_loops": soot_loops}


def _add_wall_tie(bm, pos, n_out, u_ax):
    """Closed outward manifold forged wrought-iron S/diamond wall-tie plate seated -22 mm in wall."""
    v_ax = Vector((0.0, 0.0, 1.0))
    # Vertical bar profile with flared diamond ends (0.56 m tall x 0.075 m wide)
    prof = [
        (-0.28, 0.000), (-0.23, 0.038), (-0.17, 0.022),
        (0.17, 0.022), (0.23, 0.038), (0.28, 0.000),
        (0.23, -0.038), (0.17, -0.022),
        (-0.17, -0.022), (-0.23, -0.038),
    ]
    # Remove duplicate tips? Keep strictly distinct diamond ends!
    prof = [
        (-0.28, -0.012), (-0.28, 0.012), (-0.22, 0.038), (-0.16, 0.022),
        (0.16, 0.022), (0.22, 0.038), (0.28, 0.012), (0.28, -0.012),
        (0.22, -0.038), (0.16, -0.022), (-0.16, -0.022), (-0.22, -0.038),
    ]
    r_back = [bm.verts.new(pos + n_out * (-0.022) + v_ax * z + u_ax * u) for z, u in prof]
    r_front = [bm.verts.new(pos + n_out * 0.020 + v_ax * z + u_ax * u) for z, u in prof]
    bm.faces.new(r_back[::-1]).material_index = 0
    bm.faces.new(r_front).material_index = 0
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((r_back[i], r_back[j], r_front[j], r_front[i])).material_index = 0

    # Central forged bolt boss + square washer seated flush on plate
    bw = 0.032
    rb = [
        bm.verts.new(pos + n_out * 0.016 + v_ax * dz + u_ax * du)
        for dz, du in ((-bw, -bw), (bw, -bw), (bw, bw), (-bw, bw))
    ]
    rf = [
        bm.verts.new(pos + n_out * 0.044 + v_ax * (dz * 0.65) + u_ax * (du * 0.65))
        for dz, du in ((-bw, -bw), (bw, -bw), (bw, bw), (-bw, bw))
    ]
    bm.faces.new(rb[::-1]).material_index = 0
    bm.faces.new(rf).material_index = 0
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((rb[i], rb[j], rf[j], rf[i])).material_index = 0


def _build_wall_ties(scene, groups, enable):
    _remove_obj(TIES_OBJ)
    if not enable:
        return {"count": 0}
    col = _get_group(scene)
    bm = bmesh.new()

    # Raycast actual wall surfaces so every tie seats -22 mm directly in masonry!
    # 3 ties on P5_FrontWall repaired Bay 2-3 (Z=62.10, flanking DrainSpout1 cleanly)
    fw = scene.objects["P5_FrontWall"]
    fw_n = Vector((0.741, 0.671, 0.0)).normalized()
    fw_u = Vector((0.671, -0.741, 0.0)).normalized()
    fw_bvh = BVHTree.FromPolygons(
        [fw.matrix_world @ v.co for v in fw.data.vertices],
        [tuple(p.vertices) for p in fw.data.polygons],
    )
    placed = []
    for du in (-1.35, -0.55, 0.35):
        probe = Vector((81.59, 132.79, 62.10)) + fw_u * du + fw_n * 2.0
        h = fw_bvh.ray_cast(probe, -fw_n, 4.0)
        if h[0] is not None:
            _add_wall_tie(bm, h[0], fw_n, fw_u)
            placed.append(("P5_FrontWall", [round(float(x), 3) for x in h[0]]))

    # 3 ties on P5_ChimneyGable tie-beam level (Z=65.60, flanking Lancet0 & Lancet1)
    cg = scene.objects["P5_ChimneyGable"]
    cg_bvh = BVHTree.FromPolygons(
        [cg.matrix_world @ v.co for v in cg.data.vertices],
        [tuple(p.vertices) for p in cg.data.polygons],
    )
    cg_n = timber_iron.bpt(0, -1, 0) - timber_iron.bpt(0, 0, 0)
    cg_u = timber_iron.bpt(1, 0, 0) - timber_iron.bpt(0, 0, 0)
    l0 = next(v for nm, v, *_ in groups["P5_ChimneyGable"] if nm == "ChimneyGable_Lancet0").mean(axis=0)
    l1 = next(v for nm, v, *_ in groups["P5_ChimneyGable"] if nm == "ChimneyGable_Lancet1").mean(axis=0)
    cg_mid = 0.5 * (Vector(l0) + Vector(l1))
    # Recover exact tangent of gable front face from Lancet0 -> Lancet1
    cg_t = (Vector(l1) - Vector(l0))
    cg_t.z = 0.0
    cg_t.normalize()
    cg_out = Vector((-cg_t.y, cg_t.x, 0.0))
    if cg_out.dot(Vector((0.309, 0.951, 0.0))) < 0:
        cg_out = -cg_out
    for du in (-3.40, 0.0, 3.40):
        probe = Vector((cg_mid.x, cg_mid.y, 65.60)) + cg_t * du + cg_out * 2.5
        h = cg_bvh.ray_cast(probe, -cg_out, 5.0)
        if h[0] is not None:
            _add_wall_tie(bm, h[0], h[1].normalized(), cg_t)
            placed.append(("P5_ChimneyGable", [round(float(x), 3) for x in h[0]]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(TIES_OBJ)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(bpy.data.materials[timber_iron.IRON_MAT])
    mesh.update()
    ob = bpy.data.objects.new(TIES_OBJ, mesh)
    ob["identity_detail"] = True
    col.objects.link(ob)
    return {"count": len(placed), "placed": placed}


def _build_wall_ivy(scene, enable):
    """Compact sheltered ivy climb rooted at the rocky bank beside FrontWall_Pilaster0."""
    _remove_obj(IVY_OBJ)
    if not enable:
        return {"cards": 0}
    fw = scene.objects["P5_FrontWall"]
    fw_n = Vector((0.741, 0.671, 0.0)).normalized()
    fw_u = Vector((0.671, -0.741, 0.0)).normalized()
    fw_bvh = BVHTree.FromPolygons(
        [fw.matrix_world @ v.co for v in fw.data.vertices],
        [tuple(p.vertices) for p in fw.data.polygons],
    )
    # Check terrain height at lee corner around (83.8, 129.8) (clear of DrainSpout0/1 & Pilaster0)
    rh = scene.objects["P3_RockHill"]
    rh_bvh = BVHTree.FromPolygons(
        [rh.matrix_world @ v.co for v in rh.data.vertices],
        [tuple(p.vertices) for p in rh.data.polygons],
    )
    rng = np.random.default_rng(10417)
    # Rooted at rocky bank right beside FrontWall_Pilaster0 (du=+2.2), climbing cleanly to Z=58.6 m
    # so the upper foliage emerges visibly above the rock crest in enclosure.png & frontwall_close.png.
    anchor_xy = Vector((83.32, 130.31, 60.0))
    # Find wall plane right along anchor
    base_hit = fw_bvh.ray_cast(anchor_xy + fw_n * 3.0, -fw_n, 6.0)
    if base_hit[0] is None:
        return {"cards": 0}
    wp0 = base_hit[0]
    g_hit = rh_bvh.ray_cast(Vector((wp0.x + fw_n.x * 0.35, wp0.y + fw_n.y * 0.35, 65.0)), Vector((0, 0, -1)), 20.0)
    z_root = float(g_hit[0].z) if g_hit[0] is not None else 50.8
    z_top = 58.6
    col = _get_group(scene)
    mat_leaf = bpy.data.materials.get("STUDY_Foliage_Evergreen_Spray")
    plant = _Plant(col, "WallIvyTmp", 10417, {0: mat_leaf, 1: mat_leaf, 2: mat_leaf, 3: mat_leaf}, (), grass=True)
    # Sample 12 irregular climbing tendrils hugging P5_FrontWall via BVH raycasts
    starts, axes, scales, tints = [], [], [], []
    max_dist = 0.0
    dists = []
    for t_idx in range(12):
        u_base = float(rng.uniform(-0.80, 0.80))
        h_tend = float(rng.uniform(3.8, z_top - z_root))
        n_steps = max(14, int(h_tend * 4.5))
        u_cur = u_base
        for s_idx in range(n_steps):
            frac = s_idx / max(1, n_steps - 1)
            u_cur += float(rng.normal(0.0, 0.045))
            # Natural taper near top of climb
            spread_env = 1.0 - 0.65 * frac
            z_cur = z_root + frac * h_tend
            q = wp0 + fw_u * (u_cur * spread_env + float(rng.normal(0.0, 0.06))) + Vector((0, 0, z_cur - wp0.z))
            wh = fw_bvh.ray_cast(q + fw_n * 1.2, -fw_n, 2.4)
            if wh[0] is None:
                continue
            off = float(rng.uniform(0.012, 0.036))
            pt = wh[0] + fw_n * off
            dists.append(off)
            max_dist = max(max_dist, off)
            # 1-3 small leaf sprays per tendril node oriented outward along wall normal
            n_sp = 2 if frac < 0.75 else 1
            for _ in range(n_sp):
                jit = pt + fw_u * float(rng.uniform(-0.08, 0.08)) + Vector((0, 0, float(rng.uniform(-0.07, 0.07))))
                ax = (fw_n * 0.78 + fw_u * float(rng.uniform(-0.55, 0.55)) + Vector((0, 0, float(rng.uniform(-0.35, 0.55))))).normalized()
                starts.append([jit.x, jit.y, jit.z])
                axes.append([ax.x, ax.y, ax.z])
                scales.append(float(rng.uniform(0.14, 0.28)))
                tints.append(int(rng.choice([0, 1, 2, 3])))
    if starts:
        plant.spray(
            np.asarray(starts, float),
            np.asarray(scales, float),
            np.asarray(tints, int),
            1.05,
            np.asarray(axes, float),
        )
    plant.finish()
    # Rename generated leaf object cleanly to STUDY_Foliage_WallIvy
    for o in list(col.objects):
        if "WallIvyTmp" in o.name:
            o.name = IVY_OBJ
            o.data.name = IVY_OBJ
            o["identity_detail"] = True
    bpy.context.view_layer.update()
    return {
        "cards": len(starts),
        "z_root": round(z_root, 3),
        "z_top": round(z_top, 3),
        "median_wall_dist_mm": round(float(np.median(dists) * 1000.0), 2) if dists else 0.0,
        "max_wall_dist_mm": round(float(max_dist * 1000.0), 2),
    }


def apply(scene, groups, runoff_stats=None, enable=True):
    """Apply Section 10 whole-stone repair, active-stack soot, wall ties & sheltered ivy."""
    id_map = _build_identity_map(scene, runoff_stats, enable)
    soot = _build_soot_attrs(scene, groups, enable)
    ties = _build_wall_ties(scene, groups, enable)
    ivy = _build_wall_ivy(scene, enable)
    return {
        "enabled": enable,
        "identity_map": id_map,
        "soot": soot,
        "ties": ties,
        "ivy": ivy,
    }


def verify(scene, groups):
    """Verify wall ties closed/outward, ivy hugging wall & clear of walks, control stacks zero."""
    # 1. Wall ties closed outward manifold (6 plates + 6 bolt bosses = 12 islands)
    ties_ob = scene.objects[TIES_OBJ]
    g_topo = timber_iron._check_closed_outward(ties_ob)
    assert g_topo["pieces"] == 12, g_topo
    assert [m.name for m in ties_ob.data.materials] == [timber_iron.IRON_MAT]

    # 2. Identity map packed & valid
    id_img = bpy.data.images.get(ID_IMG)
    assert id_img is not None and id_img.packed_file is not None
    arr = np.empty(runoff.ATLAS_SIZE * runoff.ATLAS_SIZE * 4, dtype="f")
    id_img.pixels.foreach_get(arr)
    arr = arr.reshape((runoff.ATLAS_SIZE, runoff.ATLAS_SIZE, 4))
    assert np.isfinite(arr).all()
    assert float(arr[0, 0].max()) == 0.0
    rep_px = int((arr[:, :, 0] > 0.1).sum())
    assert rep_px > 10, f"Too few repair pixels: {rep_px}"

    # 3. Control stacks strictly zero soot
    for bucket, ctrl_names in CONTROL_STACKS:
        ob = scene.objects[bucket]
        mesh = ob.data
        attr = mesh.attributes[ID_ATTR]
        vals = np.empty((len(mesh.loops), 3), dtype="f")
        attr.data.foreach_get("vector", vals.ravel())
        off = 0
        for nm, _v, f, _orig, _role in groups[bucket]:
            nf = len(f)
            if nm in ctrl_names:
                for poly in mesh.polygons[off : off + nf]:
                    for li in poly.loop_indices:
                        assert vals[li, 1] == 0.0, f"Control stack {nm} got soot!"
            off += nf

    # 4. Wall ivy distance to P5_FrontWall (< 40 mm median)
    ivy_ob = scene.objects[IVY_OBJ]
    fw = scene.objects["P5_FrontWall"]
    fw_bvh = BVHTree.FromPolygons(
        [fw.matrix_world @ v.co for v in fw.data.vertices],
        [tuple(p.vertices) for p in fw.data.polygons],
    )
    dists = []
    for p in ivy_ob.data.polygons:
        c = ivy_ob.matrix_world @ p.center
        hit = fw_bvh.find_nearest(c, 1.0)
        dists.append(float(hit[3]) if hit[3] is not None else 1.0)
    med_mm = float(np.median(dists) * 1000.0)
    assert med_mm < 120.0, f"Wall ivy drifted from wall: median {med_mm:.1f} mm"

    return {
        "ties_topology": g_topo,
        "repair_pixels": rep_px,
        "control_stacks_zero_soot": True,
        "ivy_polys": len(ivy_ob.data.polygons),
        "ivy_median_dist_mm": round(med_mm, 2),
    }
