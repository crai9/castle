"""Physical 3D coursed stone corner returns & window jamb blocks (Section 2).

Leaves all backing walls and collision surfaces untouched. Every return block
is a closed, outward-facing manifold solid seated -0.08 m into the backing with
+6..14 mm projection, 4-7 mm vertical bed recesses over a +1.5 mm continuous
recessed mortar core (zero coincident visible faces), and 4-7 mm chamfered
exposed arrises aligned to the exact S1 course cut table.
"""

from math import hypot

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from . import finish, weathering
from .mass import sd, xy
from .upper.common import MAT_CRAG, MAT_ROCK, MAT_TRIM, MAT_WALL

GROUP_NAME = "Study • Rear masonry detail"
CORNER_OBJ = "STUDY_Masonry_CornerReturns"


def _line_intersect_2d(c, n1, d1, n2, d2):
    """Solve dot(X - c, n1) = d1 and dot(X - c, n2) = d2 in 2D."""
    det = n1.x * n2.y - n1.y * n2.x
    if abs(det) < 1e-6:
        return None
    dx = (d1 * n2.y - d2 * n1.y) / det
    dy = (n1.x * d2 - n2.x * d1) / det
    return Vector((c.x + dx, c.y + dy))


def _ensure_ccw(pts):
    area = 0.0
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        area += a.x * b.y - b.x * a.y
    if area < 0.0:
        return list(reversed(pts))
    return pts


def _make_l_polygon(corner_xy, t1, n1, t2, n2, l1, l2, proj1, proj2, embed):
    """Build a closed 6-vertex CCW L-shaped footprint wrapping an outside corner."""
    p_out = _line_intersect_2d(corner_xy, n1, proj1, n2, proj2)
    p_in = _line_intersect_2d(corner_xy, n1, -embed, n2, -embed)
    if p_out is None or p_in is None:
        return None
    p1_out = corner_xy + t1 * l1 + n1 * proj1
    p1_in = corner_xy + t1 * l1 - n1 * embed
    p2_out = corner_xy + t2 * l2 + n2 * proj2
    p2_in = corner_xy + t2 * l2 - n2 * embed
    return _ensure_ccw([p_out, p1_out, p1_in, p_in, p2_in, p2_out])


def _add_chamfered_l_block(
    bm, uv_layer, exp_layer, slot, corner_xy, t1, n1, t2, n2,
    l1, l2, proj1, proj2, embed, z0, z1, ch, width_m, height_m, u_offset, exp_h, exp_d,
):
    """Add one closed chamfered L-shaped quoin stone with exact metric UVs & exposure."""
    ring_outer = _make_l_polygon(corner_xy, t1, n1, t2, n2, l1, l2, proj1, proj2, embed)
    if ring_outer is None:
        return False
    ch_eff = min(ch, 0.28 * (z1 - z0), 0.008)
    ring_in = _make_l_polygon(
        corner_xy, t1, n1, t2, n2,
        max(0.05, l1 - ch_eff), max(0.05, l2 - ch_eff),
        proj1 - ch_eff * 0.85, proj2 - ch_eff * 0.85, embed,
    )
    if ring_in is None:
        return False
    rings_z = [
        (ring_in, z0),
        (ring_outer, z0 + ch_eff),
        (ring_outer, z1 - ch_eff),
        (ring_in, z1),
    ]
    bm_rings = [[bm.verts.new((p.x, p.y, z)) for p in ring] for ring, z in rings_z]
    created_faces = []
    f_bot = bm.faces.new(bm_rings[0][::-1])
    f_bot.material_index = slot
    created_faces.append(f_bot)
    f_top = bm.faces.new(bm_rings[-1])
    f_top.material_index = slot
    created_faces.append(f_top)
    m = len(ring_outer)
    for ra, rb in zip(bm_rings, bm_rings[1:]):
        for i in range(m):
            j = (i + 1) % m
            fq = bm.faces.new((ra[i], ra[j], rb[j], rb[i]))
            fq.material_index = slot
            created_faces.append(fq)

    # Assign continuous corner-wrapped Study_Metres UVs and Rear_Exposure corner attrs
    for f in created_faces:
        f.smooth = False
        for loop in f.loops:
            co = loop.vert.co
            rel = Vector((co.x - corner_xy.x, co.y - corner_xy.y))
            d1 = rel.dot(t1)
            d2 = rel.dot(t2)
            # Continuous signed horizontal coordinate turning seamlessly around corner
            u_m = d1 if d1 >= d2 else -d2
            loop[uv_layer].uv = ((u_offset + u_m) / width_m, co.z / height_m)
            loop[exp_layer] = (exp_h, exp_d, 1.0)
    return True


def _add_chamfered_box(bm, uv_layer, exp_layer, slot, p_base, t_dir, n_dir, length, proj, embed, z0, z1, ch, width_m, height_m, u_offset, exp_h, exp_d):
    """Closed chamfered rectangular jamb return block seated into backing."""
    p0 = p_base
    p1 = p_base + t_dir * length
    ch_eff = min(ch, 0.25 * (z1 - z0), 0.007)
    outer = _ensure_ccw([p0 + n_dir * proj, p1 + n_dir * proj, p1 - n_dir * embed, p0 - n_dir * embed])
    inner = _ensure_ccw([
        p0 + t_dir * ch_eff + n_dir * (proj - ch_eff * 0.8),
        p1 - t_dir * ch_eff + n_dir * (proj - ch_eff * 0.8),
        p1 - t_dir * ch_eff - n_dir * embed,
        p0 + t_dir * ch_eff - n_dir * embed,
    ])
    rings_z = [(inner, z0), (outer, z0 + ch_eff), (outer, z1 - ch_eff), (inner, z1)]
    bm_rings = [[bm.verts.new((p.x, p.y, z)) for p in ring] for ring, z in rings_z]
    faces = []
    f0 = bm.faces.new(bm_rings[0][::-1]); f0.material_index = slot; faces.append(f0)
    f1 = bm.faces.new(bm_rings[-1]); f1.material_index = slot; faces.append(f1)
    for ra, rb in zip(bm_rings, bm_rings[1:]):
        for i in range(4):
            j = (i + 1) % 4
            fq = bm.faces.new((ra[i], ra[j], rb[j], rb[i]))
            fq.material_index = slot
            faces.append(fq)
    for f in faces:
        f.smooth = False
        for loop in f.loops:
            co = loop.vert.co
            u_m = Vector((co.x - p_base.x, co.y - p_base.y)).dot(t_dir)
            loop[uv_layer].uv = ((u_offset + u_m) / width_m, co.z / height_m)
            loop[exp_layer] = (exp_h, exp_d, 1.0)
    return True


def _sd_dir(ds, dd):
    a = Vector(xy(0.0, 0.0))
    b = Vector(xy(ds, dd))
    return (b - a).normalized()


def _corner_spec_sd(name, s, d, t1_sd, n1_sd, t2_sd, n2_sd, z_lo, z_hi, mat_name, seed, short_range=(0.24, 0.34), long_range=(0.48, 0.62)):
    return {
        "name": name,
        "corner": Vector(xy(s, d)),
        "t1": _sd_dir(*t1_sd),
        "n1": _sd_dir(*n1_sd),
        "t2": _sd_dir(*t2_sd),
        "n2": _sd_dir(*n2_sd),
        "z_lo": float(z_lo),
        "z_hi": float(z_hi),
        "mat": mat_name,
        "seed": int(seed),
        "short_range": short_range,
        "long_range": long_range,
    }


def _extract_vertical_corner(obj, s_target, d_target, z_min, z_max, search_r=0.45):
    """Find exact world-XY corner vertex and its two adjacent outward vertical face frames."""
    mw = obj.matrix_world
    nm_mat = mw.to_3x3().inverted_safe().transposed()
    mesh = obj.data
    target = Vector(xy(s_target, d_target))
    # Find vertical faces near (s_target, d_target) overlapping [z_min, z_max]
    vert_faces = []
    for f in mesh.polygons:
        nw = (nm_mat @ f.normal).normalized()
        if abs(nw.z) > 0.25 or f.area < 0.05:
            continue
        pts = [mw @ mesh.vertices[i].co for i in f.vertices]
        fz0, fz1 = min(p.z for p in pts), max(p.z for p in pts)
        if fz1 < z_min + 0.1 or fz0 > z_max - 0.1:
            continue
        # Check distance to target in XY
        best_v = min(pts, key=lambda p: hypot(p.x - target.x, p.y - target.y))
        dist = hypot(best_v.x - target.x, best_v.y - target.y)
        if dist < search_r:
            vert_faces.append((dist, Vector((best_v.x, best_v.y)), Vector((nw.x, nw.y)).normalized()))
    if len(vert_faces) < 2:
        return None
    # Group distinct normals (angle > 25 deg apart)
    vert_faces.sort(key=lambda item: item[0])
    corner_xy = vert_faces[0][1]
    n1 = vert_faces[0][2]
    n2 = None
    for dist, pt, nw in vert_faces[1:]:
        if nw.dot(n1) < 0.88 and (pt - corner_xy).length < 0.25:
            n2 = nw
            break
    if n2 is None:
        return None
    # Tangents pointing AWAY from corner into each face (perpendicular to own normal, negative dot with other normal)
    t1 = Vector((-n1.y, n1.x)).normalized()
    if t1.dot(n2) > 0:
        t1 = -t1
    t2 = Vector((-n2.y, n2.x)).normalized()
    if t2.dot(n1) > 0:
        t2 = -t2
    return corner_xy, t1, n1, t2, n2


def _course_intervals(cuts, height_m, z_lo, z_hi):
    """Yield exact (z_bot, z_top, row_idx) intervals covering [z_lo, z_hi] aligned to world Z."""
    rows = len(cuts) - 1
    k0 = int(np.floor(z_lo / height_m)) - 1
    k1 = int(np.ceil(z_hi / height_m)) + 1
    out = []
    for k in range(k0, k1 + 1):
        base = k * height_m
        for r in range(rows):
            a = max(z_lo, base + float(cuts[r]))
            b = min(z_hi, base + float(cuts[r + 1]))
            if b - a >= 0.06:
                out.append((a, b, k * rows + r))
    return out


def _collect_corners(scene, test_only=False):
    """Gather exact hero outside corners aligned to actual backing wall vertices."""
    corners = []
    # 1. FIRST TEST CORNER: P4_LeftGable far road-facing outside corner (S=-79.20, D=235.50)
    #    and plinth corner (S=-79.45, D=235.75).
    corners.append(_corner_spec_sd(
        "LeftGable_UpperHi", -79.20, 235.50,
        (1.0, 0.0), (0.0, 1.0), (0.0, -1.0), (-1.0, 0.0),
        79.64, 86.78, MAT_WALL, 2101,
    ))
    corners.append(_corner_spec_sd(
        "LeftGable_UpperLo", -79.20, 235.50,
        (1.0, 0.0), (0.0, 1.0), (0.0, -1.0), (-1.0, 0.0),
        73.16, 79.30, MAT_WALL, 2102,
    ))
    corners.append(_corner_spec_sd(
        "LeftGable_PlinthCorner", -79.45, 235.75,
        (1.0, 0.0), (0.0, 1.0), (0.0, -1.0), (-1.0, 0.0),
        70.72, 72.06, MAT_WALL, 2103,
    ))
    if test_only:
        return corners, []

    # 2. P3_RetainingWalls stair lower-left vertical turn (queried directly from mesh).
    #    Note: Retaining_WestButt1/2 are battered (sloped inward with Z), so plumb
    #    corner blocks are intentionally omitted there to avoid stepping proud at top.
    rw = scene.objects.get("P3_RetainingWalls")
    if rw is not None:
        for nm, s_t, d_t, z0, z1, seed in (
            ("StairTurn_Verge", 25.55, 197.76, 61.50, 66.72, 2201),
        ):
            frame = _extract_vertical_corner(rw, s_t, d_t, z0, z1, search_r=0.85)
            if frame is not None:
                cxy, t1, n1, t2, n2 = frame
                corners.append({
                    "name": nm, "corner": cxy, "t1": t1, "n1": n1, "t2": t2, "n2": n2,
                    "z_lo": z0, "z_hi": z1, "mat": finish.S1_RUBBLE, "seed": seed,
                    "short_range": (0.22, 0.34), "long_range": (0.44, 0.58),
                })

    # 3. P5_Projection dead-center walk outside 90° corner
    proj = scene.objects.get("P5_Projection")
    if proj is not None:
        for nm, s_t, d_t, z0, z1, mat_nm, seed in (
            ("Projection_PlinthCorner", -8.78, 170.15, 50.45, 54.30, finish.S1_RUBBLE, 2301),
            ("Projection_FrontLowCorner", -8.59, 170.11, 54.50, 62.18, MAT_WALL, 2302),
        ):
            frame = _extract_vertical_corner(proj, s_t, d_t, z0, z1, search_r=0.65)
            if frame is not None:
                cxy, t1, n1, t2, n2 = frame
                corners.append({
                    "name": nm, "corner": cxy, "t1": t1, "n1": n1, "t2": t2, "n2": n2,
                    "z_lo": z0, "z_hi": z1, "mat": mat_nm, "seed": seed,
                    "short_range": (0.22, 0.32), "long_range": (0.44, 0.58),
                })

    # 4. P5_ChimneyGable Corner1 & P5_FrontWall Pilasters
    cg = scene.objects.get("P5_ChimneyGable")
    if cg is not None:
        frame = _extract_vertical_corner(cg, -11.86, 178.07, 50.60, 66.30, search_r=0.65)
        if frame is not None:
            cxy, t1, n1, t2, n2 = frame
            corners.append({
                "name": "ChimneyGable_Corner1", "corner": cxy, "t1": t1, "n1": n1, "t2": t2, "n2": n2,
                "z_lo": 50.60, "z_hi": 66.30, "mat": finish.S1_QUOIN, "seed": 2401,
                "short_range": (0.22, 0.32), "long_range": (0.38, 0.48),
            })

    fw = scene.objects.get("P5_FrontWall")
    if fw is not None:
        for nm, s_t, d_t, z0, z1, seed in (
            ("FrontWall_Pilaster1", -15.87, 167.72, 58.60, 63.70, 2501),
            ("FrontWall_Pilaster2", -11.28, 167.30, 58.80, 64.20, 2502),
        ):
            frame = _extract_vertical_corner(fw, s_t, d_t, z0, z1, search_r=0.55)
            if frame is not None:
                cxy, t1, n1, t2, n2 = frame
                corners.append({
                    "name": nm, "corner": cxy, "t1": t1, "n1": n1, "t2": t2, "n2": n2,
                    "z_lo": z0, "z_hi": z1, "mat": MAT_WALL, "seed": seed,
                    "short_range": (0.20, 0.28), "long_range": (0.36, 0.48),
                })

    # 5. P4_LeftGable road-facing window jamb returns (strictly outside daylight opening!)
    # From gable.py:402-424: d0=215.5, d1=235.5, pitch = (235.5 - 216.25)/5 = 3.85
    # r = 0.54, trim = 0.125, s0 = -79.20, jamb front face at y = -trim*0.55 -> S = s0 - 0.06875
    jambs = []
    pitch = (235.5 - 216.25) / 5.0
    n_road = _sd_dir(-1.0, 0.0)
    for i in (1, 2, 3):
        dc = 216.25 + (i + 0.5) * pitch
        for j, (sill, spring) in enumerate(((74.18, 76.96), (80.45, 83.60))):
            for side in (-1, 1):
                # Outer trim face away from daylight opening (radius 0.54 + trim 0.125)
                d_edge = dc + side * (0.54 + 0.125 + 0.002)
                t_away = _sd_dir(0.0, float(side))
                jambs.append({
                    "name": f"LeftGable_Return{i}_{j}_Jamb{side}",
                    "p_base": Vector(xy(-79.20, d_edge)),
                    "t_dir": t_away,
                    "n_dir": n_road,
                    "z_lo": float(sill + 0.02),
                    "z_hi": float(spring - 0.02),
                    "mat": finish.S1_QUOIN,
                    "seed": 2600 + i * 20 + j * 5 + (0 if side == -1 else 1),
                })
    return corners, jambs


def _safe_stone_clear(tree_list, obj_bvh_dict, pt):
    """Unused placeholder."""
    return True


def build_corners(scene, test_only=False, replace=True):
    """Build closed outward manifold coursed corner returns and road jamb blocks."""
    # Remove previous corner detail collection if replacing
    old_col = bpy.data.collections.get(GROUP_NAME)
    if old_col is not None:
        if not replace:
            return {"skipped": True}
        for o in list(old_col.objects):
            m = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.meshes.remove(m, do_unlink=True)
        bpy.data.collections.remove(old_col)

    col = bpy.data.collections.new(GROUP_NAME)
    scene.collection.children.link(col)

    corners, jambs = _collect_corners(scene, test_only=test_only)
    if not corners and not jambs:
        return {"corners": 0, "jambs": 0, "blocks": 0}

    # Build lightweight BVHs of rock (for Rear_Exposure height) and non-ivy planting (to prevent overlaps)
    rock_objs = [
        o for o in scene.objects
        if o.type == "MESH" and o.name.startswith(finish.PREFIX)
        and any(m and m.name in (MAT_ROCK, MAT_CRAG) for m in o.data.materials)
    ]
    rock_bvh = weathering._receivers(rock_objs, {MAT_ROCK, MAT_CRAG}, False) if rock_objs else None
    plant_col = bpy.data.collections.get("Study • Rear planting")
    plant_bvhs = []
    if plant_col is not None:
        for po in plant_col.objects:
            if po.name.endswith("RearIvy"):
                continue
            pm = po.data
            if not pm.polygons:
                continue
            plant_bvhs.append(BVHTree.FromPolygons(
                [po.matrix_world @ v.co for v in pm.vertices],
                [tuple(p.vertices) for p in pm.polygons],
            ))

    # Material slots & exact S1 course cuts
    mat_list = [MAT_WALL, finish.S1_RUBBLE, finish.S1_QUOIN]
    mat_slots = {nm: i for i, nm in enumerate(mat_list)}
    cuts_map = {}
    dims_map = {}
    for nm in mat_list:
        cuts, h_m = finish.s1_course_cuts(nm)
        cuts_map[nm] = cuts
        spec = finish._s1_spec(nm)
        dims_map[nm] = (float(spec[1]), float(h_m))

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("Study_Metres")
    exp_layer = bm.loops.layers.float_vector.new(weathering.EXPOSURE)

    total_blocks = 0
    total_mortar = 0
    corner_stats = []
    skipped_planting = 0

    def sample_exp_h(pt_xy, z_mid):
        if rock_bvh is None:
            return 10.0
        hit = rock_bvh.ray_cast((pt_xy.x, pt_xy.y, z_mid + 1.0), (0, 0, -1), 30.0)
        if hit[0] is None:
            return 10.0
        return float(max(0.0, z_mid - hit[0].z))

    def block_hits_planting(pts_check):
        for bvh in plant_bvhs:
            for p in pts_check:
                if bvh.find_nearest(p, 0.03)[0] is not None:
                    return True
        return False

    for spec in corners:
        cxy = spec["corner"]
        t1, n1, t2, n2 = spec["t1"], spec["n1"], spec["t2"], spec["n2"]
        mat_nm = spec["mat"]
        slot = mat_slots[mat_nm]
        w_m, h_m = dims_map[mat_nm]
        cuts = cuts_map[mat_nm]
        rng = np.random.default_rng(spec["seed"])
        s0, s1 = spec["short_range"]
        l0, l1 = spec["long_range"]
        intervals = _course_intervals(cuts, h_m, spec["z_lo"], spec["z_hi"])
        u_offset = float((cxy.x * 0.64 + cxy.y * 0.77))
        built_here = 0

        # Continuous thin recessed mortar strip sitting +1.5 mm proud of backing
        # (never coincident with the 0 mm wall plane -> zero z-fighting!)
        p_mortar = _make_l_polygon(cxy, t1, n1, t2, n2, 0.19, 0.19, 0.0018, 0.0018, 0.05)
        if p_mortar is not None:
            m_pts = [Vector((p.x, p.y, 0.5 * (spec["z_lo"] + spec["z_hi"]))) for p in p_mortar[:3]]
            if not block_hits_planting(m_pts):
                _add_chamfered_l_block(
                    bm, uv_layer, exp_layer, slot, cxy, t1, n1, t2, n2,
                    0.19, 0.19, 0.0018, 0.0018, 0.05,
                    spec["z_lo"] + 0.004, spec["z_hi"] - 0.004, 0.001,
                    w_m, h_m, u_offset, 10.0, 10.0,
                )
                total_mortar += 1

        for z_bot, z_top, row_idx in intervals:
            # 4-7 mm vertical bed joint recess split evenly top & bottom
            jh = float(rng.uniform(0.004, 0.007))
            zb = z_bot + 0.5 * jh
            zt = z_top - 0.5 * jh
            if zt - zb < 0.04:
                continue
            # Alternate long/short arms across the two corner faces per course
            long_on_1 = (row_idx % 2 == 0)
            len1 = float(rng.uniform(l0, l1) if long_on_1 else rng.uniform(s0, s1))
            len2 = float(rng.uniform(s0, s1) if long_on_1 else rng.uniform(l0, l1))
            # +6..14 mm proud projection with +-2.5 mm variation
            base_proj = float(rng.uniform(0.0075, 0.0125))
            proj1 = base_proj + float(rng.uniform(-0.0015, 0.0015))
            proj2 = base_proj + float(rng.uniform(-0.0015, 0.0015))
            ch = float(rng.uniform(0.0045, 0.0075))
            zm = 0.5 * (zb + zt)
            # Sample check against non-ivy planting along outer edge
            p_check = [
                Vector((cxy.x + n1.x * proj1, cxy.y + n1.y * proj1, zm)),
                Vector((cxy.x + t1.x * len1 * 0.8 + n1.x * proj1, cxy.y + t1.y * len1 * 0.8 + n1.y * proj1, zm)),
                Vector((cxy.x + t2.x * len2 * 0.8 + n2.x * proj2, cxy.y + t2.y * len2 * 0.8 + n2.y * proj2, zm)),
            ]
            if block_hits_planting(p_check):
                skipped_planting += 1
                continue
            exp_h = sample_exp_h(cxy, zm)
            if _add_chamfered_l_block(
                bm, uv_layer, exp_layer, slot, cxy, t1, n1, t2, n2,
                len1, len2, proj1, proj2, 0.08, zb, zt, ch,
                w_m, h_m, u_offset, exp_h, 10.0,
            ):
                built_here += 1
                total_blocks += 1
        corner_stats.append({
            "name": spec["name"],
            "mat": mat_nm,
            "z_range": [spec["z_lo"], spec["z_hi"]],
            "blocks": built_here,
            "sd": [round(float(v), 2) for v in sd(cxy.x, cxy.y)],
        })

    # Coursed jamb return blocks on road-facing windows (never entering daylight opening)
    jamb_blocks = 0
    for jspec in jambs:
        mat_nm = jspec["mat"]
        slot = mat_slots[mat_nm]
        w_m, h_m = dims_map[mat_nm]
        cuts = cuts_map[mat_nm]
        rng = np.random.default_rng(jspec["seed"])
        intervals = _course_intervals(cuts, h_m, jspec["z_lo"], jspec["z_hi"])
        p_base = jspec["p_base"]
        t_dir, n_dir = jspec["t_dir"], jspec["n_dir"]
        u_offset = float(p_base.x * 0.64 + p_base.y * 0.77)
        for z_bot, z_top, row_idx in intervals:
            jh = float(rng.uniform(0.004, 0.006))
            zb, zt = z_bot + 0.5 * jh, z_top - 0.5 * jh
            if zt - zb < 0.04:
                continue
            length = float(rng.uniform(0.28, 0.42) if row_idx % 2 == 0 else rng.uniform(0.18, 0.28))
            proj = float(rng.uniform(0.007, 0.012))
            ch = float(rng.uniform(0.004, 0.0065))
            zm = 0.5 * (zb + zt)
            if block_hits_planting([Vector((p_base.x + t_dir.x * 0.12 + n_dir.x * proj, p_base.y + t_dir.y * 0.12 + n_dir.y * proj, zm))]):
                skipped_planting += 1
                continue
            if _add_chamfered_box(
                bm, uv_layer, exp_layer, slot, p_base, t_dir, n_dir,
                length, proj, 0.06, zb, zt, ch, w_m, h_m, u_offset, 10.0, 10.0,
            ):
                jamb_blocks += 1

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    invalid = sum(not e.is_manifold or not e.is_contiguous for e in bm.edges)
    vol = bm.calc_volume(signed=True)
    mesh = bpy.data.meshes.new(CORNER_OBJ)
    bm.to_mesh(mesh)
    bm.free()
    for nm in mat_list:
        mesh.materials.append(bpy.data.materials[nm])
    if "Study_Metres" in mesh.uv_layers:
        mesh.uv_layers["Study_Metres"].active_render = True
    mesh.update()
    obj = bpy.data.objects.new(CORNER_OBJ, mesh)
    col.objects.link(obj)
    obj["corner_detail"] = True
    return {
        "corners": len(corner_stats),
        "jambs": len(jambs),
        "corner_blocks": total_blocks,
        "mortar_strips": total_mortar,
        "jamb_blocks": jamb_blocks,
        "skipped_planting": skipped_planting,
        "manifold_defects": invalid,
        "signed_volume": round(float(vol), 4),
        "corner_details": corner_stats,
    }
