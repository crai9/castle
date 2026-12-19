"""Generate the six terrain tiers, nine Z02 structures, scale figures and playable ascent.

The lower plate governs the crag silhouette and the ascent. World dimensions,
flight stations, terrain sections and the shared route are in specs/masterplan.json.
"""

from __future__ import annotations

import math
from typing import Callable, Sequence

import bmesh
import bpy
import numpy as np
from mathutils import Vector


# ---------------------------------------------------------------------------
# Collection & Material Helpers (Blender 5.3.1 safe)
# ---------------------------------------------------------------------------

def _get_or_create_collection(name: str, parent) -> bpy.types.Collection:
    if parent is None:
        parent = bpy.context.scene.collection
    existing = bpy.data.collections.get(name)
    if existing is None:
        existing = bpy.data.collections.new(name)
    if existing.name not in parent.children:
        parent.children.link(existing)
    return existing


def _get_or_create_material(
    name: str,
    rgba: tuple[float, float, float, float],
    roughness: float = 0.85,
    metallic: float = 0.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name=name)
    # Blender 5.3.1 enables material node trees by default; avoid deprecated use_nodes.
    nt = mat.node_tree
    if nt is not None:
        for node in nt.nodes:
            if node.type == "BSDF_PRINCIPLED":
                node.inputs["Base Color"].default_value = rgba
                node.inputs["Roughness"].default_value = roughness
                node.inputs["Metallic"].default_value = metallic
                break
    mat.diffuse_color = rgba
    return mat


def _build_greybox_materials() -> dict[str, bpy.types.Material]:
    return {
        "terrain_rock": _get_or_create_material(
            "MAT_GB_TerrainRock", (0.28, 0.27, 0.24, 1.0), roughness=0.92
        ),
        "terrain_valley": _get_or_create_material(
            "MAT_GB_DistantValley", (0.16, 0.23, 0.15, 1.0), roughness=0.95
        ),
        "grass_lawn": _get_or_create_material(
            "MAT_GB_GrassLawn", (0.22, 0.34, 0.16, 1.0), roughness=0.90
        ),
        "stone_wall": _get_or_create_material(
            "MAT_GB_StoneWall", (0.46, 0.43, 0.37, 1.0), roughness=0.84
        ),
        "stone_walkway": _get_or_create_material(
            "MAT_GB_StoneWalkway", (0.42, 0.40, 0.36, 1.0), roughness=0.86
        ),
        "stone_dark": _get_or_create_material(
            "MAT_GB_StoneDark", (0.34, 0.32, 0.28, 1.0), roughness=0.88
        ),
        "slate_roof": _get_or_create_material(
            "MAT_GB_SlateRoof", (0.20, 0.23, 0.27, 1.0), roughness=0.72
        ),
        "hedge": _get_or_create_material(
            "MAT_GB_BoxwoodHedge", (0.12, 0.22, 0.10, 1.0), roughness=0.92
        ),
        "tree_canopy": _get_or_create_material(
            "MAT_GB_TreeCanopy", (0.14, 0.23, 0.11, 1.0), roughness=0.92
        ),
        "tree_canopy_autumn": _get_or_create_material(
            "MAT_GB_TreeCanopyAutumn", (0.30, 0.22, 0.12, 1.0), roughness=0.90
        ),
        "tree_trunk": _get_or_create_material(
            "MAT_GB_TreeTrunk", (0.20, 0.15, 0.11, 1.0), roughness=0.94
        ),
        "crag_rock": _get_or_create_material(
            "MAT_GB_CragOutcrop", (0.32, 0.31, 0.28, 1.0), roughness=0.90
        ),
        "human_robe": _get_or_create_material(
            "MAT_GB_HumanRobe", (0.10, 0.10, 0.12, 1.0), roughness=0.80
        ),
        "human_robe_gold": _get_or_create_material(
            "MAT_GB_HumanRobeGold", (0.62, 0.50, 0.18, 1.0), roughness=0.78
        ),
    }


# ---------------------------------------------------------------------------
# Manifold BMesh Geometry Primitives (applied scale=(1,1,1), outward normals)
# ---------------------------------------------------------------------------

def _finalize_bmesh(
    bm: bmesh.types.BMesh,
    name: str,
    collection: bpy.types.Collection,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    mat: bpy.types.Material | None = None,
    merge_dist: float = 0.0,
) -> bpy.types.Object:
    if merge_dist > 0.0:
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=merge_dist)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = (0.0, 0.0, 0.0)
    obj.scale = (1.0, 1.0, 1.0)
    collection.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    return obj


def _add_box(
    bm: bmesh.types.BMesh,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
) -> None:
    if x1 <= x0 + 1e-5 or y1 <= y0 + 1e-5 or z1 <= z0 + 1e-5:
        return
    v = [
        bm.verts.new((x0, y0, z0)),
        bm.verts.new((x1, y0, z0)),
        bm.verts.new((x1, y1, z0)),
        bm.verts.new((x0, y1, z0)),
        bm.verts.new((x0, y0, z1)),
        bm.verts.new((x1, y0, z1)),
        bm.verts.new((x1, y1, z1)),
        bm.verts.new((x0, y1, z1)),
    ]
    for f in (
        (0, 3, 2, 1),  # bottom -Z
        (4, 5, 6, 7),  # top +Z
        (0, 1, 5, 4),  # south -Y
        (2, 3, 7, 6),  # north +Y
        (0, 4, 7, 3),  # west -X
        (1, 2, 6, 5),  # east +X
    ):
        bm.faces.new([v[i] for i in f])


def _add_cylinder(
    bm: bmesh.types.BMesh,
    cx: float,
    cy: float,
    z0: float,
    z1: float,
    r_bot: float,
    r_top: float | None = None,
    segs: int = 28,
    phase: float = 0.0,
) -> None:
    if r_top is None:
        r_top = r_bot
    if z1 <= z0 + 1e-5 or r_bot <= 1e-5:
        return
    bot_ring = [
        bm.verts.new((cx + r_bot * math.cos(phase + 2.0 * math.pi * i / segs),
                      cy + r_bot * math.sin(phase + 2.0 * math.pi * i / segs), z0))
        for i in range(segs)
    ]
    bm.faces.new(list(reversed(bot_ring)))

    if r_top <= 1e-4:
        apex = bm.verts.new((cx, cy, z1))
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((bot_ring[i], bot_ring[j], apex))
    else:
        top_ring = [
            bm.verts.new((cx + r_top * math.cos(phase + 2.0 * math.pi * i / segs),
                          cy + r_top * math.sin(phase + 2.0 * math.pi * i / segs), z1))
            for i in range(segs)
        ]
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((bot_ring[i], bot_ring[j], top_ring[j], top_ring[i]))
        bm.faces.new(top_ring)


def _add_hollow_ring(
    bm: bmesh.types.BMesh,
    cx: float,
    cy: float,
    z0: float,
    z1: float,
    r_in: float,
    r_out: float,
    segs: int = 32,
) -> None:
    if z1 <= z0 + 1e-5 or r_out <= r_in + 1e-4:
        return
    bo, bi, to, ti = [], [], [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        bo.append(bm.verts.new((cx + r_out * ca, cy + r_out * sa, z0)))
        bi.append(bm.verts.new((cx + r_in * ca, cy + r_in * sa, z0)))
        to.append(bm.verts.new((cx + r_out * ca, cy + r_out * sa, z1)))
        ti.append(bm.verts.new((cx + r_in * ca, cy + r_in * sa, z1)))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((bo[i], bo[j], to[j], to[i]))
        bm.faces.new((bi[j], bi[i], ti[i], ti[j]))
        bm.faces.new((to[i], to[j], ti[j], ti[i]))
        bm.faces.new((bi[i], bi[j], bo[j], bo[i]))


def _arch_profile_pts(
    x_left: float,
    x_right: float,
    z_spring: float,
    z_apex: float,
    half_segs: int = 6,
) -> list[tuple[float, float]]:
    """Points along a Gothic pointed (or semicircular) arch from left spring to right spring."""
    cx = 0.5 * (x_left + x_right)
    half = 0.5 * (x_right - x_left)
    rise = max(0.05, z_apex - z_spring)
    r = (half * half + rise * rise) / (2.0 * half)
    if r < half:
        r_seg = (half * half + rise * rise) / (2.0 * rise)
        zc = z_apex - r_seg
        a_start = math.atan2(z_spring - zc, x_left - cx)
        a_end = math.atan2(z_spring - zc, x_right - cx)
        n = half_segs * 2
        return [
            (cx + r_seg * math.cos(a_start + (a_end - a_start) * (i / n)),
             zc + r_seg * math.sin(a_start + (a_end - a_start) * (i / n)))
            for i in range(n + 1)
        ]

    c_left = x_left + r
    a_apex_left = math.pi - math.atan2(rise, max(1e-6, c_left - cx))
    pts: list[tuple[float, float]] = []
    for i in range(half_segs):
        t = i / half_segs
        a = math.pi + (a_apex_left - math.pi) * t
        pts.append((c_left + r * math.cos(a), z_spring + r * math.sin(a)))
    pts.append((cx, z_apex))
    for i in range(half_segs - 1, -1, -1):
        px, pz = pts[i]
        pts.append((2.0 * cx - px, pz))
    return pts


def _add_arched_wall_y(
    bm: bmesh.types.BMesh,
    x_min: float,
    x_max: float,
    y0: float,
    y1: float,
    z_base: float,
    z_top: float,
    arch_cx: float,
    arch_w: float,
    z_spring: float,
    z_apex: float,
    half_segs: int = 6,
    z_top_fn: Callable[[float], float] | None = None,
) -> None:
    """Closed manifold wall along X (thickness y1-y0 along Y) with a real arched portal.

    Optional z_top_fn(x) supports stepped or pitched gable wall tops!
    """
    x_l = arch_cx - 0.5 * arch_w
    x_r = arch_cx + 0.5 * arch_w
    assert x_min < x_l < x_r < x_max
    assert z_base < z_spring <= z_apex

    top_of = z_top_fn if z_top_fn is not None else (lambda _x: z_top)
    arch_pts = _arch_profile_pts(x_l, x_r, z_spring, z_apex, half_segs=half_segs)

    def pair(x: float, z: float):
        return bm.verts.new((x, y0, z)), bm.verts.new((x, y1, z))

    lp_bl_f, lp_bl_b = pair(x_min, z_base)
    lp_br_f, lp_br_b = pair(x_l, z_base)
    lp_ml_f, lp_ml_b = pair(x_min, z_spring)
    lp_tl_f, lp_tl_b = pair(x_min, top_of(x_min))

    rp_bl_f, rp_bl_b = pair(x_r, z_base)
    rp_br_f, rp_br_b = pair(x_max, z_base)
    rp_mr_f, rp_mr_b = pair(x_max, z_spring)
    rp_tr_f, rp_tr_b = pair(x_max, top_of(x_max))

    arch_f, arch_b, top_f, top_b = [], [], [], []
    for px, pz in arch_pts:
        zt = max(pz + 0.15, top_of(px))
        af, ab = pair(px, pz)
        tf, tb = pair(px, zt)
        arch_f.append(af)
        arch_b.append(ab)
        top_f.append(tf)
        top_b.append(tb)

    # Left pier
    bm.faces.new((lp_bl_f, lp_br_f, arch_f[0], lp_ml_f))
    bm.faces.new((lp_ml_f, arch_f[0], top_f[0], lp_tl_f))
    bm.faces.new((lp_br_b, lp_bl_b, lp_ml_b, arch_b[0]))
    bm.faces.new((arch_b[0], lp_ml_b, lp_tl_b, top_b[0]))
    bm.faces.new((lp_bl_b, lp_bl_f, lp_ml_f, lp_ml_b))
    bm.faces.new((lp_ml_b, lp_ml_f, lp_tl_f, lp_tl_b))
    bm.faces.new((lp_bl_b, lp_br_b, lp_br_f, lp_bl_f))
    bm.faces.new((lp_tl_f, top_f[0], top_b[0], lp_tl_b))
    bm.faces.new((lp_br_f, lp_br_b, arch_b[0], arch_f[0]))

    # Right pier
    bm.faces.new((rp_bl_f, rp_br_f, rp_mr_f, arch_f[-1]))
    bm.faces.new((arch_f[-1], rp_mr_f, rp_tr_f, top_f[-1]))
    bm.faces.new((rp_br_b, rp_bl_b, arch_b[-1], rp_mr_b))
    bm.faces.new((rp_mr_b, arch_b[-1], top_b[-1], rp_tr_b))
    bm.faces.new((rp_br_f, rp_br_b, rp_mr_b, rp_mr_f))
    bm.faces.new((rp_mr_f, rp_mr_b, rp_tr_b, rp_tr_f))
    bm.faces.new((rp_bl_b, rp_br_b, rp_br_f, rp_bl_f))
    bm.faces.new((top_f[-1], rp_tr_f, rp_tr_b, top_b[-1]))
    bm.faces.new((rp_bl_b, rp_bl_f, arch_f[-1], arch_b[-1]))

    # Arch spandrels + intrados + top
    for i in range(len(arch_pts) - 1):
        bm.faces.new((arch_f[i], arch_f[i + 1], top_f[i + 1], top_f[i]))
        bm.faces.new((arch_b[i + 1], arch_b[i], top_b[i], top_b[i + 1]))
        bm.faces.new((arch_f[i], arch_b[i], arch_b[i + 1], arch_f[i + 1]))
        bm.faces.new((top_f[i], top_f[i + 1], top_b[i + 1], top_b[i]))


def _add_arched_wall_x(
    bm: bmesh.types.BMesh,
    x0: float,
    x1: float,
    y_min: float,
    y_max: float,
    z_base: float,
    z_top: float,
    arch_cy: float,
    arch_w: float,
    z_spring: float,
    z_apex: float,
    half_segs: int = 6,
) -> None:
    """Closed manifold wall along Y (thickness x1-x0 along X) with a real arched opening."""
    y_l = arch_cy - 0.5 * arch_w
    y_r = arch_cy + 0.5 * arch_w
    assert y_min < y_l < y_r < y_max
    assert z_base < z_spring <= z_apex < z_top

    arch_pts = _arch_profile_pts(y_l, y_r, z_spring, z_apex, half_segs=half_segs)

    def pair(y: float, z: float):
        return bm.verts.new((x0, y, z)), bm.verts.new((x1, y, z))

    lp_bl_w, lp_bl_e = pair(y_min, z_base)
    lp_br_w, lp_br_e = pair(y_l, z_base)
    lp_ml_w, lp_ml_e = pair(y_min, z_spring)
    lp_tl_w, lp_tl_e = pair(y_min, z_top)

    rp_bl_w, rp_bl_e = pair(y_r, z_base)
    rp_br_w, rp_br_e = pair(y_max, z_base)
    rp_mr_w, rp_mr_e = pair(y_max, z_spring)
    rp_tr_w, rp_tr_e = pair(y_max, z_top)

    arch_w_v, arch_e_v, top_w_v, top_e_v = [], [], [], []
    for py, pz in arch_pts:
        aw, ae = pair(py, pz)
        tw, te = pair(py, z_top)
        arch_w_v.append(aw)
        arch_e_v.append(ae)
        top_w_v.append(tw)
        top_e_v.append(te)

    # South pier
    bm.faces.new((lp_br_w, lp_bl_w, lp_ml_w, arch_w_v[0]))
    bm.faces.new((arch_w_v[0], lp_ml_w, lp_tl_w, top_w_v[0]))
    bm.faces.new((lp_bl_e, lp_br_e, arch_e_v[0], lp_ml_e))
    bm.faces.new((lp_ml_e, arch_e_v[0], top_e_v[0], lp_tl_e))
    bm.faces.new((lp_bl_w, lp_bl_e, lp_ml_e, lp_ml_w))
    bm.faces.new((lp_ml_w, lp_ml_e, lp_tl_e, lp_tl_w))
    bm.faces.new((lp_bl_w, lp_br_w, lp_br_e, lp_bl_e))
    bm.faces.new((lp_tl_e, top_e_v[0], top_w_v[0], lp_tl_w))
    bm.faces.new((lp_br_e, lp_br_w, arch_w_v[0], arch_e_v[0]))

    # North pier
    bm.faces.new((rp_br_w, rp_bl_w, arch_w_v[-1], rp_mr_w))
    bm.faces.new((rp_mr_w, arch_w_v[-1], top_w_v[-1], rp_tr_w))
    bm.faces.new((rp_bl_e, rp_br_e, rp_mr_e, arch_e_v[-1]))
    bm.faces.new((arch_e_v[-1], rp_mr_e, rp_tr_e, top_e_v[-1]))
    bm.faces.new((rp_br_e, rp_br_w, rp_mr_w, rp_mr_e))
    bm.faces.new((rp_mr_e, rp_mr_w, rp_tr_w, rp_tr_e))
    bm.faces.new((rp_bl_w, rp_br_w, rp_br_e, rp_bl_e))
    bm.faces.new((top_e_v[-1], rp_tr_e, rp_tr_w, top_w_v[-1]))
    bm.faces.new((rp_bl_w, rp_bl_e, arch_e_v[-1], arch_w_v[-1]))

    for i in range(len(arch_pts) - 1):
        bm.faces.new((arch_w_v[i + 1], arch_w_v[i], top_w_v[i], top_w_v[i + 1]))
        bm.faces.new((arch_e_v[i], arch_e_v[i + 1], top_e_v[i + 1], top_e_v[i]))
        bm.faces.new((arch_e_v[i], arch_w_v[i], arch_w_v[i + 1], arch_e_v[i + 1]))
        bm.faces.new((top_e_v[i], top_e_v[i + 1], top_w_v[i + 1], top_w_v[i]))


def _add_ribbon_solid(
    bm: bmesh.types.BMesh,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    w_left_fn: Callable[[float], float],
    w_right_fn: Callable[[float], float],
    depth_fn: Callable[[float], float],
    n_steps: int = 16,
    z_offset_top: float = 0.0,
) -> None:
    """Closed manifold outward-normal sloped stone ribbon from p0 to p1."""
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    horiz = math.hypot(dx, dy)
    if horiz < 1e-4:
        return
    tx, ty = dx / horiz, dy / horiz
    nx, ny = -ty, tx

    rings = []
    for i in range(n_steps + 1):
        u = i / n_steps
        s = u * horiz
        cx = p0[0] + dx * u
        cy = p0[1] + dy * u
        zt = p0[2] + dz * u + z_offset_top
        zb = zt - max(0.25, depth_fn(s))
        wl = w_left_fn(s)
        wr = w_right_fn(s)
        if wl + wr < 0.05:
            wl += 0.05
        v_tl = bm.verts.new((cx + nx * wl, cy + ny * wl, zt))
        v_tr = bm.verts.new((cx - nx * wr, cy - ny * wr, zt))
        v_br = bm.verts.new((cx - nx * wr, cy - ny * wr, zb))
        v_bl = bm.verts.new((cx + nx * wl, cy + ny * wl, zb))
        rings.append((v_tl, v_tr, v_br, v_bl))

    r0, rn = rings[0], rings[-1]
    bm.faces.new((r0[0], r0[3], r0[2], r0[1]))
    bm.faces.new((rn[0], rn[1], rn[2], rn[3]))
    for i in range(n_steps):
        a, b = rings[i], rings[i + 1]
        bm.faces.new((a[0], a[1], b[1], b[0]))
        bm.faces.new((a[1], b[1], b[2], a[2]))
        bm.faces.new((a[2], b[2], b[3], a[3]))
        bm.faces.new((a[3], b[3], b[0], a[0]))


def _add_polyline_ribbon(
    bm: bmesh.types.BMesh,
    points: Sequence[tuple[float, float, float]],
    w_left_fn: Callable[[float, float], float],
    w_right_fn: Callable[[float, float], float],
    depth_fn: Callable[[float, float], float],
    step_len: float = 0.85,
) -> None:
    """Single continuous closed manifold sloped ribbon along a 3D polyline (zero seam cracks)."""
    if len(points) < 2:
        return
    seg_lens = [
        math.hypot(points[i + 1][0] - points[i][0], points[i + 1][1] - points[i][1])
        for i in range(len(points) - 1)
    ]
    total_len = sum(seg_lens)
    if total_len < 1e-4:
        return

    stations: list[tuple[float, float, float, float]] = []
    cum_s = 0.0
    for seg_i, slen in enumerate(seg_lens):
        p0, p1 = points[seg_i], points[seg_i + 1]
        n_sub = max(2, int(math.ceil(slen / max(0.25, step_len))))
        start_k = 0 if seg_i == 0 else 1
        for k in range(start_k, n_sub + 1):
            u = k / n_sub
            stations.append((
                p0[0] + (p1[0] - p0[0]) * u,
                p0[1] + (p1[1] - p0[1]) * u,
                p0[2] + (p1[2] - p0[2]) * u,
                cum_s + slen * u,
            ))
        cum_s += slen

    rings = []
    n_st = len(stations)
    for idx, (cx, cy, zt, s) in enumerate(stations):
        if idx == 0:
            dx, dy = stations[1][0] - cx, stations[1][1] - cy
        elif idx == n_st - 1:
            dx, dy = cx - stations[-2][0], cy - stations[-2][1]
        else:
            dx, dy = stations[idx + 1][0] - stations[idx - 1][0], stations[idx + 1][1] - stations[idx - 1][1]
        lh = math.hypot(dx, dy)
        tx, ty = (dx / lh, dy / lh) if lh > 1e-6 else (1.0, 0.0)
        nx, ny = -ty, tx
        wl = w_left_fn(s, total_len)
        wr = w_right_fn(s, total_len)
        if wl + wr < 0.05:
            wl += 0.05
        zb = zt - max(0.25, depth_fn(s, total_len))
        # Explicit centerline vertex v_tc eliminates diagonal triangulation sag at bends!
        rings.append((
            bm.verts.new((cx + nx * wl, cy + ny * wl, zt)),  # 0: top-left
            bm.verts.new((cx, cy, zt)),                      # 1: top-center (exact centerline!)
            bm.verts.new((cx - nx * wr, cy - ny * wr, zt)),  # 2: top-right
            bm.verts.new((cx - nx * wr, cy - ny * wr, zb)),  # 3: bot-right
            bm.verts.new((cx + nx * wl, cy + ny * wl, zb)),  # 4: bot-left
        ))

    r0, rn = rings[0], rings[-1]
    bm.faces.new((r0[0], r0[4], r0[3], r0[2], r0[1]))
    bm.faces.new((rn[0], rn[1], rn[2], rn[3], rn[4]))
    for i in range(n_st - 1):
        a, b = rings[i], rings[i + 1]
        bm.faces.new((a[0], a[1], b[1], b[0]))  # top-left deck
        bm.faces.new((a[1], a[2], b[2], b[1]))  # top-right deck
        bm.faces.new((a[2], b[2], b[3], a[3]))  # right side
        bm.faces.new((a[3], b[3], b[4], a[4]))  # bottom
        bm.faces.new((a[4], b[4], b[0], a[0]))  # left side


# ---------------------------------------------------------------------------
# Heightfield & Multi-Tier Cliff Math (Masterplan v2: T0..T5, NO T6)
# ---------------------------------------------------------------------------

def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _sdf_box(
    X: np.ndarray, Y: np.ndarray, x0: float, y0: float, x1: float, y1: float
) -> np.ndarray:
    dx = np.maximum(np.maximum(x0 - X, X - x1), 0.0)
    dy = np.maximum(np.maximum(y0 - Y, Y - y1), 0.0)
    return np.hypot(dx, dy)


def _segment_proj_np(
    X: np.ndarray,
    Y: np.ndarray,
    p0: Sequence[float],
    p1: Sequence[float],
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    vx = p1[0] - p0[0]
    vy = p1[1] - p0[1]
    l2 = vx * vx + vy * vy
    if l2 < 1e-8:
        d = np.hypot(X - p0[0], Y - p0[1])
        return d, np.zeros_like(d), np.full_like(d, p0[2])
    t = np.clip(((X - p0[0]) * vx + (Y - p0[1]) * vy) / l2, 0.0, 1.0)
    px = p0[0] + t * vx
    py = p0[1] + t * vy
    return np.hypot(X - px, Y - py), t, p0[2] + t * (p1[2] - p0[2])


def _get_waypoints(spec: dict) -> dict[str, tuple[float, float, float]]:
    return {
        wp["label"]: (float(wp["xyz"][0]), float(wp["xyz"][1]), float(wp["xyz"][2]))
        for wp in spec.get("playable_walkthrough_path", [])
    }


def _compute_ramp_key_points(wps: dict[str, tuple[float, float, float]]) -> dict[str, tuple[float, float, float]]:
    """Shared key transition points for flat hairpin landings at WP05 (Z=23) & WP07 (Z=24)."""
    wp4 = wps["WP04_RetainingArcadeMid"]  # (6.0, -85.0, 17.5)
    wp5 = wps["WP05_CragPavilionTurn"]    # (-5.0, -76.0, 23.0)
    wp6 = wps["WP06_GatehouseApproach"]   # (20.0, -78.0, 23.5)
    wp7 = wps["WP07_HillsideGatehouse"]   # (35.0, -74.0, 24.0)
    wp8 = wps["WP08_UpperSwitchbackE"]    # (28.0, -52.0, 36.0)

    # WP05 flat landing: p45_top ends 2.4m before WP05 (Z=23.0m, slope 25.0 deg, step <= 0.22m);
    # p56_bot starts at the EXACT same X so both ramps join the flat turning plaza cleanly!
    len_45 = math.hypot(wp5[0] - wp4[0], wp5[1] - wp4[1])
    u45 = (len_45 - 2.4) / len_45
    p45_top = (
        wp4[0] + (wp5[0] - wp4[0]) * u45,
        wp4[1] + (wp5[1] - wp4[1]) * u45,
        wp5[2],
    )
    u56 = (p45_top[0] - wp5[0]) / (wp6[0] - wp5[0])
    p56_bot = (
        wp5[0] + (wp6[0] - wp5[0]) * u56,
        wp5[1] + (wp6[1] - wp5[1]) * u56,
        wp5[2],
    )

    # WP07 gatehouse turn (clean 87.3 deg right-angle corner): WP06->WP07 reaches Z=24.0 at X=30.5,
    # WP07->WP08 climbs smoothly right from WP07 (exact 27.46 deg slope, step <= 0.23m!).
    u67 = (30.5 - wp6[0]) / (wp7[0] - wp6[0])
    p67_top = (
        wp6[0] + (wp7[0] - wp6[0]) * u67,
        wp6[1] + (wp7[1] - wp6[1]) * u67,
        wp7[2],
    )
    p78_bot = wp7
    return {
        "p45_top": p45_top,
        "p56_bot": p56_bot,
        "p67_top": p67_top,
        "p78_bot": p78_bot,
    }


def _eval_main_terrain_z(X: np.ndarray, Y: np.ndarray, spec: dict) -> np.ndarray:
    """Evaluate exact plateau-locked cliff heightfield across Masterplan v2 tiers T0..T5."""
    Z = np.zeros_like(X, dtype=np.float64)

    # 1. Outer sunken lawn upper park terrace (Z=1.25m on W/N/E of sunken court [-22.5..25.5, -156..-124])
    d_outer_park = _sdf_box(X, Y, -72.0, -155.5, 76.0, -112.0)
    w_outer_park = _smoothstep(14.0, 0.0, d_outer_park)
    d_court_in = _sdf_box(X, Y, -22.7, -156.2, 25.7, -123.8)
    w_outside_court = _smoothstep(0.0, 1.4, d_court_in)
    Z = np.maximum(Z, 1.25 * w_outer_park * w_outside_court)

    # Gentle elevated south foreground park terrace for CAM_REF_BELOW at (4, -193, 7.2):
    # stays flat Z=0.0m south to Y=-168, then gently rises to Z=4.4m at Y=-193 (camera is
    # 2.8m above grass with 100% unobstructed sightline to sunken lawn & 24 figures).
    south_cam_rise = 1.85 * _smoothstep(-168.0, -202.0, Y) * _smoothstep(110.0, 50.0, np.abs(X - 4.0))
    Z = np.maximum(Z, south_cam_rise)

    # 2. T1_LowerHillsideTerrace (Z=11.2m, bounds [-28, -104, 30, -90])
    d_t1 = _sdf_box(X, Y, -30.0, -102.0, 32.0, -88.0)
    Z = np.maximum(Z, 11.2 * _smoothstep(22.0, 0.0, d_t1))

    # 3. T2_CragRetainingTerrace (Z=24.0m, bounds [-30, -86, 44, -64])
    d_t2 = _sdf_box(X, Y, -32.0, -83.0, 44.0, -64.0)
    Z = np.maximum(Z, 24.0 * _smoothstep(22.0, 0.0, d_t2))

    # 4. T3_UpperSwitchbackCrag (Z=36.0m, bounds [-8, -60, 58, -24])
    d_t3 = _sdf_box(X, Y, -12.0, -58.0, 58.0, -24.0)
    Z = np.maximum(Z, 36.0 * _smoothstep(24.0, 0.0, d_t3))

    # 5. T4_LowerCourtyardTerrace (Z=60.6m, full solid cliff shoulder supporting the entire
    #    T4 slab footprint X in [-85, -1], Y in [-14, 58] so ZERO cantilever overhang!)
    west_rim_y = np.interp(X, [-86, -69, -53, -45], [41, 30, 4, -14])
    d_t4_w = _sdf_box(X, Y, -86.0, west_rim_y, -45.0, 58.0)
    Z = np.maximum(Z, 60.42 * _smoothstep(40.0, 0.0, d_t4_w))

    d_t4_s = _sdf_box(X, Y, -48.0, -14.0, -1.0, 4.5)
    Z = np.maximum(Z, 60.42 * _smoothstep(40.0, 0.0, d_t4_s))

    # 6. T5_UpperCampusPlateau (Z=64.0m, main castle plateau supporting Z01 upper + Z03 courtyard)
    # Carefully shaped so T4 (60.6m) stays exact at Formal Gardens (X < -62.5), Hollow Turret,
    # Lion Bastion (Y < 3.0), Wisteria Gateway (X in [-11,-1], Y < 6.2), while T5 (64.0m) covers:
    #   - Great Hall, WP13/WP14/WP15 (X >= -62.5, Y >= 5.0), NW Connecting Wing (Y up to 64)
    #   - Machicolated Keep, Skylit Corridor, North Round Turret, Ivy Wing/Turret, East Court Turret
    #   - Z03 courtyard east to the stepped connecting gallery (X <= EAST_PLATEAU_MAX_X = 85.0)
    from greybox import promoted_layout as pl

    d_t5_main = _sdf_box(X, Y, -62.5, 5.2, pl.EAST_PLATEAU_MAX_X, 44.0)
    # Tight 2.2m step along the T4/T5 courtyard boundaries; broad 44m cliff drop on South/East/North flanks
    near_t4_west = _smoothstep(-67.0, -62.5, X) * _smoothstep(-58.0, -62.5, X) * _smoothstep(10.0, 14.0, Y)
    near_t4_south = _smoothstep(-50.0, -45.0, X) * _smoothstep(1.0, -2.0, X) * _smoothstep(0.0, 5.5, Y)
    in_t4_seam = np.maximum(near_t4_west, near_t4_south)
    eff_t5_falloff = 44.0 * (1.0 - in_t4_seam) + 2.2 * in_t4_seam
    Z = np.maximum(Z, 64.0 * _smoothstep(eff_t5_falloff, 0.0, d_t5_main))

    # North-West extension of T5 supporting relocated STR_NWConnectingWing (X in [-36..-12], Y in [46..86], Z=64.0m)
    # and keeping terrain below the formal garden floor under the old wing footprint.
    d_t5_nw = _sdf_box(X, Y, -36.0, 46.0, -12.0, 86.0)
    near_gardens = _smoothstep(-41.0, -36.0, X) * _smoothstep(-31.0, -36.0, X)
    nw_falloff = 32.0 * (1.0 - near_gardens) + 2.2 * near_gardens
    Z = np.maximum(Z, 64.0 * _smoothstep(nw_falloff, 0.0, d_t5_nw))

    # Keep T4 flat at exact 60.6m at STR_WisteriaGateway (X in [-11.0, -0.5], Y in [-1.0, 6.2])
    # and STR_FormalGardens (X in [-84, -63.2], Y in [20.5, 56.0]) so T5 falloff never bleeds in!
    in_wisteria = _smoothstep(1.6, 0.0, _sdf_box(X, Y, -10.8, -1.0, -0.8, 5.8))
    Z = Z * (1.0 - in_wisteria) + np.minimum(Z, 60.6) * in_wisteria
    in_gardens = _smoothstep(1.8, 0.0, _sdf_box(X, Y, -84.0, 14.5, -64.0, 56.5))
    Z = Z * (1.0 - in_gardens) + np.minimum(Z, 60.6) * in_gardens

    # 7. Sculpted rocky crag strata & hillside irregularity ONLY on cliff slopes (0 on flat plateaus!)
    flat_mask = np.zeros_like(Z)
    flat_mask = np.maximum(flat_mask, _smoothstep(3.5, 0.0, _sdf_box(X, Y, -36.0, -202.0, 40.0, -118.0)))  # T0 + south cam
    flat_mask = np.maximum(flat_mask, _smoothstep(2.5, 0.0, _sdf_box(X, Y, -86.0, -14.0, -63.0, 58.0)))    # T4 W
    flat_mask = np.maximum(flat_mask, _smoothstep(2.5, 0.0, _sdf_box(X, Y, -48.0, -14.0, -1.0, 4.5)))      # T4 S
    flat_mask = np.maximum(flat_mask, _smoothstep(2.5, 0.0, _sdf_box(X, Y, -62.5, 5.2, pl.EAST_PLATEAU_MAX_X, 44.0)))      # T5 main
    flat_mask = np.maximum(flat_mask, _smoothstep(2.5, 0.0, _sdf_box(X, Y, -36.0, 46.0, -12.0, 86.0)))     # T5 NW
    # Protect pavilion, gatehouse, drum bastions
    flat_mask = np.maximum(flat_mask, _smoothstep(5.0, 3.2, np.hypot(X + 5.0, Y + 72.0)))
    flat_mask = np.maximum(flat_mask, _smoothstep(3.5, 0.5, _sdf_box(X, Y, 29.0, -81.0, 41.0, -68.5)))
    flat_mask = np.maximum(flat_mask, _smoothstep(8.5, 6.4, np.hypot(X - 45.0, Y + 62.0)))
    flat_mask = np.maximum(flat_mask, _smoothstep(6.8, 4.8, np.hypot(X - 54.0, Y + 58.0)))

    crag_noise = (
        1.9 * np.sin(0.068 * X + 0.052 * Y + 0.7) * np.cos(0.060 * Y - 0.038 * X)
        + 1.05 * np.sin(0.16 * X - 0.13 * Y + 1.9)
        + 0.55 * np.cos(0.29 * X + 0.25 * Y)
    )
    strata = 0.55 * np.sin(Z * 0.75)
    slope_env = _smoothstep(2.5, 10.0, Z) * (1.0 - flat_mask)
    Z = np.maximum(0.0, Z + (crag_noise + strata) * slope_env)

    # 7b. Post-noise strict T4 courtyard & portal sub-slab clamps (<= 60.42m so terrain NEVER
    #     pokes through the 60.60m T4 slab, SOCK_LionBastion_Guardroom, or SOCK_WisteriaGateway_Portal!)
    in_t4_south_clamp = _smoothstep(1.2, 0.0, _sdf_box(X, Y, -85.5, -14.0, -1.5, 4.5))
    Z = Z * (1.0 - in_t4_south_clamp) + np.minimum(Z, 60.42) * in_t4_south_clamp
    in_t4_west_clamp = _smoothstep(0.8, 0.0, _sdf_box(X, Y, -85.5, 4.5, -63.8, 58.0))
    Z = Z * (1.0 - in_t4_west_clamp) + np.minimum(Z, 60.42) * in_t4_west_clamp
    in_garden_lower_clamp = _smoothstep(1.2, 0.0, _sdf_box(X, Y, -67.0, 34.0, -49.8, 72.0))
    Z = Z * (1.0 - in_garden_lower_clamp) + np.minimum(Z, 63.20) * in_garden_lower_clamp
    in_wisteria_portal_clamp = _smoothstep(1.2, 0.0, _sdf_box(X, Y, -11.5, -1.5, -1.5, 8.2))
    Z = Z * (1.0 - in_wisteria_portal_clamp) + np.minimum(Z, 60.42) * in_wisteria_portal_clamp

    # Expose the blind arcade above a stepped rock bench. Soften its ends into
    # the crag, with a steeper scarp immediately below the west retaining wall.
    bench = _smoothstep(-100, -88, Y) * _smoothstep(-78, -81, Y)
    bench *= _smoothstep(-32, -24, X) * _smoothstep(28, 20, X)
    ledge = 17.8 + 1.2 * np.sin(.32 * X) + .6 * np.sin(.62 * Y)
    Z -= bench * np.maximum(0, Z - ledge)
    # Broken cliff nose below the keep, descending from T4 into the upper crag.
    nose = np.exp(-((X+14)/18)**2 - ((Y+32)/17)**2)
    Z += nose * (3.5 + 1.15 * np.sin(.71*X + .29*Y))

    for section in spec["crag_sections"]:
        xs,heights = np.array(section["crest_xz"]).T
        crest = np.interp(X,xs,heights)
        crest_y = section["y"] + 1.6*np.sin(.18*X)
        extent = _smoothstep(xs[0]-8,xs[0],X)*_smoothstep(xs[-1]+8,xs[-1],X)
        rise = _smoothstep(crest_y-section["south_run_m"],crest_y,Y)
        fall = _smoothstep(crest_y+section["north_run_m"],crest_y,Y)
        shelf = crest - 1.3*abs(np.sin(.41*X+.16*Y))
        Z += extent*rise*fall*np.maximum(0,shelf-Z)

    # Flatten garden support where the rear enclosure turns behind the wing.
    support = _smoothstep(12,0,_sdf_box(X,Y,-48,70,-27,83))
    Z = np.maximum(Z,63.8*support)

    # Promoted W2-W3 eastern hillside shoulder (receding east of X=85) and south
    # bedrock promontory under the 1:1 east wing, towers and stepped gallery.
    shoulder_z, east_mask = pl.eval_east_hillside_shoulder_z(X, Y)
    Z = np.where(east_mask > 1e-4, Z + east_mask * np.maximum(0.0, shoulder_z - Z), Z)
    prom_z, prom_env = pl.eval_east_promontory_z(X, Y)
    Z = np.where(prom_env > 1e-4, np.maximum(Z, prom_z), Z)

    # 8. Strict Walkable Corridor Clamp (guarantees terrain NEVER pokes through stairs or ramps!)
    wps = _get_waypoints(spec)
    kp = _compute_ramp_key_points(wps)

    corridor_segments = [
        (wps["WP02_GrandStairFoot"], wps["WP03_GrandStairTop"], 3.6, 1.50, False),
        (wps["WP03_GrandStairTop"], wps["WP04_RetainingArcadeMid"], 2.8, 0.30, False),
        (wps["WP04_RetainingArcadeMid"], kp["p45_top"], 2.8, 0.30, False),
        (kp["p45_top"], wps["WP05_CragPavilionTurn"], 2.8, 0.30, False),
        (wps["WP05_CragPavilionTurn"], kp["p56_bot"], 2.8, 0.30, False),
        (kp["p56_bot"], wps["WP06_GatehouseApproach"], 2.8, 0.30, False),
        (wps["WP06_GatehouseApproach"], kp["p67_top"], 2.8, 0.30, False),
        (kp["p67_top"], wps["WP07_HillsideGatehouse"], 2.8, 0.30, False),
        (wps["WP07_HillsideGatehouse"], kp["p78_bot"], 2.8, 0.30, False),
        (kp["p78_bot"], wps["WP08_UpperSwitchbackE"], 2.9, 0.35, False),
        (wps["WP08_UpperSwitchbackE"], wps["WP09_UpperSwitchbackW"], 2.9, 0.35, False),
        (wps["WP09_UpperSwitchbackW"], wps["WP10_WisteriaGateway"], 2.9, 0.30, True),
    ]
    for p_a, p_b, hw, drop, blend_end_to_t4 in corridor_segments:
        d, t, z_seg = _segment_proj_np(X, Y, p_a, p_b)
        w_corr = _smoothstep(hw + 2.4, hw, d)
        if blend_end_to_t4:
            # Release terrain clamp only within the final 0.7m before WP10 so T4 stays
            # flush at 60.6m without ever poking above the ascending WP09->WP10 ramp!
            w_corr = w_corr * _smoothstep(1.0, 0.975, t)
        target_max = z_seg - drop
        Z = np.where(w_corr > 0.0, np.minimum(Z, Z * (1.0 - w_corr) + target_max * w_corr), Z)

    # Gatehouse interior + south portal apron clamp (X in [29.0, 41.0], Y in [-84.0, -68.5])
    # Ensures SOCK_HillsideGatehouse_Entry (35, -79, 24) and flanking 2.0m walls are clear!
    d_gh = _sdf_box(X, Y, 29.0, -84.0, 41.0, -68.5)
    w_gh = _smoothstep(2.4, 0.0, d_gh)
    Z = np.where(w_gh > 0.0, np.minimum(Z, Z * (1.0 - w_gh) + 23.55 * w_gh), Z)

    # Z01 STR_CourtyardStairs clearance (X=-33.5, Y=-2.0..+5.0, Z=60.6->64.0)
    d_cs, _, z_cs = _segment_proj_np(X, Y, (-33.5, -2.0, 60.6), (-33.5, 5.0, 64.0))
    w_cs = _smoothstep(3.8, 2.5, d_cs)
    Z = np.where(w_cs > 0.0, np.minimum(Z, Z * (1.0 - w_cs) + (z_cs - 0.18) * w_cs), Z)

    # Sunken Lawn interior depression (-0.18m) so STR_SunkenLawn grass slab sits at exact Z=0.0m
    in_court = _smoothstep(0.6, 0.0, _sdf_box(X, Y, -22.6, -156.1, 25.6, -123.9))
    Z = Z * (1.0 - in_court) + (-0.18) * in_court

    # The foreground lawn continues under the hedge and onto the viewing terrace.
    meadow = _smoothstep(2.0,0.0,_sdf_box(X,Y,-36,-169,39,-154))
    Z -= meadow*np.maximum(Z+.16,0)
    # The eastbound courtyard stair rises along X, with both landings on grade.
    notch = _smoothstep(.7,0.0,_sdf_box(X,Y,-37,1.0,-27.9,6.4))
    stair_z = 60.6+3.4*np.clip((X+34.28)/5.76,0,1)
    Z -= notch*np.maximum(Z-stair_z+.35,0)

    # Notch for Grand Staircase foot (X=14.3..20.7, Y=-125.0..-121.5)
    in_gs_notch = _smoothstep(0.8, 0.0, _sdf_box(X, Y, 14.3, -125.0, 20.7, -121.8))
    Z = np.minimum(Z, Z * (1.0 - in_gs_notch) + (-0.18) * in_gs_notch)

    # Notch for STR_SunkenLawnLeftSteps (X=-14.6..-11.4, Y=-124.8..-122.0)
    in_ls_notch = _smoothstep(0.6, 0.0, _sdf_box(X, Y, -14.6, -124.8, -11.4, -122.0))
    Z = np.minimum(Z, Z * (1.0 - in_ls_notch) + (-0.10) * in_ls_notch)

    return Z


def _build_closed_heightfield_slab(
    name: str,
    xs: np.ndarray,
    ys: np.ndarray,
    Z: np.ndarray,
    z_bottom: float,
    collection: bpy.types.Collection,
    mat: bpy.types.Material,
) -> bpy.types.Object:
    """Watertight closed manifold terrain slab from 2D grid Z[ny, nx]."""
    ny, nx = Z.shape
    bm = bmesh.new()

    top_grid: list[list[bmesh.types.BMVert]] = []
    for j in range(ny):
        y = float(ys[j])
        top_grid.append([bm.verts.new((float(xs[i]), y, float(Z[j, i]))) for i in range(nx)])

    for j in range(ny - 1):
        for i in range(nx - 1):
            bm.faces.new((
                top_grid[j][i],
                top_grid[j][i + 1],
                top_grid[j + 1][i + 1],
                top_grid[j + 1][i],
            ))

    perim_top: list[bmesh.types.BMVert] = []
    for i in range(nx):
        perim_top.append(top_grid[0][i])
    for j in range(1, ny):
        perim_top.append(top_grid[j][nx - 1])
    for i in range(nx - 2, -1, -1):
        perim_top.append(top_grid[ny - 1][i])
    for j in range(ny - 2, 0, -1):
        perim_top.append(top_grid[j][0])

    perim_bot = [bm.verts.new((v.co.x, v.co.y, z_bottom)) for v in perim_top]
    n_p = len(perim_top)
    for k in range(n_p):
        kn = (k + 1) % n_p
        bm.faces.new((perim_top[k], perim_bot[k], perim_bot[kn], perim_top[kn]))

    cx = 0.5 * (float(xs[0]) + float(xs[-1]))
    cy = 0.5 * (float(ys[0]) + float(ys[-1]))
    v_center = bm.verts.new((cx, cy, z_bottom))
    for k in range(n_p):
        kn = (k + 1) % n_p
        bm.faces.new((v_center, perim_bot[kn], perim_bot[k]))

    return _finalize_bmesh(bm, name, collection, mat=mat, merge_dist=0.0)


def _build_main_terrain(spec: dict, collection: bpy.types.Collection, mats: dict) -> bpy.types.Object:
    # ~1.75m grid over [-148, +188] x [-210, +105] (193 x 181 grid)
    xs = np.linspace(-148.0, 188.0, 193)
    ys = np.linspace(-210.0, 105.0, 181)
    X, Y = np.meshgrid(xs, ys)
    Z = _eval_main_terrain_z(X, Y, spec)
    return _build_closed_heightfield_slab(
        "TER_MainCliffCampus", xs, ys, Z, z_bottom=-14.0, collection=collection, mat=mats["terrain_rock"]
    )


def _build_closed_grid_slab(
    name: str,
    X: np.ndarray,
    Y: np.ndarray,
    Z: np.ndarray,
    z_bottom: float,
    collection: bpy.types.Collection,
    mat: bpy.types.Material,
) -> bpy.types.Object:
    """Watertight closed manifold terrain slab from arbitrary 2D meshgrids X, Y, Z."""
    ny, nx = Z.shape
    bm = bmesh.new()

    top_grid: list[list[bmesh.types.BMVert]] = [
        [bm.verts.new((float(X[j, i]), float(Y[j, i]), float(Z[j, i]))) for i in range(nx)]
        for j in range(ny)
    ]
    for j in range(ny - 1):
        for i in range(nx - 1):
            bm.faces.new((
                top_grid[j][i],
                top_grid[j][i + 1],
                top_grid[j + 1][i + 1],
                top_grid[j + 1][i],
            ))

    perim_top: list[bmesh.types.BMVert] = []
    for i in range(nx):
        perim_top.append(top_grid[0][i])
    for j in range(1, ny):
        perim_top.append(top_grid[j][nx - 1])
    for i in range(nx - 2, -1, -1):
        perim_top.append(top_grid[ny - 1][i])
    for j in range(ny - 2, 0, -1):
        perim_top.append(top_grid[j][0])

    perim_bot = [bm.verts.new((v.co.x, v.co.y, z_bottom)) for v in perim_top]
    n_p = len(perim_top)
    for k in range(n_p):
        kn = (k + 1) % n_p
        bm.faces.new((perim_top[k], perim_bot[k], perim_bot[kn], perim_top[kn]))

    cx = float(np.mean(X))
    cy = float(np.mean(Y))
    v_center = bm.verts.new((cx, cy, z_bottom))
    for k in range(n_p):
        kn = (k + 1) % n_p
        bm.faces.new((v_center, perim_bot[kn], perim_bot[k]))

    return _finalize_bmesh(bm, name, collection, mat=mat, merge_dist=0.0)


def _build_rear_crossing_bank(collection: bpy.types.Collection, mats: dict) -> bpy.types.Object:
    """Promoted L1-L3 rear crossing terrain banks, dry valley gully cut and stair grades."""
    from greybox import promoted_layout as pl

    s_vals = np.linspace(-4.0, 132.0, 69)
    d_vals = np.linspace(116.0, 222.0, 54)
    S, D = np.meshgrid(s_vals, d_vals)
    Z = pl.eval_rear_crossing_bank_z(S, D)
    plane = pl.REAR_ORIGIN_XY + np.stack((S, D), axis=-1) @ pl.REAR_FRAME
    return _build_closed_grid_slab(
        "TER_RearCrossingBank",
        plane[:, :, 0],
        plane[:, :, 1],
        Z,
        z_bottom=-10.0,
        collection=collection,
        mat=mats["terrain_rock"],
    )


def _build_distant_valley(collection: bpy.types.Collection, mats: dict) -> bpy.types.Object:
    """Surrounding distant forested valley & hillside horizon for CAM_REF_BELOW & CAM_REF_ABOVE."""
    from greybox import promoted_layout as pl

    xs = np.linspace(-520.0, 560.0, 91)
    ys = np.linspace(-380.0, 420.0, 73)
    X, Y = np.meshgrid(xs, ys)

    d_inner = _sdf_box(X, Y, -142.0, -204.0, 182.0, 98.0)
    w_outer = _smoothstep(0.0, 55.0, d_inner)

    # Left (West) forested valley hillside visible on left horizon of reference/below.png
    west_ridge = 72.0 * _smoothstep(-125.0, -320.0, X) * _smoothstep(-160.0, 120.0, Y)
    # Distant northern wooded hills behind the castle (upper background of reference/above.png)
    north_hills = 68.0 * _smoothstep(105.0, 300.0, Y) * (0.75 + 0.25 * np.cos(0.014 * X))
    # Eastern hillside skirt beyond STR_EastSpireTower
    east_ridge = 64.0 * _smoothstep(175.0, 360.0, X) * _smoothstep(-160.0, 120.0, Y)
    # Gentle south meadow floor behind CAM_REF_BELOW
    south_floor = 8.0 * _smoothstep(-215.0, -340.0, Y)

    undulation = (
        9.0 * np.sin(0.016 * X + 0.011 * Y)
        + 4.5 * np.cos(0.028 * X - 0.021 * Y + 0.8)
    )
    Z_outer = np.maximum.reduce([west_ridge, north_hills, east_ridge, south_floor])
    Z = np.where(d_inner <= 1.0, -8.0, np.maximum(-6.0, (Z_outer + undulation) * w_outer - 8.0 * (1.0 - w_outer)))

    # Keep CAM_REF_BELOW (4, -193, 7.2) sightline totally unobstructed
    near_south_cam = _smoothstep(65.0, 30.0, np.hypot(X - 4.0, Y + 193.0))
    Z = np.minimum(Z, -6.0 * near_south_cam + Z * (1.0 - near_south_cam))

    # Keep coarse background relief below the promoted L2 rear meadow & dry valley gully
    pts = np.stack((X, Y), axis=-1) - pl.REAR_ORIGIN_XY
    S = pts[:, :, 0] * pl.REAR_FRAME[0, 0] + pts[:, :, 1] * pl.REAR_FRAME[0, 1]
    D = pts[:, :, 0] * pl.REAR_FRAME[1, 0] + pts[:, :, 1] * pl.REAR_FRAME[1, 1]
    gully_dist = np.maximum.reduce([54.0 - S, S - 123.0, 110.0 - D, D - 188.0, np.zeros_like(S)])
    Z = np.where((Z > 28.0) & (gully_dist < 19.0), 28.0 + (Z - 28.0) * pl.ease(gully_dist / 19.0), Z)

    return _build_closed_heightfield_slab(
        "TER_DistantValley", xs, ys, Z, z_bottom=-26.0, collection=collection, mat=mats["terrain_valley"]
    )


# ---------------------------------------------------------------------------
# Z02 Structures (Masterplan v2: all 9 spec structures + walkable climb-way)
# ---------------------------------------------------------------------------

def _build_sunken_lawn_complex(
    collection: bpy.types.Collection,
    scale_collection: bpy.types.Collection,
    mats: dict,
) -> tuple[list[bpy.types.Object], list[bpy.types.Object], dict, list[bpy.types.Object]]:
    """Build STR_SunkenLawn (48x32m at (1.5,-140,0)), walls, hedges,
    STR_SunkenLawnLeftSteps at (-13,-124,0), and 24 robed 1.75m human figures.
    """
    objs: list[bpy.types.Object] = []
    walkables: list[bpy.types.Object] = []

    cx, cy = 1.5, -140.0
    w, d = 48.0, 39.0
    cy = -143.5
    x0, x1 = cx - 0.5 * w, cx + 0.5 * w  # -22.5 .. +25.5
    y0, y1 = cy - 0.5 * d, cy + 0.5 * d  # -156.0 .. -124.0

    # 1. Flat grass court at exact Z=0.0m + threshold apron into Grand Staircase foot
    bm_lawn = bmesh.new()
    _add_box(bm_lawn, x0, x1, y0, y1, -0.35, 0.0)
    # Threshold apron into Grand Staircase foot (X=14.5..20.5, Y=-124.5..-123.5)
    _add_box(bm_lawn, 14.3, 20.7, y1 - 0.5, y1 + 0.5, -0.35, 0.0)
    # South outer lawn approach meadow (flat from Y=-168 to -156)
    _add_box(bm_lawn, -38.0, 42.0, -168.0, y0, -0.35, 0.0)
    lawn_obj = _finalize_bmesh(bm_lawn, "STR_SunkenLawn", collection, mat=mats["grass_lawn"])
    objs.append(lawn_obj)
    walkables.append(lawn_obj)

    # 2. Ashlar retaining walls (1.30m high, Z=0.0..1.30m) on W, N, E + stone coping + piers
    bm_wall = bmesh.new()
    wt = 0.65
    wh = 1.30
    # West retaining wall
    _add_box(bm_wall, x0 - wt, x0, y0 - wt, y1 + wt, -0.2, wh)
    _add_box(bm_wall, x0 - wt - 0.08, x0 + 0.08, y0 - wt, y1 + wt, wh, wh + 0.12)
    # East retaining wall
    _add_box(bm_wall, x1, x1 + wt, y0 - wt, y1 + wt, -0.2, wh)
    _add_box(bm_wall, x1 - 0.08, x1 + wt + 0.08, y0 - wt, y1 + wt, wh, wh + 0.12)
    # North retaining wall (openings for STR_SunkenLawnLeftSteps [-14.4..-11.6] & STR_GrandStaircase [14.5..20.5])
    for sx0, sx1 in ((x0, -14.4), (-11.6, 15.4), (18.6, x1)):
        _add_box(bm_wall, sx0, sx1, y1, y1 + wt, -0.2, wh)
        _add_box(bm_wall, sx0, sx1, y1 - 0.08, y1 + wt + 0.08, wh, wh + 0.12)
    # West garden stepped return wing wall (left foreground of reference/below.png)
    _add_box(bm_wall, -38.0, x0 - wt, y0 + 2.0, y0 + 2.0 + wt, -0.2, wh)
    _add_box(bm_wall, -38.0, x0 - wt, y0 + 1.92, y0 + 2.08 + wt, wh, wh + 0.12)
    for px, py in ((-14.75, y1 + 0.3), (-11.25, y1 + 0.3), (x0 - 0.3, y0 + 2.3), (x0 - 3.6, y0 + 2.3)):
        _add_box(bm_wall, px - 0.45, px + 0.45, py - 0.45, py + 0.45, -0.2, wh + 0.35)
    wall_obj = _finalize_bmesh(bm_wall, "STR_SunkenLawn_Walls", collection, mat=mats["stone_wall"])
    objs.append(wall_obj)

    # 3. Clipped Boxwood Hedges (1.50m tall atop 1.30m retaining walls -> Z=1.30..2.80m)
    bm_hedge = bmesh.new()
    ht = 1.50
    hw = 1.15
    _add_box(bm_hedge, x0 - wt - hw, x0 - wt, y0 + 2.6, y1 + wt + hw, wh - 0.1, wh + ht)
    _add_box(bm_hedge, x1 + wt, x1 + wt + hw, y0, y1 + wt + hw, wh - 0.1, wh + ht)
    for sx0, sx1 in ((x0 - wt - hw, -14.7), (-11.3, 15.1), (18.9, x1 + wt + hw)):
        _add_box(bm_hedge, sx0, sx1, y1 + wt, y1 + wt + hw, wh - 0.1, wh + ht)
    # Stepped tall boxwood corner & gate piers (matching reference/below.png)
    for px, py, extra_h in (
        (x0 - 0.8, y1 + 1.2, 0.55),
        (-15.3, y1 + 1.2, 0.45),
        (-10.7, y1 + 1.2, 0.45),
        (14.3, y1 + 1.2, 0.55),
        (19.8, y1 + 1.2, 0.55),
        (x1 + 0.8, y1 + 1.2, 0.55),
        (x0 - 4.5, y0 + 3.2, 0.30),
        (x0 - 10.5, y0 + 3.2, 0.30),
    ):
        _add_box(bm_hedge, px - 0.8, px + 0.8, py - 0.8, py + 0.8, wh - 0.1, wh + ht + extra_h)

    # South foreground clipped hedge on Z=0.0m lawn rim (0.95m tall with left opening gap,
    # letting CAM_REF_BELOW at Z=7.2m view all 24 figures cleanly head-to-toe)
    _add_box(bm_hedge, -34.0, -13.75, y0 - 1.1, y0, -0.1, 0.95)
    _add_box(bm_hedge, -12.8, 28.0, y0 - 1.1, y0, -0.1, 0.95)
    hedge_obj = _finalize_bmesh(bm_hedge, "STR_SunkenLawn_Hedges", collection, mat=mats["hedge"])
    objs.append(hedge_obj)

    # 4. STR_SunkenLawnLeftSteps: 2.8m W, 7 risers (0.186m rise, 0.32m tread) at (-13.0, -124.0)
    bm_ls = bmesh.new()
    n_ls = 7
    ls_rise = wh / n_ls  # 0.1857m
    ls_tread = 0.32
    ls_y_start = y1
    _add_box(bm_ls,-14.4,-11.6,y1-.55,y1,-.2,0)
    for i in range(n_ls):
        sy0 = ls_y_start + i * ls_tread
        sy1 = ls_y_start + (i + 1) * ls_tread + 0.04
        sz1 = (i + 1) * ls_rise
        _add_box(bm_ls, -14.4, -11.6, sy0, sy1, -0.2, sz1)
    _add_box(bm_ls, -14.4, -11.6, ls_y_start + n_ls * ls_tread, ls_y_start + n_ls * ls_tread + 1.6, -0.2, wh)
    _add_box(bm_ls, -14.8, -14.4, ls_y_start, ls_y_start + n_ls * ls_tread + 1.2, -0.2, wh + 0.45)
    _add_box(bm_ls, -11.6, -11.2, ls_y_start, ls_y_start + n_ls * ls_tread + 1.2, -0.2, wh + 0.45)
    ls_obj = _finalize_bmesh(bm_ls, "STR_SunkenLawnLeftSteps", collection, mat=mats["stone_walkway"])
    objs.append(ls_obj)
    walkables.append(ls_obj)

    ls_spec = {
        "object": ls_obj,
        "width_m": 2.8,
        "riser_count": n_ls,
        "riser_height_m": ls_rise,
        "tread_depth_m": ls_tread,
        "landing_count": 0,
        "start_xyz": [-13.0, ls_y_start, 0.0],
        "end_xyz": [-13.0, ls_y_start + n_ls * ls_tread, wh],
    }

    # 5. Ring of 24 robed 1.75m human scale figures (23 dark-robed in 21m ring + 1 gold center)
    # Offset ring angles slightly & place gold center figure 1.4m NW of WP01 (1.5,-140) so
    # zero figures lie directly on WP01->WP02 (45 deg diagonal).
    human_objs: list[bpy.types.Object] = []

    def make_robed_figure(name: str, fx: float, fy: float, mat: bpy.types.Material) -> bpy.types.Object:
        bm_f = bmesh.new()
        _add_cylinder(bm_f, 0.0, 0.0, 0.0, 1.15, r_bot=0.25, r_top=0.19, segs=12)
        _add_cylinder(bm_f, 0.0, 0.0, 1.14, 1.48, r_bot=0.19, r_top=0.21, segs=12)
        _add_cylinder(bm_f, 0.0, 0.0, 1.47, 1.54, r_bot=0.07, r_top=0.065, segs=10)
        _add_cylinder(bm_f, 0.0, 0.0, 1.53, 1.65, r_bot=0.085, r_top=0.105, segs=12)
        _add_cylinder(bm_f, 0.0, 0.0, 1.65, 1.75, r_bot=0.105, r_top=0.04, segs=12)
        return _finalize_bmesh(bm_f, name, scale_collection, location=(fx, fy, 0.0), mat=mat)

    n_ring = 23
    rx, ry = 12.6, 12.0  # ~21.0m dia. ring matching masterplan v2
    for idx in range(n_ring):
        # Start at 5.0 deg so 45 deg diagonal passes cleanly between figures
        ang = math.radians(5.0 + idx * (360.0 / n_ring))
        fx = cx - 3.2 + rx * math.cos(ang)
        fy = -141.8 + ry * math.sin(ang)
        fig = make_robed_figure(f"FIG_Human_{idx + 1:02d}", fx, fy, mats["human_robe"])
        human_objs.append(fig)
        objs.append(fig)

    # 24th figure: gold-robed central figure (matching reference/below.png center figure, offset 1.4m from WP01)
    gold_fig = make_robed_figure("FIG_Human_24_Center", cx - 4.25, -139.0, mats["human_robe_gold"])
    human_objs.append(gold_fig)
    objs.append(gold_fig)

    return objs, walkables, ls_spec, human_objs


def _build_grand_staircase(struct, collection, mats):
    """Short lawn entry and two upper flights on offset landings."""
    params = struct["architectural_features"]
    flights = params["flights"]
    x_end, y_end = params["arrival_xy"]
    width = struct["size_xy"][0]
    east_extensions = params["east_extension_by_flight_m"]
    half = width / 2
    rise = (struct["eave_z"] - struct["base_z"]) / sum(f[0] for f in flights)
    steps, rails = bmesh.new(), bmesh.new()
    z = struct["base_z"]
    _,first_y,first_x = flights[0]
    _add_box(steps,first_x-half, first_x+half,first_y-.55,first_y,z-.4,z)
    for i, (count, y, x) in enumerate(flights):
        tread = params["tread_depth_m"] if i == 0 else params["upper_tread_m"]
        run = count * tread
        last_x = x if i == 0 else (flights[i+1][2] if i+1 < len(flights) else x_end)
        for j in range(count):
            left = x + (last_x - x) * j/count - half
            z += rise
            _add_box(steps, left, left+width+east_extensions[i], y+j*tread, y+(j+1)*tread+.003, z-2, z)
        if i+1 < len(flights):
            _, next_y, next_x = flights[i+1]
            _add_box(steps, min(last_x,next_x)-half, max(last_x+east_extensions[i],next_x+east_extensions[i+1])+half,
                     y+run-.003, next_y+.003, z-2, z)
        else:
            _add_box(steps, last_x-half, last_x+half+east_extensions[i], y+run-.003, y_end+1.8, z-2, z)
        for sign in (-1, 1):
            dx = sign*(half+.18) + (east_extensions[i] if sign>0 else 0)
            # The lower cheek returns at the hedge. Leave the offset landing clear.
            _add_ribbon_solid(rails, (x+dx,y,z-count*rise+.72),
                              (last_x+dx,y+run,z+.72),
                              lambda s:.18, lambda s:.18, lambda s:2.2, 8)
            for px,py,pz in [(x+dx,y,z-count*rise),(last_x+dx,y+run,z)]:
                if i==1 or (i==0 and py>y): continue
                _add_box(rails,px-.24,px+.24,py-.22,py+.22,pz-.7,pz+.98)
    stair = _finalize_bmesh(steps,struct["id"],collection,mat=mats["stone_walkway"])
    cheeks = _finalize_bmesh(rails,struct["id"]+"_Balustrades",collection,mat=mats["stone_wall"])
    return stair, [stair,cheeks], dict(riser_height_m=rise,width_m=width)

def _build_retaining_arcade_and_ramps(
    spec: dict,
    collection: bpy.types.Collection,
    mats: dict,
) -> tuple[list[bpy.types.Object], list[bpy.types.Object]]:
    """Build STR_RetainingArcade (4 recessed blind semicircular arches at X=+10m),
    STR_UpperCragSwitchbackWall (with vaulted pass-through arch for WP07->WP08),
    and all continuous walkable climb-way ramps from WP03 (17.5,-100,11.2) to
    WP10 (-6.5, 3.5, 60.6).
    """
    wps = _get_waypoints(spec)
    kp = _compute_ramp_key_points(wps)
    wp3 = wps["WP03_GrandStairTop"]      # (17.5, -100.0, 11.2)
    wp4 = wps["WP04_RetainingArcadeMid"] # (6.0, -85.0, 17.5)
    wp5 = wps["WP05_CragPavilionTurn"]   # (-5.0, -76.0, 23.0)
    wp6 = wps["WP06_GatehouseApproach"]  # (20.0, -78.0, 23.5)
    wp7 = wps["WP07_HillsideGatehouse"]  # (35.0, -74.0, 24.0)
    wp8 = wps["WP08_UpperSwitchbackE"]   # (28.0, -52.0, 36.0)
    wp9 = wps["WP09_UpperSwitchbackW"]   # (4.0, -24.0, 48.5)
    wp10 = wps["WP10_WisteriaGateway"]   # (-6.5, 3.5, 60.6)

    p45_top = kp["p45_top"]
    p56_bot = kp["p56_bot"]
    p67_top = kp["p67_top"]
    p78_bot = kp["p78_bot"]

    objs: list[bpy.types.Object] = []
    walkables: list[bpy.types.Object] = []

    # --- 1. Lower Switchback Ramp: WP03 -> WP04 -> p45_top + Flat Turning Landing at WP05 (Z=23.0m) ---
    bm_low = bmesh.new()
    _add_polyline_ribbon(
        bm_low,
        [wp3, wp4, p45_top],
        w_left_fn=lambda s, L: min(2.3, 0.35 + 0.85 * s),
        w_right_fn=lambda s, L: min(2.1, 0.55 + 0.30 * max(0.0, L - s)),
        depth_fn=lambda s, L: 7.0,
        step_len=0.75,
    )
    # Flat level turning plaza at WP05 (-5.0, -76.0, 23.0) ending cleanly at p45_top[0]
    # so it NEVER overhangs WP04->WP05 while seamlessly joining p45_top and p56_bot!
    _add_box(bm_low, -7.8, p45_top[0] + 0.02, -78.8, -74.8, 15.0, wp5[2])
    ramp_low_obj = _finalize_bmesh(bm_low, "STR_AscentWalkway_Lower", collection, mat=mats["stone_walkway"])
    objs.append(ramp_low_obj)
    walkables.append(ramp_low_obj)

    # --- 2. Mid Terrace Walkway: p56_bot (Z=23.0m) -> WP06 (Z=23.5m) -> p67_top (Z=24.0m) ---
    bm_mid = bmesh.new()
    _add_polyline_ribbon(
        bm_mid,
        [p56_bot, wp6, p67_top],
        w_left_fn=lambda s, L: 2.3,
        w_right_fn=lambda s, L: min(2.3, 0.55 + 0.30 * s),
        depth_fn=lambda s, L: 7.0,
        step_len=0.75,
    )
    ramp_mid_obj = _finalize_bmesh(bm_mid, "STR_AscentWalkway_Mid", collection, mat=mats["stone_walkway"])
    objs.append(ramp_mid_obj)
    walkables.append(ramp_mid_obj)

    # --- 3. Upper Switchback Climb-Way: WP07 (24m) -> WP08 (36m) -> WP09 (48.5m) -> WP10 (60.6m) ---
    # Taper west (left) edge slightly at s=0 (WP07) so it never encroaches on WP06->WP07 at the 87 deg turn.
    # Start 0.12m back under the Z=24.0 gatehouse floor so the vertical start cap never ties at WP07.
    p78_start = (
        p78_bot[0] - 0.005 * (wp8[0] - p78_bot[0]),
        p78_bot[1] - 0.005 * (wp8[1] - p78_bot[1]),
        p78_bot[2] - 0.005 * (wp8[2] - p78_bot[2]),
    )
    bm_up = bmesh.new()
    _add_polyline_ribbon(
        bm_up,
        [p78_start, wp8, wp9, wp10],
        w_left_fn=lambda s, L: min(2.2, 0.45 + 0.70 * s),
        w_right_fn=lambda s, L: 2.2,
        depth_fn=lambda s, L: 8.5,
        step_len=0.75,
    )
    # Flush courtyard threshold landing strictly NORTH of WP10 (-6.5, 3.5, 60.6) into T4
    _add_box(bm_up, -9.2, -4.0, 3.48, 5.8, 57.5, 60.6)
    ramp_up_obj = _finalize_bmesh(bm_up, "STR_AscentWalkway_Upper", collection, mat=mats["stone_walkway"])
    objs.append(ramp_up_obj)
    walkables.append(ramp_up_obj)

    # --- 4. STR_RetainingArcade (curved crag retaining wall + 4 recessed blind semicircular arches at X=+10m) ---
    bm_arc = bmesh.new()

    # 4a. Central 4-arch blind semicircular arcade centered near (12.5, -82.6) (X=+6.5..+18.5),
    # strictly NORTH of WP03->WP04 (>1.5m clear!) and strictly SOUTH of WP05->WP06!
    n_arches = 4
    arc_x0, arc_x1 = 1.3, 11.7
    arc_y_front = -80.2
    front_t = 0.85
    back_t = 1.55
    bay_w = (arc_x1 - arc_x0) / n_arches  # 3.0m
    arch_span = 2.05
    z_base_arc = 13.0
    z_eave_arc = 25.85
    z_top_arc = 26.4
    for i in range(n_arches):
        bx0 = arc_x0 + i * bay_w
        bx1 = bx0 + bay_w
        bcx = 0.5 * (bx0 + bx1)
        z_apex = z_eave_arc - 0.55
        z_spring = z_apex - 0.5 * arch_span  # exact semicircular arch!
        _add_arched_wall_y(
            bm_arc,
            bx0,
            bx1,
            arc_y_front - front_t,
            arc_y_front,
            z_base_arc,
            z_top_arc,
            arch_cx=bcx,
            arch_w=arch_span,
            z_spring=z_spring,
            z_apex=z_apex,
            half_segs=6,
        )
        # Solid recessed ashlar backing behind blind arch
        _add_box(bm_arc, bx0, bx1, arc_y_front, arc_y_front + back_t, z_base_arc, z_eave_arc - 0.1)
        # Coping stringcourse + vertical pilaster between arches
        _add_box(bm_arc, bx0, bx1, arc_y_front - front_t - 0.14, arc_y_front + 0.12, z_top_arc, z_top_arc + 0.22)
        _add_box(bm_arc, bx0 - 0.16, bx0 + 0.16, arc_y_front - front_t - 0.22, arc_y_front - front_t, z_base_arc, z_eave_arc)

    # 4b. East wing of Retaining Arcade sweeping from (18.5, -82.6) -> (28.0, -81.8) -> (33.2, -80.2)
    # strictly south of WP05->WP06->WP07, tying into Hillside Gatehouse south crag!
    _add_polyline_ribbon(
        bm_arc,
        [(11.7, -80.2, 26.4), (23.0, -80.6, 25.6), (28.0, -81.8, 24.9), (33.2, -80.2, 24.2)],
        w_left_fn=lambda s, L: 1.2,
        w_right_fn=lambda s, L: 1.2,
        depth_fn=lambda s, L: 11.5,
        step_len=2.0,
    )

    # 4c. West retaining wall wing sweeping beneath Crag Watch Pavilion:
    # runs along south outer edge of WP04->WP05 ramp (clear by >2.4m!) from (3.5, -86.2, 19.2)
    # up to (-7.5, -78.8, 24.0), then continues west to (-25.0, -78.0, 24.0) matching reference/below.png!
    _add_polyline_ribbon(
        bm_arc,
        [(-34.0,-80,25.6),(-21.3,-80,26.6),(-8.8,-79,27.5)],
        w_left_fn=lambda s, L: 0.95,
        w_right_fn=lambda s, L: 0.95,
        depth_fn=lambda s, L: 10.5,
        step_len=2.0,
    )
    _add_polyline_ribbon(bm_arc,[(-35.5,-74,29.9),(-24,-73,30.75),(-11.8,-73.4,32.35)],
                         w_left_fn=lambda s,L:.7,w_right_fn=lambda s,L:.7,
                         depth_fn=lambda s,L:9.5,step_len=1.4)
    arcade_obj = _finalize_bmesh(bm_arc, "STR_RetainingArcade", collection, mat=mats["stone_wall"])
    objs.append(arcade_obj)

    # --- 5. STR_UpperCragSwitchbackWall (center (28,-52), 18x4m, Z=34->43.8->45m) ---
    # Front crenellated cliff rampart at Y in [-55.0, -53.0] (2.0m thick) spanning X in [19.0, 37.0]
    # with a REAL unobstructed 5.4m W x 6.4m H vaulted pass-through arch centered at X=28.6
    # so WP07->WP08 passes straight through with >5.5m headroom & >2.5m lateral clearance!
    # Plus secondary west crenellated ledge wall strictly south of WP08->WP09.
    bm_usw = bmesh.new()
    _add_arched_wall_y(
        bm_usw,
        x_min=25.0,
        x_max=37.0,
        y0=-55.0,
        y1=-53.0,
        z_base=31.0,
        z_top=48.3,
        z_top_fn=lambda x: 46.3+(x-25)/6,
        arch_cx=28.6,
        arch_w=5.4,
        z_spring=38.6,
        z_apex=41.4,
        half_segs=6,
    )
    # Deep foundation below solid flanking wall wings only (keeps arch clear!)
    _add_box(bm_usw, 25.0, 25.9, -55.0, -53.0, 26.0, 31.0)
    _add_box(bm_usw, 31.3, 37.0, -55.0, -53.0, 26.0, 31.0)
    # Crenellated merlons atop STR_UpperCragSwitchbackWall (Z=43.8..45.0m)
    for mx in np.linspace(25.6,36.4,7):
        _add_box(bm_usw, float(mx) - 0.55, float(mx) + 0.55, -55.0, -53.0, 46.3+(mx-25)/6, 47.5+(mx-25)/6)
    # Secondary west crenellated cliff ledge wall (visible left of main upper switchback wall in below.png,
    # strictly south of WP08->WP09!)
    _add_box(bm_usw, 3.0, 17.5, -58.5, -56.5, 24.0, 36.8)
    for mx in np.linspace(3.8, 16.7, 7):
        _add_box(bm_usw, float(mx) - 0.50, float(mx) + 0.50, -58.5, -56.5, 36.8, 37.9)
    usw_obj = _finalize_bmesh(bm_usw, "STR_UpperCragSwitchbackWall", collection, mat=mats["stone_wall"])
    objs.append(usw_obj)

    # --- 6. Outer Cliff Parapet Walls along Upper Climb-Way (clear of gateways & intersections) ---
    bm_par = bmesh.new()

    def add_outer_parapet(p_a, p_b, s_start: float, s_end: float, side: float, offset_m: float):
        dx, dy, dz = p_b[0] - p_a[0], p_b[1] - p_a[1], p_b[2] - p_a[2]
        L = math.hypot(dx, dy)
        if s_end <= s_start + 0.5 or L < 1e-4:
            return
        tx, ty = dx / L, dy / L
        nx, ny = -ty * side, tx * side
        u0, u1 = s_start / L, s_end / L
        q0 = (p_a[0] + dx * u0 + nx * offset_m, p_a[1] + dy * u0 + ny * offset_m, p_a[2] + dz * u0 + 1.05)
        q1 = (p_a[0] + dx * u1 + nx * offset_m, p_a[1] + dy * u1 + ny * offset_m, p_a[2] + dz * u1 + 1.05)
        _add_ribbon_solid(
            bm_par,
            q0,
            q1,
            w_left_fn=lambda s: 0.35,
            w_right_fn=lambda s: 0.35,
            depth_fn=lambda s: 7.5,
            n_steps=max(4, int((s_end - s_start) / 2.5)),
        )

    len_89 = math.hypot(wp9[0] - wp8[0], wp9[1] - wp8[1])
    len_910 = math.hypot(wp10[0] - wp9[0], wp10[1] - wp9[1])
    # South/outer parapet on WP08->WP09
    add_outer_parapet(wp8, wp9, 3.0, len_89 - 1.0, side=+1.0, offset_m=2.55)
    # West/outer parapet on WP09->WP10 (stops 5.0m before WP10 so clear of STR_WisteriaGateway!)
    add_outer_parapet(wp9, wp10, 1.0, len_910 - 5.0, side=+1.0, offset_m=2.55)

    par_obj = _finalize_bmesh(bm_par, "STR_AscentParapets", collection, mat=mats["stone_wall"])
    objs.append(par_obj)

    return objs, walkables


def _build_crag_watch_pavilion(
    collection: bpy.types.Collection,
    mats: dict,
) -> tuple[list[bpy.types.Object], list[bpy.types.Object]]:
    """Build STR_CragWatchPavilion: 6.4m dia. (r=3.2m) circular roofed pavilion w/ 8 arched
    openings at (-5.0, -72.0, 24.0), eave 29.5m, conical slate peak 34.5m.
    """
    cx, cy, bz = -4.5, -72.0, 24.0
    r_eave = 3.20      # 6.4m eaves diameter matching spec
    r_base = 2.95      # leaves >1.0m clear lateral distance to WP05 (-5.0, -76.0)
    eave_z = 34.05
    peak_z = 36.45

    bm_stone = bmesh.new()
    # Solid cylindrical foundation drum descending deep into the rocky crag
    _add_cylinder(bm_stone, 0.0, 0.0, -10.0, 0.0, r_bot=r_base + 0.45, r_top=r_base, segs=24)
    _add_cylinder(bm_stone, 0, 0, 0, eave_z-bz-1.5, r_bot=r_base, r_top=r_base, segs=24)
    # 8 perimeter columns forming 8 arched lookout windows
    n_cols = 8
    col_r = 2.55
    for i in range(n_cols):
        a = 2.0 * math.pi * i / n_cols
        _add_cylinder(bm_stone, col_r * math.cos(a), col_r * math.sin(a), 0.0, eave_z - bz, r_bot=0.25, r_top=0.22, segs=10)
    # Upper stone cornice ring & ceiling slab
    _add_hollow_ring(bm_stone, 0.0, 0.0, (eave_z - bz) - 0.85, eave_z - bz, r_in=2.15, r_out=r_base + 0.18, segs=24)
    _add_cylinder(bm_stone, 0.0, 0.0, (eave_z - bz) - 0.40, eave_z - bz, r_bot=r_base, r_top=r_base, segs=24)
    # Low sill balustrade around 7 bays (leave south bay open toward WP05 turning terrace)
    for i in range(n_cols):
        if i == 5:  # south bay facing (-5, -76)
            continue
        a0 = 2.0 * math.pi * i / n_cols
        a1 = 2.0 * math.pi * (i + 1) / n_cols
        p0 = (col_r * math.cos(a0), col_r * math.sin(a0), 1.0)
        p1 = (col_r * math.cos(a1), col_r * math.sin(a1), 1.0)
        _add_ribbon_solid(bm_stone, p0, p1, lambda s: 0.20, lambda s: 0.20, lambda s: 1.0, n_steps=2)

    pav_stone = _finalize_bmesh(
        bm_stone, "STR_CragWatchPavilion", collection, location=(cx, cy, bz), mat=mats["stone_wall"]
    )

    bm_roof = bmesh.new()
    _add_cylinder(bm_roof, 0.0, 0.0, eave_z - bz, peak_z - bz - 0.65, r_bot=r_eave + 0.15, r_top=0.08, segs=24)
    _add_cylinder(bm_roof, 0.0, 0.0, peak_z - bz - 0.70, peak_z - bz, r_bot=0.16, r_top=0.02, segs=10)
    pav_roof = _finalize_bmesh(
        bm_roof, "STR_CragWatchPavilion_Roof", collection, location=(cx, cy, bz), mat=mats["slate_roof"]
    )
    return [pav_stone, pav_roof], [pav_stone]


def _build_hillside_gatehouse_and_bastions(
    collection: bpy.types.Collection,
    mats: dict,
) -> tuple[list[bpy.types.Object], list[bpy.types.Object]]:
    """Build STR_HillsideGatehouse (11x10m at (35,-74), floor Z=24m, eave 28.5m, stepped gable 33.5m,
    2.0m walls, REAL 4.2x5.4m pointed arch for SOCK_HillsideGatehouse_Entry) AND the Stepped Double
    Round Drum Bastion (STR_HillsideDrumBastion r=6.4m -> 57.5m + STR_HillsideDrumBastionEast r=4.8m -> 60.0m).
    """
    objs: list[bpy.types.Object] = []
    walkables: list[bpy.types.Object] = []

    # --- 1. STR_HillsideGatehouse ---
    # World footprint: X in [29.5, 40.5] (11m), Y in [-79.0, -69.0] (10m).
    # Local origin at (35.0, -74.0, 24.0) (exact floor datum of SOCK_HillsideGatehouse_Entry & WP07!):
    # local x in [-5.5, +5.5], y in [-5.0, +5.0], z_eave = 4.5 (28.5m), z_ridge = 9.5 (33.5m).
    gx, gy, gz = 35.0, -74.0, 24.0
    wt = 2.0  # exact 2.0m fortress wall thickness

    bm_gh = bmesh.new()

    # Flat gatehouse interior courtyard floor at exact Z=24.0m (local z=0.0) + south portal apron
    _add_box(bm_gh, -5.0, 5.5, -5.0, 5.0, -10.0, 0.0)
    _add_box(bm_gh, -2.5, 2.5, -6.5, -4.8, -10.0, 0.0)

    # South Wall (y in [-5.0, -3.0], exact 2.0m thick!) with REAL unobstructed pointed-arch portal
    # for SOCK_HillsideGatehouse_Entry: center (35, -79, 24) -> local x=0, y=-5, width=4.2m, height=5.5m (>=5.4m!)
    # Gabled stepped parapet rises from z=4.5 (28.5m) at x=+-5.5 to z=9.5 (33.5m) at center x=0!
    def south_gable_top(lx: float) -> float:
        return 5.0 + 8.2 * max(0.0, 1.0 - abs(lx-1.7) / (7.2 if lx<1.7 else 3.8))

    _add_arched_wall_y(
        bm_gh,
        x_min=-5.5,
        x_max=5.5,
        y0=-5.0,
        y1=-5.0 + wt,
        z_base=0.0,
        z_top=9.5,
        arch_cx=0.0,
        arch_w=4.20,
        z_spring=3.40,
        z_apex=5.60,
        half_segs=7,
        z_top_fn=south_gable_top,
    )
    # Deep foundation under solid south piers only (keeps portal threshold flush at 24.0m)
    _add_box(bm_gh, -5.5, -2.1, -5.0, -3.0, -10.0, 0.0)
    _add_box(bm_gh, 2.1, 5.5, -5.0, -3.0, -10.0, 0.0)

    # East Wall (x in [3.5, 5.5], exact 2.0m thick, solid up to eave z=4.5 -> 28.5m)
    _add_box(bm_gh, 5.5 - wt, 5.5, -3.0, 3.0, -10.0, 4.5)

    # West Wall (x in [-5.5, -3.5], exact 2.0m thick) with wide vaulted entry arch for WP06->WP07
    # WP06->WP07 crosses X=29.5 at Y=-75.47 (local y=-1.47, z=0.0).
    # Arch spans y in [-3.0, +2.0] (width 4.4m, spring 3.1m, apex 4.1m) cleanly inside eave z=4.5m!
    _add_arched_wall_x(
        bm_gh,
        x0=-5.5,
        x1=-5.5 + wt,
        y_min=-3.0,
        y_max=3.0,
        z_base=0.0,
        z_top=4.5,
        arch_cy=-0.7,
        arch_w=4.2,
        z_spring=3.1,
        z_apex=4.15,
        half_segs=6,
    )

    # North Wall (y in [3.0, 5.0], exact 2.0m thick) with gabled top & REAL tall north exit archway
    # for WP07->WP08 (crosses Y=-69.0 at X=33.41 -> local x=-1.59, Z=26.08 -> local z=2.08)!
    # Arch centered at local x=-1.6, width 4.6m (x=-3.9..+0.7), apex z=7.2 (Z=31.2m -> >5.0m headroom!).
    _add_arched_wall_y(
        bm_gh,
        x_min=-5.5,
        x_max=5.5,
        y0=5.0 - wt,
        y1=5.0,
        z_base=0.0,
        z_top=9.5,
        arch_cx=-1.5,
        arch_w=4.6,
        z_spring=5.0,
        z_apex=7.2,
        half_segs=6,
        z_top_fn=lambda lx: max(7.6, south_gable_top(lx)),
    )

    # Stepped parapet coping & merlons along east/west eaves & gable shoulders
    for mx in (-5.0, -3.2, 3.2, 5.0):
        zt = south_gable_top(mx)
        _add_box(bm_gh, mx - 0.5, mx + 0.5, -5.0, -4.2, zt, zt + 0.7)

    # Fortified stepped curtain link joining gatehouse east flank (X=40.5, Y=-74) to Drum Bastion (45,-62)
    _add_polyline_ribbon(
        bm_gh,
        [(4.8, 0.5, 8.5), (9.0, 9.0, 14.0)],
        w_left_fn=lambda s, L: 1.4,
        w_right_fn=lambda s, L: 1.4,
        depth_fn=lambda s, L: 20.0,
        step_len=2.5,
    )

    gh_obj = _finalize_bmesh(
        bm_gh, "STR_HillsideGatehouse", collection, location=(gx, gy, gz), mat=mats["stone_wall"]
    )
    objs.append(gh_obj)
    walkables.append(gh_obj)

    # Gatehouse pitched slate roof (two thick closed sloped slabs meeting at N-S ridge x=0, z=9.5 -> 33.5m,
    # leaving full open vaulted headroom inside for the ascending WP07->WP08 ramp!)
    bm_gh_roof = bmesh.new()
    # West roof slope: x from -5.6 (z=4.4) to 0.0 (z=9.5), y in [-4.8, 4.8], thickness 0.45m
    for side in (-1.0, 1.0):
        x_eave = side * 5.65
        x_ridge = 1.70
        z_eave = 4.95
        z_ridge = 13.08
        t = 0.42
        # Build closed 8-vert sloped slab prism
        pts_bot = [
            (x_eave, -4.85, z_eave),
            (x_ridge, -4.85, z_ridge),
            (x_ridge, 4.85, z_ridge),
            (x_eave, 4.85, z_eave),
        ]
        pts_top = [(px, py, pz + t) for px, py, pz in pts_bot]
        vb = [bm_gh_roof.verts.new(p) for p in pts_bot]
        vt = [bm_gh_roof.verts.new(p) for p in pts_top]
        if side < 0:
            bm_gh_roof.faces.new((vb[0], vb[3], vb[2], vb[1]))
            bm_gh_roof.faces.new((vt[0], vt[1], vt[2], vt[3]))
            for k in range(4):
                kn = (k + 1) % 4
                bm_gh_roof.faces.new((vb[k], vb[kn], vt[kn], vt[k]))
        else:
            bm_gh_roof.faces.new((vb[0], vb[1], vb[2], vb[3]))
            bm_gh_roof.faces.new((vt[0], vt[3], vt[2], vt[1]))
            for k in range(4):
                kn = (k + 1) % 4
                bm_gh_roof.faces.new((vb[kn], vb[k], vt[k], vt[kn]))

    gh_roof_obj = _finalize_bmesh(
        bm_gh_roof, "STR_HillsideGatehouse_Roof", collection, location=(gx, gy, gz), mat=mats["slate_roof"]
    )
    objs.append(gh_roof_obj)

    # --- 2. STR_HillsideDrumBastion (Primary Tall Machicolated Drum: (45,-62), r=6.4m, 24->55.5->57.5m) ---
    bx, by, bz = 42.6, -62.0, 24.0
    r_drum = 4.8
    bm_db = bmesh.new()
    # Battered lower cliff plinth (Z=12..26 -> local -12..+2)
    _add_cylinder(bm_db, 0.0, 0.0, -12.0, 2.0, r_bot=r_drum + 1.1, r_top=r_drum, segs=32)
    # Main cylindrical drum shaft (Z=26..53.2 -> local 2..29.2)
    _add_cylinder(bm_db, 0.0, 0.0, 2.0, 29.2, r_bot=r_drum, r_top=r_drum, segs=32)
    # Mid-height stringcourse bands
    for zb in (11.0, 20.5):
        _add_cylinder(bm_db, 0.0, 0.0, zb, zb + 0.42, r_bot=r_drum + 0.22, r_top=r_drum + 0.22, segs=32)
    # Deep corbeled machicolation crown (Z=53.2..55.5 -> local 29.2..31.5)
    _add_cylinder(bm_db, 0.0, 0.0, 29.2, 30.3, r_bot=r_drum, r_top=r_drum + 0.72, segs=32)
    _add_cylinder(bm_db, 0.0, 0.0, 30.3, 31.5, r_bot=r_drum + 0.72, r_top=r_drum + 0.72, segs=32)
    # Hollow parapet breastwork + 18 crenellated merlons (Z=55.5..57.5 -> local 31.5..33.5)
    _add_hollow_ring(bm_db, 0.0, 0.0, 31.5, 32.4, r_in=r_drum - 0.9, r_out=r_drum + 0.72, segs=32)
    n_merlons = 18
    r_m = r_drum - 0.05
    for i in range(n_merlons):
        a = 2.0 * math.pi * i / n_merlons
        ca, sa = math.cos(a), math.sin(a)
        p0 = (r_m * ca - 0.68 * sa, r_m * sa + 0.68 * ca, 33.5)
        p1 = (r_m * ca + 0.68 * sa, r_m * sa - 0.68 * ca, 33.5)
        _add_ribbon_solid(bm_db, p0, p1, lambda s: 0.48, lambda s: 0.48, lambda s: 1.15, n_steps=1)

    db_obj = _finalize_bmesh(
        bm_db, "STR_HillsideDrumBastion", collection, location=(bx, by, bz), mat=mats["stone_wall"]
    )
    objs.append(db_obj)

    # --- 3. STR_HillsideDrumBastionEast (Attached East Drum: (54,-58), r=4.8m, 30->58->60m) ---
    ex, ey, ez = 50.5, -59.0, 30.0
    r_east = 3.45
    bm_dbe = bmesh.new()
    # Battered base into cliff (Z=16..32 -> local -14..+2)
    _add_cylinder(bm_dbe, 0.0, 0.0, -14.0, 2.0, r_bot=r_east + 0.9, r_top=r_east, segs=28)
    # Main cylindrical drum (Z=32..56.0 -> local 2..26.0)
    _add_cylinder(bm_dbe, 0.0, 0.0, 2.0, 26.0, r_bot=r_east, r_top=r_east, segs=28)
    # Stringcourse rings framing south recessed gallery band
    for zb in (14.0, 21.5):
        _add_cylinder(bm_dbe, 0.0, 0.0, zb, zb + 0.38, r_bot=r_east + 0.20, r_top=r_east + 0.20, segs=28)
    # Corbeled parapet crown (Z=56.0..58.0 -> local 26.0..28.0)
    _add_cylinder(bm_dbe, 0.0, 0.0, 26.0, 27.0, r_bot=r_east, r_top=r_east + 0.58, segs=28)
    _add_cylinder(bm_dbe, 0.0, 0.0, 27.0, 28.0, r_bot=r_east + 0.58, r_top=r_east + 0.58, segs=28)
    # Hollow parapet + 14 merlons (Z=58.0..60.0 -> local 28.0..30.0)
    _add_hollow_ring(bm_dbe, 0.0, 0.0, 28.0, 28.9, r_in=r_east - 0.85, r_out=r_east + 0.58, segs=28)
    n_me = 14
    r_me = r_east - 0.10
    for i in range(n_me):
        a = 2.0 * math.pi * i / n_me
        ca, sa = math.cos(a), math.sin(a)
        p0 = (r_me * ca - 0.62 * sa, r_me * sa + 0.62 * ca, 30.0)
        p1 = (r_me * ca + 0.62 * sa, r_me * sa - 0.62 * ca, 30.0)
        _add_ribbon_solid(bm_dbe, p0, p1, lambda s: 0.44, lambda s: 0.44, lambda s: 1.15, n_steps=1)

    dbe_obj = _finalize_bmesh(
        bm_dbe, "STR_HillsideDrumBastionEast", collection, location=(ex, ey, ez), mat=mats["stone_wall"]
    )
    objs.append(dbe_obj)

    return objs, walkables


# ---------------------------------------------------------------------------
# Greybox Hillside Foliage Massing & Crag Rock Outcrops
# ---------------------------------------------------------------------------

def _min_dist_to_path_xy(x: float, y: float, wps_list: list[tuple[float, float, float]]) -> float:
    best = 1e9
    for i in range(len(wps_list) - 1):
        p0, p1 = wps_list[i], wps_list[i + 1]
        vx, vy = p1[0] - p0[0], p1[1] - p0[1]
        l2 = vx * vx + vy * vy
        if l2 < 1e-8:
            d = math.hypot(x - p0[0], y - p0[1])
        else:
            t = max(0.0, min(1.0, ((x - p0[0]) * vx + (y - p0[1]) * vy) / l2))
            d = math.hypot(x - (p0[0] + t * vx), y - (p0[1] + t * vy))
        if d < best:
            best = d
    return best


def _is_clear_for_prop(
    x: float,
    y: float,
    radius: float,
    wps_list: list[tuple[float, float, float]],
) -> bool:
    # 1. Strict clearance from entire 15-waypoint playable walkthrough path
    if _min_dist_to_path_xy(x, y, wps_list) < radius + 4.2:
        return False
    # 2. Keep Sunken Lawn interior & CAM_REF_BELOW foreground corridor clear
    if -26.0 - radius <= x <= 29.0 + radius and -200.0 <= y <= -120.0 + radius:
        return False
    # 3. Keep Grand Staircase & Left Lawn Steps clear
    if 12.0 - radius <= x <= 23.0 + radius and -126.0 - radius <= y <= -97.0 + radius:
        return False
    if -16.5 - radius <= x <= -9.5 + radius and -126.0 - radius <= y <= -118.0 + radius:
        return False
    # 4. Keep Retaining Arcade 4 blind arches (X=5..18, Y=-84) visible from CAM_REF_BELOW
    if 2.0 <= x <= 20.0 and -95.0 <= y <= -78.0:
        return False
    # 5. Keep Crag Watch Pavilion, Hillside Gatehouse + south portal, Drum Bastions, Upper Switchback Wall clear
    if math.hypot(x + 5.0, y + 72.0) < radius + 4.5:
        return False
    if 27.5 - radius <= x <= 42.5 + radius and -85.0 - radius <= y <= -67.5 + radius:
        return False
    if math.hypot(x - 45.0, y + 62.0) < radius + 7.5:
        return False
    if math.hypot(x - 54.0, y + 58.0) < radius + 6.0:
        return False
    if 17.0 - radius <= x <= 39.0 + radius and -57.0 - radius <= y <= -49.0 + radius:
        return False
    # 6. Keep Z01 & Z03 upper campus plateaus clear
    if -88.0 <= x <= 135.0 and -16.0 <= y <= 66.0:
        return False
    return True


def _add_faceted_blob(
    bm: bmesh.types.BMesh,
    cx: float,
    cy: float,
    cz: float,
    rx: float,
    ry: float,
    rz: float,
    seed: int,
    subdivisions: int = 2,
    roughness: float = 0.16,
) -> None:
    ret = bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=1.0)
    rng = np.random.default_rng(seed)
    for v in ret["verts"]:
        n = 1.0 + float(rng.uniform(-roughness, roughness))
        v.co.x = cx + v.co.x * rx * n
        v.co.y = cy + v.co.y * ry * n
        v.co.z = cz + v.co.z * rz * n


def _build_crag_outcrops_and_trees(
    spec: dict,
    terrain_collection: bpy.types.Collection,
    foliage_collection: bpy.types.Collection,
    mats: dict,
) -> list[bpy.types.Object]:
    """Create crag rock outcrops & greybox woodland framing reference/below.png & reference/above.png."""
    objs: list[bpy.types.Object] = []
    wps_list = [
        (float(wp["xyz"][0]), float(wp["xyz"][1]), float(wp["xyz"][2]))
        for wp in spec.get("playable_walkthrough_path", [])
    ]

    def sample_z(x: float, y: float) -> float:
        return float(_eval_main_terrain_z(np.array([[x]]), np.array([[y]]), spec)[0, 0])

    # 1. Sculpted Crag Rock Outcrops along steep south cliff faces
    outcrop_specs = [
        (-52.0, -48.0, 8.5, 6.0, 6.5),
        (-36.0, -44.0, 7.5, 5.2, 6.0),
        (-22.0, -40.0, 6.8, 4.8, 5.5),
        (-8.0, -44.0, 6.5, 4.8, 5.8),
        (12.0, -56.0, 5.8, 4.2, 5.2),
        (40.0, -88.0, 5.8, 4.2, 5.0),
        (52.0, -78.0, 6.5, 4.8, 5.8),
        (-66.0, -34.0, 8.5, 6.0, 7.0),
        (-78.0, -18.0, 8.0, 5.8, 6.8),
        (68.0, -38.0, 8.0, 5.5, 6.5),
        (86.0, -28.0, 8.5, 6.0, 6.8),
    ]
    # Fracture the two traced rock benches into interlocking rock masses.
    for section in spec["crag_sections"]:
        for i,(ox,sz) in enumerate(section["crest_xz"][1:-1]):
            outcrop_specs.append((ox,section["y"]-1.5*(i%3),3.8+i%3,2.8+i%2,3.0+.6*(i%3)))
    bm_rock = bmesh.new()
    for idx, (ox, oy, rx, ry, rz) in enumerate(outcrop_specs):
        if _min_dist_to_path_xy(ox, oy, wps_list) < max(rx, ry) + 3.5:
            continue
        if 27.0 <= ox <= 43.0 and -86.0 <= oy <= -67.0:
            continue
        oz = sample_z(ox, oy)
        _add_faceted_blob(bm_rock, ox, oy, oz - 0.4 * rz, rx, ry, rz, seed=100 + idx, subdivisions=2, roughness=0.22)
        _add_faceted_blob(
            bm_rock,
            ox + 0.42 * rx,
            oy - 0.25 * ry,
            oz - 0.55 * rz,
            rx * 0.65,
            ry * 0.65,
            rz * 0.72,
            seed=200 + idx,
            subdivisions=2,
            roughness=0.24,
        )
    outcrop_obj: bpy.types.Object | None = None
    if len(bm_rock.verts) > 0:
        outcrop_obj = _finalize_bmesh(bm_rock, "TER_CragOutcrops", terrain_collection, mat=mats["crag_rock"])
        objs.append(outcrop_obj)
    else:
        bm_rock.free()

    # Grounding helper: exact planting surface = max(TER_MainCliffCampus heightfield, TER_CragOutcrops top)
    outcrop_bvh = None
    if outcrop_obj is not None:
        from mathutils.bvhtree import BVHTree
        me_rock = outcrop_obj.data
        me_rock.calc_loop_triangles()
        r_verts = [v.co.copy() for v in me_rock.vertices]
        r_polys = [tuple(tri.vertices) for tri in me_rock.loop_triangles]
        if r_polys:
            outcrop_bvh = BVHTree.FromPolygons(r_verts, r_polys)

    def sample_planting_z(x: float, y: float) -> float:
        tz = sample_z(x, y)
        if outcrop_bvh is not None:
            loc, _, _, _ = outcrop_bvh.ray_cast(Vector((x, y, 200.0)), Vector((0.0, 0.0, -1.0)), 250.0)
            if loc is not None:
                tz = max(tz, float(loc.z))
        return tz

    def add_bounded_canopy(
        bm: bmesh.types.BMesh,
        cx: float,
        cy: float,
        cz: float,
        rx: float,
        ry: float,
        rz: float,
        seed: int,
        mat_idx: int = 0,
    ) -> None:
        """Closed manifold organic tree crown strictly bounded within (rx, ry, rz)."""
        before = len(bm.faces)
        ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        rng_c = np.random.default_rng(seed)
        for v in ret["verts"]:
            # Mild organic undulation strictly <= 1.0 so bounding envelope matches target pixels
            n = 0.93 + 0.07 * float(rng_c.uniform(0.0, 1.0))
            v.co.x = cx + v.co.x * rx * n
            v.co.y = cy + v.co.y * ry * n
            v.co.z = cz + v.co.z * rz * n
        # Two subordinate shoulder lobes strictly tucked within the main ellipsoid
        for sub in range(2):
            ang = float(rng_c.uniform(0.0, math.tau))
            dx = rx * 0.28 * math.cos(ang)
            dy = ry * 0.28 * math.sin(ang)
            dz = rz * (-0.18 + 0.30 * sub)
            srx = rx * 0.66
            sry = ry * 0.66
            srz = rz * 0.62
            ret_s = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
            for v in ret_s["verts"]:
                n = 0.92 + 0.08 * float(rng_c.uniform(0.0, 1.0))
                v.co.x = cx + dx + v.co.x * srx * n
                v.co.y = cy + dy + v.co.y * sry * n
                v.co.z = cz + dz + v.co.z * srz * n
        if mat_idx != 0:
            bm.faces.ensure_lookup_table()
            for f in bm.faces[before:]:
                f.material_index = mat_idx

    # 2. Distinguishable trees matched to reference/below.png (specs/phase1/below_trees.json)
    # Format: (tree_id, x, y, rx, rz, crown_bot_rel_z, trunk_r, is_autumn, crown_dx)
    # Every tree is grounded directly on sample_planting_z(x, y) and strictly clear of walkthrough waypoints.
    below_tree_specs: list[tuple[str, float, float, float, float, float, float, bool, float]] = [
        # Left meadow & foreground park (T01..T06)
        ("T01", -51.23, -112.00, 4.35, 6.95, 1.40, 0.32, False, -0.45),
        ("T02", -44.57, -112.00, 4.25, 6.75, 0.60, 0.32, False, -0.25),
        ("T03", -47.65, -107.00, 2.75, 2.55, 12.60, 0.22, True, 0.0),
        ("T04", -35.37, -110.21, 5.30, 6.60, 1.65, 0.44, True, 0.0),
        ("T05", -21.84, -114.56, 3.65, 1.75, 1.23, 0.22, False, 0.0),
        ("T06", -15.11, -113.56, 2.85, 4.15, 0.30, 0.24, True, 0.0),
        # Center lower hillside between Left Steps & Grand Staircase (T07..T12)
        ("T07", -5.46, -115.09, 5.20, 4.15, 2.44, 0.44, False, 0.0),
        ("T08", 0.08, -114.22, 2.05, 2.15, 0.30, 0.18, False, 0.0),
        ("T09", -2.15, -91.00, 3.60, 2.65, 0.30, 0.30, False, 0.0),
        ("T10", 9.60, -115.53, 5.35, 5.00, 0.88, 0.40, False, -0.25),
        ("T11", 10.65, -98.00, 2.95, 3.45, 3.76, 0.26, True, 0.0),
        ("T12", 18.22, -86.50, 3.75, 2.15, 0.30, 0.30, False, 0.0),
        # Right foreground lawn margin (T13..T15)
        ("T13", 32.67, -118.40, 2.70, 3.25, 1.99, 0.22, True, 0.22),
        ("T14", 35.07, -118.17, 2.95, 4.00, 2.34, 0.22, True, 0.50),
        ("T15", 42.55, -128.37, 7.10, 10.40, 1.71, 0.92, True, 0.0),
        # Upper & mid cliff distinguishable trees (T16..T24)
        ("T16", -60.82, -36.00, 4.15, 5.05, 0.30, 0.34, False, 0.0),
        ("T17", -50.54, -39.20, 3.95, 3.20, 0.30, 0.32, False, 0.0),
        ("T18", -13.65, -36.20, 4.10, 3.95, 0.30, 0.34, False, 0.0),
        ("T19", -1.95, -75.00, 1.95, 1.95, 5.20, 0.18, False, -0.65),
        ("T20", 2.73, -62.40, 4.05, 6.90, 0.30, 0.34, False, 0.0),
        ("T21", 11.80, -20.00, 4.55, 7.20, 7.10, 0.38, False, 0.0),
        ("T22", 16.58, -47.00, 3.10, 5.45, 2.17, 0.26, True, 0.0),
        ("T23", 37.30, -8.50, 4.35, 5.25, 12.10, 0.36, False, -1.25),
        ("T24", 36.25, -50.00, 2.60, 3.55, 7.72, 0.22, False, 0.0),
    ]

    for idx, (tid, tx, ty, rx, rz, cbot, trunk_r, is_autumn, crown_dx) in enumerate(below_tree_specs):
        tz = sample_planting_z(tx, ty)
        # Trunk rooted 1.8m below planting surface up into lower crown
        trunk_top_z = tz + cbot + min(rz * 0.45, 2.5)
        bm_tr = bmesh.new()
        _add_cylinder(
            bm_tr, tx, ty, tz - 1.8, trunk_top_z,
            r_bot=trunk_r * 1.25, r_top=trunk_r * 0.72, segs=10,
        )
        objs.append(
            _finalize_bmesh(bm_tr, f"FOL_Tree_{tid}_Trunk", foliage_collection, mat=mats["tree_trunk"])
        )

        bm_cn = bmesh.new()
        cz = tz + cbot + rz
        if tid == "T15":
            # Massive right-edge tree: lower green boughs (mat 0) + sunlit russet upper crown (mat 1)
            add_bounded_canopy(bm_cn, tx - 0.6, ty, tz + cbot + rz * 0.48, rx * 0.96, rx * 0.88, rz * 0.50, seed=1501, mat_idx=0)
            add_bounded_canopy(bm_cn, tx, ty, tz + cbot + rz * 1.38, rx * 0.90, rx * 0.86, rz * 0.64, seed=1502, mat_idx=1)
            cn_obj = _finalize_bmesh(bm_cn, f"FOL_Tree_{tid}", foliage_collection, mat=mats["tree_canopy"])
            cn_obj.data.materials.append(mats["tree_canopy_autumn"])
            objs.append(cn_obj)
        else:
            add_bounded_canopy(bm_cn, tx + crown_dx, ty, cz, rx, rx * 0.92, rz, seed=1100 + idx * 17)
            mat_cn = mats["tree_canopy_autumn"] if is_autumn else mats["tree_canopy"]
            objs.append(_finalize_bmesh(bm_cn, f"FOL_Tree_{tid}", foliage_collection, mat=mat_cn))

    # 3. Inseparable wooded clusters (C01..C05) matching visible skyline contours & gap clearances
    # without assigning an unsupported exact tree count.
    # Format per lobe: (x, y, rx, rz, crown_bot_rel_z, add_trunk)
    cluster_lobes: dict[str, list[tuple[float, float, float, float, float, bool]]] = {
        "C01": [
            # Far-left frame edge behind T01 (roots hidden; foliage extends low behind T01)
            (-63.40, -110.00, 3.20, 14.10, 0.80, False),
            (-59.20, -106.00, 3.40, 11.40, 0.80, False),
            (-56.46, -104.00, 3.60, 12.60, 0.80, False),
            (-53.20, -105.00, 3.30, 8.90, 0.80, False),
        ],
        "C02": [
            (-52.60, -104.20, 4.40, 10.60, 0.80, False),
            (-49.02, -100.00, 4.80, 12.80, 0.80, False),
            (-45.37, -98.00, 5.20, 13.00, 0.80, False),
            (-40.42, -96.00, 5.20, 11.40, 0.80, False),
            (-36.49, -95.00, 4.60, 8.70, 0.40, True),
            (-32.38, -94.00, 5.10, 5.95, 0.40, True),
            (-26.76, -92.00, 5.80, 4.95, 0.40, True),
            (-20.97, -92.00, 5.30, 5.55, 0.40, True),
            (-15.97, -91.00, 5.10, 3.70, 0.40, True),
            (-9.74, -90.00, 4.60, 2.65, 0.40, True),
            (-6.91, -90.00, 3.20, 2.65, 0.40, True),
        ],
        "C03": [
            (-40.60, -46.00, 4.20, 7.80, 5.06, True),
            (-35.05, -43.00, 4.30, 7.20, 4.85, True),
            (-29.78, -41.00, 4.20, 6.05, 4.07, True),
            (-24.93, -39.00, 4.90, 6.20, 3.42, True),
            (-21.30, -37.50, 3.30, 4.00, 0.40, True),
            (-18.20, -37.50, 2.10, 1.50, 0.30, False),
        ],
        "C04": [
            # Strictly clear of WP08 (28,-52) -> WP09 (4,-24) corridor & below Switchback Wall!
            (20.22, -24.00, 3.30, 5.95, 8.10, True),
            (23.28, -24.00, 3.40, 8.95, 5.50, True),
            (22.60, -56.00, 3.40, 4.90, 0.40, True),
            (26.20, -58.00, 3.30, 3.55, 0.40, True),
            (27.80, -61.50, 3.90, 2.60, 0.40, True),
        ],
        "C05": [
            # Lower east bank (strictly east of Grand Staircase & strictly below bare cliff G05!)
            (23.10, -110.00, 2.90, 3.50, 0.40, True),
            (26.60, -108.00, 3.90, 2.15, 0.40, True),
            (30.40, -106.00, 3.60, 2.35, 0.40, True),
            # Mid-east slope climbing east of Gatehouse & Drum Bastions (clear of G05 bare rock!)
            (40.10, -94.00, 3.10, 4.20, 0.40, True),
            (43.20, -86.00, 3.90, 5.15, 0.40, True),
            (47.80, -76.00, 5.50, 7.75, 0.40, True),
            # Upper-east cliff shoulder seated on receding eastern hillside (clear of stepped gallery)
            (95.50, -2.50, 6.80, 4.95, 0.40, True),
            (102.00, 23.00, 7.80, 6.15, 0.40, True),
            (109.50, 9.50, 8.60, 8.20, 0.40, True),
            (101.00, 0.50, 7.80, 8.90, 0.40, True),
            (107.00, 1.50, 6.20, 8.70, 0.40, True),
            # Mid-foreground dense eastern forest wall filling behind T13, T14, T15
            (45.44, -95.00, 6.50, 10.60, 0.40, True),
            (49.20, -100.00, 6.80, 13.80, 3.18, True),
            # Foreground right-edge tall canopy framing right edge of East Spire Tower (x=1600..1682)
            (49.70, -116.00, 4.10, 11.40, 13.60, False),
            (51.10, -120.00, 5.80, 13.80, 14.30, False),
            (53.00, -122.00, 6.40, 13.40, 13.60, False),
        ],
    }

    for c_idx, (cid, lobes) in enumerate(cluster_lobes.items()):
        bm_cl = bmesh.new()
        bm_ct = bmesh.new()
        for l_idx, (lx, ly, lrx, lrz, lcbot, add_trunk) in enumerate(lobes):
            if _min_dist_to_path_xy(lx, ly, wps_list) < 4.5:
                continue
            ltz = sample_planting_z(lx, ly)
            if add_trunk:
                tr = max(0.28, min(0.75, lrx * 0.08))
                _add_cylinder(
                    bm_ct, lx, ly, ltz - 2.0, ltz + lcbot + min(lrz * 0.4, 2.5),
                    r_bot=tr * 1.2, r_top=tr * 0.7, segs=8,
                )
            add_bounded_canopy(
                bm_cl, lx, ly, ltz + lcbot + lrz, lrx, lrx * 0.92, lrz,
                seed=3000 + c_idx * 100 + l_idx * 29,
            )
        if len(bm_cl.verts) > 0:
            objs.append(_finalize_bmesh(bm_cl, f"FOL_Cluster_{cid}", foliage_collection, mat=mats["tree_canopy"]))
        else:
            bm_cl.free()
        if len(bm_ct.verts) > 0:
            objs.append(_finalize_bmesh(bm_ct, f"FOL_Cluster_{cid}_Trunks", foliage_collection, mat=mats["tree_trunk"]))
        else:
            bm_ct.free()

    # 4. Northern hillside woodland backdrop behind Z01/Z03 (outside CAM_REF_BELOW, preserves Z01 context)
    north_backdrop: list[tuple[float, float, float, float]] = [
        (-98.0, 26.0, 6.8, 16.5),
        (-98.0, 46.0, 7.0, 17.0),
        (-86.0, 68.0, 6.8, 16.5),
        (-66.0, 74.0, 6.8, 16.5),
        (-38.0, 72.0, 6.5, 16.0),
        (-16.0, 68.0, 6.5, 16.0),
        (8.0, 64.0, 6.5, 16.0),
        (34.0, 62.0, 6.8, 16.5),
        (64.0, 58.0, 7.0, 17.0),
        (144.0, 24.0, 7.2, 18.0),
    ]
    bm_nb_tr = bmesh.new()
    bm_nb_cn = bmesh.new()
    for idx, (nx, ny, cr, th) in enumerate(north_backdrop):
        if -67 < nx < -26 and 41 < ny < 90:
            continue
        nz = sample_z(nx, ny)
        trunk_h = th * 0.42
        trunk_r = max(0.28, cr * 0.11)
        _add_cylinder(bm_nb_tr, nx, ny, nz - 1.5, nz + trunk_h, r_bot=trunk_r * 1.25, r_top=trunk_r * 0.7, segs=8)
        add_bounded_canopy(bm_nb_cn, nx, ny, nz + trunk_h * 0.85 + cr * 0.78, cr, cr * 0.96, cr * 0.92, seed=5000 + idx * 11)
    if len(bm_nb_cn.verts) > 0:
        objs.append(_finalize_bmesh(bm_nb_tr, "FOL_Backdrop_North_Trunks", foliage_collection, mat=mats["tree_trunk"]))
        objs.append(_finalize_bmesh(bm_nb_cn, "FOL_Backdrop_North", foliage_collection, mat=mats["tree_canopy"]))
    else:
        bm_nb_tr.free()
        bm_nb_cn.free()

    # 5. Formal Gardens rear canopy band & two tall accent trees (masking relocated NW wing base)
    garden_trees = []
    for z_spec in spec.get("zones", []):
        for s_spec in z_spec.get("structures", []):
            if s_spec.get("id") == "STR_FormalGardens":
                garden_trees = s_spec.get("architectural_features", {}).get("garden_trees", [])
    if garden_trees:
        bm_gt_tr = bmesh.new()
        bm_gt_cn = bmesh.new()
        for g_idx, gt in enumerate(garden_trees):
            gx, gy = float(gt["xy"][0]), float(gt["xy"][1])
            gz = float(gt["base_z"])
            lobes = gt.get("lobes")
            if lobes:
                cbot = float(gt.get("cbot", 1.8))
                tr = float(gt.get("trunk_r", 0.30))
                _add_cylinder(bm_gt_tr, gx, gy, gz - 1.5, gz + cbot + 1.5, r_bot=tr * 1.25, r_top=tr * 0.72, segs=8)
                for l_idx, lb in enumerate(lobes):
                    dx, dy, cz, rx, ry, rz = [float(v) for v in lb]
                    add_bounded_canopy(
                        bm_gt_cn, gx + dx, gy + dy, gz + cz, rx, ry, rz,
                        seed=7100 + g_idx * 97 + l_idx * 19,
                    )
            else:
                rx, rz = float(gt["rx"]), float(gt["rz"])
                cbot = float(gt["cbot"])
                tr = max(0.24, min(0.45, rx * 0.09))
                _add_cylinder(bm_gt_tr, gx, gy, gz - 1.5, gz + cbot + 1.2, r_bot=tr * 1.2, r_top=tr * 0.72, segs=8)
                add_bounded_canopy(bm_gt_cn, gx, gy, gz + cbot + rz * 0.85, rx, rx * 0.94, rz, seed=7100 + g_idx * 37)
        objs.append(_finalize_bmesh(bm_gt_tr, "FOL_Garden_Canopy_Trunks", foliage_collection, mat=mats["tree_trunk"]))
        objs.append(_finalize_bmesh(bm_gt_cn, "FOL_Garden_Canopy", foliage_collection, mat=mats["tree_canopy"]))

    return objs


# ---------------------------------------------------------------------------
# Public Entry Point (Contract imported by src/greybox/build_greybox.py)
# ---------------------------------------------------------------------------

def build_terrain_and_ascent(spec: dict, parent_collection) -> dict:
    """Create Masterplan v2 terrain, Z02 structures, human scale figures, and playable surfaces.

    Returns metadata dict with keys:
      'objects', 'walkable_surfaces', 'stair_specs', 'human_figures'.
    """
    mats = _build_greybox_materials()

    col_terrain = _get_or_create_collection("Terrain", parent_collection)
    col_z02 = _get_or_create_collection("Z02_SunkenLawn_CragAscent", parent_collection)
    col_scale = _get_or_create_collection("Scale_References", parent_collection)
    col_foliage = _get_or_create_collection("Foliage_Greybox", parent_collection)

    all_objects: list[bpy.types.Object] = []
    walkable_surfaces: list[bpy.types.Object] = []
    stair_specs: dict[str, dict] = {}
    human_figures: list[bpy.types.Object] = []

    # 1. Multi-tier cliff terrain (T0..T5, zero T6/night) + rear crossing bank + distant valley
    main_terrain = _build_main_terrain(spec, col_terrain, mats)
    rear_bank = _build_rear_crossing_bank(col_terrain, mats)
    distant_valley = _build_distant_valley(col_terrain, mats)
    all_objects.extend([main_terrain, rear_bank, distant_valley])
    walkable_surfaces.extend([main_terrain, rear_bank])

    # 2. Sunken Lawn court, walls, hedges, STR_SunkenLawnLeftSteps & 24 robed figures
    lawn_objs, lawn_walk, ls_spec, figs = _build_sunken_lawn_complex(col_z02, col_scale, mats)
    all_objects.extend(lawn_objs)
    walkable_surfaces.extend(lawn_walk)
    stair_specs["STR_SunkenLawnLeftSteps"] = ls_spec
    human_figures.extend(figs)

    # 3. STR_GrandStaircase (6.0m W, 60 risers @ 0.1867m / 0.32m, 2 landings of 2.72m)
    structures = {s["id"]: s for zone in spec["zones"] for s in zone["structures"]}
    gs_obj, gs_objs, gs_spec = _build_grand_staircase(structures["STR_GrandStaircase"], col_z02, mats)
    all_objects.extend(gs_objs)
    walkable_surfaces.append(gs_obj)
    stair_specs["STR_GrandStaircase"] = gs_spec

    # 4. STR_RetainingArcade (4 blind arches), STR_UpperCragSwitchbackWall & climb ramps WP03->WP10
    arc_objs, arc_walk = _build_retaining_arcade_and_ramps(spec, col_z02, mats)
    all_objects.extend(arc_objs)
    walkable_surfaces.extend(arc_walk)

    # 5. STR_CragWatchPavilion at (-5.0, -72.0, 24.0)
    pav_objs, pav_walk = _build_crag_watch_pavilion(col_z02, mats)
    all_objects.extend(pav_objs)
    walkable_surfaces.extend(pav_walk)

    # 6. STR_HillsideGatehouse (2m walls, 4.2x5.4m pointed arch) & Stepped Double Drum Bastion
    gh_objs, gh_walk = _build_hillside_gatehouse_and_bastions(col_z02, mats)
    all_objects.extend(gh_objs)
    walkable_surfaces.extend(gh_walk)

    # 7. Greybox tree massing clusters & crag rock outcrops
    prop_objs = _build_crag_outcrops_and_trees(spec, col_terrain, col_foliage, mats)
    all_objects.extend(prop_objs)

    return {
        "objects": all_objects,
        "walkable_surfaces": walkable_surfaces,
        "stair_specs": stair_specs,
        "human_figures": human_figures,
    }
