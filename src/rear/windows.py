"""Rear window backing audit, deterministic room grouping and opening-local UVs."""

from collections import Counter
import hashlib
import re

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

from study import masonry

WINDOW_UV = "Rear_WindowUV"
WINDOW_ROOM = "Rear_WindowRoom"
WARM_MAT = "Rear_WarmGlass"
GLASS_MAT = masonry.PANE

# Explicit room keys for the 22 occupied Rear_WarmGlass parts.
# Lights sharing a chamber receive identical room intensity, warmth and phase.
WARM_ROOM_MAP = {
    "HighBlock_Triple0Glass1": ("P3_HighBlock", "Triple0"),
    "HighBlock_Triple1FanGlass2": ("P3_HighBlock", "Triple1"),
    "HighLantern_Loop0_1Glass": ("P3_HighLantern", "Loop0"),
    "HighLantern_GreatWarm0": ("P3_HighLantern", "GreatHall"),
    "HighLantern_GreatWarm1": ("P3_HighLantern", "GreatHall"),
    "BackRoof_YardLow_1": ("P4_BackRoof", "YardLow_1"),
    "Cross_ForeBay_Dormer2_Glass": ("P4_Cross", "ForeBay_Dormer2"),
    "LeftGable_WinQuarry": ("P4_LeftGable", "GreatWin"),
    "LeftGable_YardEnd1_1": ("P4_LeftGable", "YardEnd1"),
    "LeftLantern_LitStage0_6": ("P4_LeftLantern", "Stage0"),
    "LeftLantern_LitStage2_6": ("P4_LeftLantern", "Stage2"),
    "LeftLantern_LitStage3_7": ("P4_LeftLantern", "Stage3"),
    "LeftLantern_LitTwin0_7": ("P4_LeftLantern", "Twin0"),
    "Middle_Lit1_5": ("P4_Middle", "SevenBay_East"),
    "Middle_Lit-1_6": ("P4_Middle", "SevenBay_East"),
    "Middle_Lit1_6": ("P4_Middle", "SevenBay_East"),
    "Middle_LitEye": ("P4_Middle", "SevenBay_Eye"),
    "Middle_YardLow_4": ("P4_Middle", "YardLow_4"),
    "Middle_YardEnd_0": ("P4_Middle", "YardEnd_0"),
    "Middle_ForeEye_0": ("P4_Middle", "ForeEye_0"),
    "Step_Dormer1_Glass": ("P4_Step", "Dormer1"),
    "Step_Lights_2": ("P4_Step", "StepHall_2"),
}

# Tuned modest intensity range for key hero windows so room-to-room hierarchy
# reads naturally without blowing out highlights or glowing adjacent reveals.
_HERO_INTENSITY = {
    ("P4_Step", "StepHall_2"): 0.54,
    ("P4_Step", "Dormer1"): 0.44,
    ("P4_LeftGable", "GreatWin"): 0.58,
    ("P4_Middle", "SevenBay_East"): 0.48,
    ("P4_Middle", "SevenBay_Eye"): 0.40,
    ("P3_HighLantern", "GreatHall"): 0.62,
    ("P3_HighBlock", "Triple0"): 0.46,
    ("P3_HighBlock", "Triple1"): 0.52,
    ("P4_LeftLantern", "Stage0"): 0.42,
    ("P4_LeftLantern", "Stage2"): 0.54,
    ("P4_LeftLantern", "Stage3"): 0.50,
    ("P4_LeftLantern", "Twin0"): 0.46,
}

# Representative unoccupied bays audited alongside all 22 occupied panes.
AUDIT_UNOCCUPIED = (
    "LeftGable_Win_Glass",
    "LeftGable_Return0_0_Glass",
    "LeftShoulder_Bay0_0_0_Glass",
    "HighRange_NE_LowRec_1",
    "HighRange_NE_UpRec_1",
    "HighLantern_GreatGlass",
    "Middle_WinBack_0",
    "Step_Dormer0_Glass",
    "Step_Lights_0",
    "HighBlock_Triple0Glass0",
    "ChimneyGable_Lancet0",
    "LowRoof_Light0",
)


def room_key_for_part(obj_name, part_name, role):
    """Return a deterministic (obj_name, storey_or_chamber, bay_group) room key."""
    if role == WARM_MAT:
        if part_name in WARM_ROOM_MAP:
            return WARM_ROOM_MAP[part_name]
        return (obj_name, part_name)
    # Pair adjacent HighRange bays so dark interiors vary softly by room bay.
    m = re.match(r"^(HighRange_(?:NE|SW)_(?:Low|Up)Rec_)(\d+)$", part_name)
    if m:
        return (obj_name, m.group(1), int(m.group(2)) // 2)
    m = re.match(r"^([A-Za-z0-9]+_[A-Za-z]+?)(?:-?\d+.*)?$", part_name)
    if m:
        return (obj_name, m.group(1))
    return (obj_name, part_name)


def room_params(room_key, occupied):
    """Return (intensity, warmth, phase) deterministically from room_key."""
    digest = hashlib.sha256("|".join(map(str, room_key)).encode("utf-8")).digest()
    h0 = int.from_bytes(digest[0:4], "big") / 0xFFFFFFFF
    h1 = int.from_bytes(digest[4:8], "big") / 0xFFFFFFFF
    h2 = int.from_bytes(digest[8:12], "big") / 0xFFFFFFFF
    if occupied:
        intensity = _HERO_INTENSITY.get(room_key, 0.32 + 0.34 * h0)
    else:
        intensity = 0.0
    warmth = 0.15 + 0.70 * h1
    phase = h2
    return (float(intensity), float(warmth), float(phase))


def _dominant_frame(v, f):
    """Return (best_c, best_n) for the largest polygon in a part."""
    best_a = 0.0
    best_c = best_n = None
    for poly in f:
        pts = v[list(poly)]
        if len(pts) < 3:
            continue
        cr = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        area = 0.5 * float(np.linalg.norm(cr))
        if area > best_a:
            best_a = area
            best_c = Vector(pts.mean(axis=0))
            best_n = Vector(cr / (2.0 * area))
    return best_c, best_n


def _build_arch_bvh(scene):
    """Build BVHTree of non-glass architectural shells for setback & backing rays."""
    omit = (
        "FOL_",
        "STUDY_Foliage_",
        "STUDY_Ground_",
        "STUDY_ValleyAir",
        "STUDY_Slate_",
        "STUDY_Ascent_FOL_",
    )
    skip_mats = {WARM_MAT, GLASS_MAT, "MAT_Greybox_Glass_Skylight"}
    verts, faces, tri_mat = [], [], []
    voff = 0
    for ob in scene.objects:
        if ob.type != "MESH" or ob.hide_render or ob.name.startswith(omit):
            continue
        m = ob.data
        m.calc_loop_triangles()
        if not m.loop_triangles:
            continue
        mw = ob.matrix_world
        mats = [mt.name if mt else "" for mt in m.materials]
        co = np.array([mw @ vx.co for vx in m.vertices], dtype=np.float64)
        tris = []
        tm = []
        for t in m.loop_triangles:
            mn = mats[t.material_index] if t.material_index < len(mats) else ""
            if mn in skip_mats:
                continue
            tris.append([t.vertices[0] + voff, t.vertices[1] + voff, t.vertices[2] + voff])
            tm.append(mn)
        if not tris:
            continue
        verts.append(co)
        faces.append(np.asarray(tris, dtype=np.int32))
        tri_mat.extend(tm)
        voff += len(co)
    bvh = BVHTree.FromPolygons(
        np.vstack(verts).tolist(), np.vstack(faces).tolist(), all_triangles=True
    )
    return bvh, tri_mat


def _ray_parity_inside(bvh, point):
    """Return True if straight-up parity indicates point lies inside a closed shell."""
    up = Vector((0.0, 0.0, 1.0))
    cur = point.copy()
    net_exits = 0
    for _ in range(16):
        ht = bvh.ray_cast(cur, up, 120.0)
        if ht[0] is None:
            break
        net_exits += 1 if ht[1].dot(up) > 0 else -1
        cur = ht[0] + up * 0.002
    return net_exits > 0


def _pick_outward(bvh, v, best_c, best_n):
    """Select true outward normal & front/back plane offsets for a glass solid."""
    def score(sign):
        nd = best_n * sign
        pd = max(float(Vector(p).dot(nd)) for p in v)
        o = best_c + nd * (pd - best_c.dot(nd) + 0.025)
        inside = _ray_parity_inside(bvh, o)
        ht = bvh.ray_cast(o, nd, 30.0)
        if ht[0] is None:
            return (not inside, True, 30.0), nd, pd
        outward_hit = ht[1].dot(nd) < 0
        return (not inside, outward_hit, float(ht[3])), nd, pd

    s1, n1, p1 = score(1.0)
    s2, n2, p2 = score(-1.0)
    if s1 >= s2:
        out_n, ext_d = n1, p1
    else:
        out_n, ext_d = n2, p2
    in_d = min(float(Vector(p).dot(out_n)) for p in v)
    return out_n, ext_d, in_d


def audit_window_sections(scene, groups):
    """Measure glass thickness, front reveal setback and backing cavity depth."""
    bvh, tri_mat = _build_arch_bvh(scene)
    lookup = {
        name: (gkey, v, f, role)
        for gkey, parts in sorted(groups.items())
        for name, v, f, _orig, role in parts
        if role in (WARM_MAT, "GLASS")
    }
    targets = [n for n in sorted(lookup) if lookup[n][3] == WARM_MAT]
    targets.extend([n for n in AUDIT_UNOCCUPIED if n in lookup])

    records = []
    for nm in targets:
        gkey, v, f, role = lookup[nm]
        best_c, best_n = _dominant_frame(v, f)
        if best_c is None:
            continue
        out_n, ext_d, in_d = _pick_outward(bvh, v, best_c, best_n)
        up = Vector((0.0, 0.0, 1.0)) if abs(out_n.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        tang = out_n.cross(up).normalized()
        bitang = tang.cross(out_n).normalized()
        half_w = 0.5 * float(np.ptp([Vector(p).dot(tang) for p in v]))
        half_h = 0.5 * float(np.ptp([Vector(p).dot(bitang) for p in v]))
        c_ext = best_c + out_n * (ext_d - best_c.dot(out_n))
        c_back = best_c + out_n * (in_d - best_c.dot(out_n))
        thick = ext_d - in_d

        # Front jamb/head/sill reveal setback (world metres proud of glass front)
        jamb_offsets = []
        head_offsets = []
        for du, dv, bucket in (
            (half_w + 0.06, 0.0, jamb_offsets),
            (-(half_w + 0.06), 0.0, jamb_offsets),
            (half_w + 0.14, 0.0, jamb_offsets),
            (-(half_w + 0.14), 0.0, jamb_offsets),
            (0.0, half_h + 0.08, head_offsets),
            (0.0, -(half_h + 0.08), head_offsets),
        ):
            orig = c_ext + out_n * 1.4 + tang * du + bitang * dv
            ht = bvh.ray_cast(orig, -out_n, 1.8)
            if ht[0] is not None:
                bucket.append(float(ht[0].dot(out_n) - ext_d))
        all_off = jamb_offsets + head_offsets
        reveal_max_mm = round(max(all_off) * 1000.0, 1) if all_off else 0.0
        jamb_rev_mm = round(max(jamb_offsets) * 1000.0, 1) if jamb_offsets else 0.0
        head_rev_mm = round(max(head_offsets) * 1000.0, 1) if head_offsets else 0.0

        # Backing depth behind glass solid (with parity check for solid *_Core masonry)
        back_origin = c_back - out_n * 0.015
        inside_core = _ray_parity_inside(bvh, back_origin)
        hb = bvh.ray_cast(back_origin, -out_n, 6.0)
        if hb[0] is None:
            backing = {"status": "open_cavity", "depth_m": 6.0, "hit_mat": None}
        else:
            hit_mat = tri_mat[hb[2]]
            hit_back = hb[1].dot(-out_n) > 0
            backing = {
                "status": "solid_backing" if (inside_core or hit_back) else "rear_wall",
                "depth_m": round(float(hb[3]), 3),
                "hit_mat": hit_mat,
            }

        # Horizontal & vertical section profiles (for plotting jamb & head sections)
        rk = room_key_for_part(gkey, nm, role)
        rp = room_params(rk, role == WARM_MAT)
        rec = {
            "object": gkey,
            "name": nm,
            "role": role,
            "room_key": list(rk),
            "room_params": [round(x, 4) for x in rp],
            "width_m": round(half_w * 2.0, 3),
            "height_m": round(half_h * 2.0, 3),
            "glass_thick_m": round(float(thick), 3),
            "reveal_max_mm": reveal_max_mm,
            "jamb_reveal_mm": jamb_rev_mm,
            "head_reveal_mm": head_rev_mm,
            "backing": backing,
        }
        if nm in ("Step_Lights_2", "LeftGable_Win_Glass", "HighRange_NE_LowRec_1"):
            def slice_profile(axis_vec, half_span, samples=33):
                ts = np.linspace(-(half_span + 0.35), half_span + 0.35, samples)
                pts_out = []
                for t in ts:
                    orig = c_ext + out_n * 1.4 + axis_vec * float(t)
                    ht = bvh.ray_cast(orig, -out_n, 2.2)
                    val = round(float(ht[0].dot(out_n) - ext_d), 4) if ht[0] is not None else None
                    pts_out.append([round(float(t), 4), val])
                return pts_out

            rec["section_jamb"] = slice_profile(tang, half_w)
            rec["section_head"] = slice_profile(bitang, half_h)
        records.append(rec)
    return records


def apply_window_attributes(scene, groups):
    """Write Rear_WindowUV and Rear_WindowRoom corner attributes on rear glass solids only."""
    counts = Counter()
    rooms_seen = set()
    for gkey, parts in sorted(groups.items()):
        ob = scene.objects.get(gkey)
        if ob is None or ob.type != "MESH":
            continue
        mesh = ob.data
        mat_names = [m.name if m else "" for m in mesh.materials]
        has_glass = WARM_MAT in mat_names or GLASS_MAT in mat_names
        if not has_glass:
            continue
        n_loops = len(mesh.loops)
        uv_data = np.zeros((n_loops, 3), dtype="f")
        rm_data = np.zeros((n_loops, 3), dtype="f")
        offset = 0
        for part_name, v, f, _orig, role in parts:
            n_f = len(f)
            if role in (WARM_MAT, "GLASS"):
                best_c, best_n = _dominant_frame(v, f)
                if best_n is not None:
                    # Horizontal tangent perpendicular to window plane (Z-up)
                    tang = Vector((-best_n.y, best_n.x, 0.0))
                    if tang.length < 1e-5:
                        tang = Vector((1.0, 0.0, 0.0))
                    else:
                        tang.normalize()
                    u_proj = v @ np.array([tang.x, tang.y, 0.0], dtype=float)
                    u0, u1 = float(u_proj.min()), float(u_proj.max())
                    z0, z1 = float(v[:, 2].min()), float(v[:, 2].max())
                    du = max(u1 - u0, 1e-4)
                    dz = max(z1 - z0, 1e-4)
                    occupied = role == WARM_MAT
                    rk = room_key_for_part(gkey, part_name, role)
                    rp = room_params(rk, occupied)
                    rooms_seen.add((rk, occupied))
                    for poly in mesh.polygons[offset : offset + n_f]:
                        for li, vi in zip(poly.loop_indices, poly.vertices):
                            co = mesh.vertices[vi].co
                            u_loc = (float(co.x * tang.x + co.y * tang.y) - u0) / du
                            v_loc = (float(co.z) - z0) / dz
                            uv_data[li] = (
                                max(0.0, min(1.0, u_loc)),
                                max(0.0, min(1.0, v_loc)),
                                1.0,
                            )
                            rm_data[li] = rp
                    counts["warm_parts" if occupied else "glass_parts"] += 1
                    counts["warm_loops" if occupied else "glass_loops"] += sum(
                        len(mesh.polygons[offset + k].loop_indices) for k in range(n_f)
                    )
            offset += n_f
        assert offset == len(mesh.polygons), (gkey, offset, len(mesh.polygons))
        uv_attr = mesh.attributes.get(WINDOW_UV) or mesh.attributes.new(
            WINDOW_UV, "FLOAT_VECTOR", "CORNER"
        )
        uv_attr.data.foreach_set("vector", uv_data.ravel())
        rm_attr = mesh.attributes.get(WINDOW_ROOM) or mesh.attributes.new(
            WINDOW_ROOM, "FLOAT_VECTOR", "CORNER"
        )
        rm_attr.data.foreach_set("vector", rm_data.ravel())
    counts["warm_rooms"] = sum(1 for _, occ in rooms_seen if occ)
    counts["glass_rooms"] = sum(1 for _, occ in rooms_seen if not occ)
    return dict(counts)


def apply(scene, groups):
    """Apply room grouping & local window coordinates and refresh glass shaders."""
    from src.rear import weathering

    stats = apply_window_attributes(scene, groups)
    if WARM_MAT in bpy.data.materials:
        weathering.occupied_glass(bpy.data.materials[WARM_MAT])
    if GLASS_MAT in bpy.data.materials:
        weathering.unoccupied_glass(bpy.data.materials[GLASS_MAT])
    return stats


def verify(scene, groups):
    """Verify Rear_WindowUV & Rear_WindowRoom exist strictly on rear glass and respect roles."""
    counts = Counter()
    for ob in scene.objects:
        if ob.type != "MESH":
            continue
        mesh = ob.data
        uv_a = mesh.attributes.get(WINDOW_UV)
        rm_a = mesh.attributes.get(WINDOW_ROOM)
        if ob.name not in groups:
            assert uv_a is None and rm_a is None, f"Unexpected window attr on {ob.name}"
            continue
        w_slot = mesh.materials.find(WARM_MAT)
        g_slot = mesh.materials.find(GLASS_MAT)
        if w_slot < 0 and g_slot < 0:
            assert uv_a is None and rm_a is None, f"Unexpected window attr on non-glass {ob.name}"
            continue
        assert uv_a and uv_a.domain == "CORNER" and uv_a.data_type == "FLOAT_VECTOR", ob.name
        assert rm_a and rm_a.domain == "CORNER" and rm_a.data_type == "FLOAT_VECTOR", ob.name
        n_loops = len(mesh.loops)
        uv_vals = np.empty((n_loops, 3), dtype="f")
        rm_vals = np.empty((n_loops, 3), dtype="f")
        uv_a.data.foreach_get("vector", uv_vals.ravel())
        rm_a.data.foreach_get("vector", rm_vals.ravel())
        assert np.isfinite(uv_vals).all() and np.isfinite(rm_vals).all(), ob.name
        mat_idx = np.repeat(
            [p.material_index for p in mesh.polygons],
            [p.loop_total for p in mesh.polygons],
        )
        is_warm = (mat_idx == w_slot) if w_slot >= 0 else np.zeros(n_loops, dtype=bool)
        is_glass = (mat_idx == g_slot) if g_slot >= 0 else np.zeros(n_loops, dtype=bool)
        is_any = is_warm | is_glass
        np.testing.assert_array_equal(uv_vals[:, 2], is_any.astype("f"), err_msg=ob.name)
        assert float(rm_vals[is_glass, 0].max()) == 0.0 if np.any(is_glass) else True, ob.name
        assert float(rm_vals[~is_any, 0].max()) == 0.0 if np.any(~is_any) else True, ob.name
        if np.any(is_warm):
            assert float(rm_vals[is_warm, 0].min()) > 0.25, ob.name
            assert float(rm_vals[is_warm, 0].max()) < 0.80, ob.name
        counts["warm_loops"] += int(is_warm.sum())
        counts["glass_loops"] += int(is_glass.sum())
        counts["objects"] += 1
    assert counts["warm_loops"] > 0 and counts["glass_loops"] > 0, counts
    return dict(counts)
