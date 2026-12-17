"""Shared coordinates, datums and Camera-A-frame architectural builders for Pass 4.

Reuses Pass 3's ShellBuilder and material roles so every generated solid is closed,
manifold and outward-wound, while adding Camera-A (S, D, Z) architectural primitives
(crow-stepped gables, pointed Gothic arch spandrels, gabled roof dormers, hipped roofs
and chimneys) for the left approach and middle roof assemblies.
"""

import math
import numpy as np

from ..mass import A, ANGLE as VIEW_ANGLE, FRAME, ROOT, VIEWS, hit, rect, sd, xy
from ..pass3.common import (
    DATUMS as P3_DATUMS,
    GALLERY_ANGLE,
    MAT_CRAG,
    MAT_DARK,
    MAT_PAVING,
    MAT_RETAINING,
    MAT_ROCK,
    MAT_SLATE,
    MAT_TRIM,
    MAT_WALL,
    N_VEC,
    U_VEC,
    ShellBuilder,
    point,
    poly_ring,
    rect_ring,
    un,
)

DEST = ROOT / "build/study/pass4"
PUBLIC = ROOT / "renders/rear/pass4"

# Shared Pass 4 architectural datums (Camera A plan S, D and world Z in metres).
# Every landmark target is anchored to independent native winter picks in specs/rear/winter.json.
P4_DATUMS = {
    "terrace_z": 64.00,
    "foundation_z": 52.00,  # Deep bedrock embedment (zero air gaps across sloped rock)
    # Left approach (road + WestCone + InnerCone + EastWingReturn + LeftLantern + LeftGable + LeftShoulder)
    "west_cone_d": 228.50,  # Tip (1150, 910) -> S=-92.76, Z=96.31 (clears road, joins EastWing)
    "inner_cone_d": 226.00,  # Tip (1239, 910) -> S=-87.72, Z=96.33 (below.png v=192.4 -> 0 sky loss)
    "left_lantern_d": 204.50,  # Tip (1346, 595) -> S=-74.31, Z=109.06 (pinned for 0 below.png sky loss)
    "left_gable_s0": -80.20,
    "left_gable_s1": -66.80,
    "left_gable_d0": 215.50,
    "left_gable_d1": 235.50,
    "left_gable_eave": 87.30,
    "left_gable_ridge": 92.65,
    "left_shoulder_s0": -67.60,
    "left_shoulder_s1": -56.60,
    "left_shoulder_d0": 212.50,
    "left_shoulder_d1": 225.50,
    "left_shoulder_eave": 82.00,
    "left_shoulder_ridge": 84.80,
    # Middle roofs (7-bay Middle + BackRoof + Step + Cross + MiddleSpire + EndGable + RightLink)
    "middle_bay_pitch": 3.40,  # Measured from 8 winter piers [1920..2453] at D=221.0 -> 3.405 m
    "middle_pier0_s": -56.25,  # 7 bays spanning S=-56.25..-32.45
    "middle_s0": -57.20,
    "middle_s1": -31.50,
    "middle_d0": 221.00,
    "middle_d1": 232.00,
    "middle_sill_z": 76.10,
    "middle_eave_z": 82.05,  # Matches winter (2190, 1232)
    "middle_parapet_z": 83.40,  # Matches winter snow/parapet lip (2190, 1202)
    "middle_ridge_z": 89.90,  # Matches winter ridge (1950, 1053)-(2480, 1052)
    "back_roof_s0": -65.50,
    "back_roof_s1": -44.20,
    "back_roof_d0": 236.00,  # Preserves 4.0 m alley behind Middle & 19 m clear to Tall Tower
    "back_roof_d1": 245.50,
    "back_roof_eave_z": 93.80,
    "back_roof_ridge_z": 99.65,  # Matches winter v=838
    "step_s0": -28.00,
    "step_s1": -14.00,
    "step_d0": 234.50,
    "step_d1": 243.50,
    "step_eave_z": 93.80,
    "step_ridge_z": 99.55,  # Matches winter v=840
    "cross_s0": -22.60,
    "cross_s1": -11.40,
    "cross_d0": 222.50,
    "cross_d1": 235.00,  # Seats cleanly into Step front face
    "cross_eave_z": 80.50,
    "cross_ridge_z": 87.00,  # Apex (2805, 1120)
    "middle_spire_d": 240.00,  # Tip (3087, 566) -> S=-4.33, Z=112.46
    "end_gable_s0": -1.20,
    "end_gable_s1": 8.80,
    "end_gable_d0": 224.50,
    "end_gable_d1": 236.00,
    "end_gable_eave_z": 86.80,
    "end_gable_ridge_z": 95.65,  # Matches winter cross-gable apex near (3265, 925)
    "right_link_s0": -2.50,
    "right_link_s1": 15.20,  # Connects cleanly into P3_HighCone (S=16.61, D=233.36)
    "right_link_d0": 230.50,
    "right_link_d1": 239.50,
    "right_link_eave_z": 91.50,
    "right_link_ridge_z": 97.30,
}


def sd_corners(s0, s1, d0, d1):
    """Counter-clockwise 2D world XY corners for an axis-aligned rectangle in Camera A (S, D)."""
    # Check handedness: FRAME[0] is +S (right), FRAME[1] is +D (away/inward).
    # In XY plan: det([S_vec, D_vec]) = +1 (since S is rotated +90 deg from -D, wait: check sign).
    # ShellBuilder.solid auto-fixes winding via signed volume, so order is always safe.
    return np.array(
        [
            xy(s0, d0),
            xy(s1, d0),
            xy(s1, d1),
            xy(s0, d1),
        ],
        dtype=float,
    )


def sd_box(b, name, s0, s1, d0, d1, z0, z1, mat=MAT_WALL, group="General"):
    """Axis-aligned closed solid box in Camera A (S, D, Z) coordinates."""
    assert s1 > s0 and d1 > d0 and z1 > z0, (name, s0, s1, d0, d1, z0, z1)
    p = sd_corners(s0, s1, d0, d1)
    cx, cy = xy((s0 + s1) / 2.0, (d0 + d1) / 2.0)
    return b.loft(
        name,
        [(a, c, z0) for a, c in p],
        [(a, c, z1) for a, c in p],
        mat=mat,
        group=group,
        meta=dict(
            centre=[float(cx), float(cy)],
            s_span=[s0, s1],
            d_span=[d0, d1],
            z_span=[z0, z1],
            width=s1 - s0,
            depth=d1 - d0,
            yaw=VIEW_ANGLE,
        ),
    )


def sd_gable(b, name, s0, s1, d0, d1, eave, ridge, cross=False, mat=MAT_SLATE, group="General"):
    """Closed gable roof prism in Camera A (S, D) frame.

    cross=False: ridge runs along S (between s0 and s1) at mid-D.
    cross=True:  ridge runs along D (between d0 and d1) at mid-S (gable faces Camera A).
    """
    assert s1 > s0 and d1 > d0 and ridge > eave, (name, s0, s1, d0, d1, eave, ridge)
    cx, cy = xy((s0 + s1) / 2.0, (d0 + d1) / 2.0)
    if not cross:
        return b.gable(name, float(cx), float(cy), s1 - s0, d1 - d0, eave, ridge, VIEW_ANGLE, mat=mat, group=group)
    return b.gable(name, float(cx), float(cy), d1 - d0, s1 - s0, eave, ridge, VIEW_ANGLE + 90.0, mat=mat, group=group)


def sd_hip_roof(
    b,
    name,
    s0,
    s1,
    d0,
    d1,
    eave,
    ridge,
    inset_s=None,
    inset_d=None,
    mat=MAT_SLATE,
    group="General",
):
    """Closed hipped roof in Camera A (S, D) frame."""
    cx, cy = xy((s0 + s1) / 2.0, (d0 + d1) / 2.0)
    return b.hip_roof(
        name,
        float(cx),
        float(cy),
        s1 - s0,
        d1 - d0,
        eave,
        ridge,
        inset_u=inset_s,
        inset_n=inset_d,
        angle=VIEW_ANGLE,
        mat=mat,
        group=group,
    )


def sd_crow_stepped_gable(
    b,
    prefix,
    s0,
    s1,
    d0,
    d1,
    z_eave,
    z_ridge,
    steps=6,
    cross=False,
    parapet_extra=0.45,
    finial_h=0.65,
    mat=MAT_WALL,
    trim_mat=MAT_TRIM,
    group="General",
):
    """Build a Gothic crow-stepped stone gable wall with stone coping caps.

    cross=False: gable wall lies in a constant-S plane (thin along S: s0..s1, wide along D: d0..d1).
    cross=True:  gable wall lies in a constant-D plane facing Camera A (wide along S: s0..s1, thin along D: d0..d1).
    """
    span = (s1 - s0) if cross else (d1 - d0)
    mid = (s0 + s1) / 2.0 if cross else (d0 + d1) / 2.0
    rise = (z_ridge + parapet_extra) - z_eave
    assert steps >= 2 and rise > 0.2 and span > 1.0

    # Build concentric horizontal step tiers climbing cleanly from z_eave to z_ridge + parapet_extra
    for k in range(steps):
        frac0 = k / steps
        frac1 = (k + 1) / steps
        za = z_eave + frac0 * rise
        zb = z_eave + frac1 * rise
        half_w = (span / 2.0) * (1.0 - frac0 * 0.88)
        if cross:
            sd_box(b, f"{prefix}_Step{k}", mid - half_w, mid + half_w, d0, d1, za, zb, mat=mat, group=group)
            # Coping stone overhanging slightly on each exposed step shoulder
            sd_box(
                b,
                f"{prefix}_Cap{k}",
                mid - half_w - 0.06,
                mid + half_w + 0.06,
                d0 - 0.06,
                d1 + 0.06,
                zb - 0.02,
                zb + 0.14,
                mat=trim_mat,
                group=group,
            )
        else:
            sd_box(b, f"{prefix}_Step{k}", s0, s1, mid - half_w, mid + half_w, za, zb, mat=mat, group=group)
            sd_box(
                b,
                f"{prefix}_Cap{k}",
                s0 - 0.06,
                s1 + 0.06,
                mid - half_w - 0.06,
                mid + half_w + 0.06,
                zb - 0.02,
                zb + 0.14,
                mat=trim_mat,
                group=group,
            )

    # Crown apex block / small finial pier
    if finial_h > 0.05:
        apex_w = max(0.32, span * 0.07)
        zt0 = z_ridge + parapet_extra + 0.12
        zt1 = zt0 + finial_h
        if cross:
            sd_box(b, f"{prefix}_Finial", mid - apex_w, mid + apex_w, d0 - 0.04, d1 + 0.04, zt0, zt1, mat=trim_mat, group=group)
        else:
            sd_box(b, f"{prefix}_Finial", s0 - 0.04, s1 + 0.04, mid - apex_w, mid + apex_w, zt0, zt1, mat=trim_mat, group=group)


def sd_pointed_arch_spandrel(
    b,
    name,
    s0,
    s1,
    d0,
    d1,
    z_spring,
    z_head,
    z_top,
    open_width,
    segs=5,
    along_d=False,
    mat=MAT_WALL,
    group="General",
):
    """Closed Gothic pointed arch spandrel in Camera A (S, D) coordinates.

    along_d=False: opening spans along S (s0..s1) with wall thickness d0..d1 (facing Camera A).
    along_d=True:  opening spans along D (d0..d1) with wall thickness s0..s1 (side return face).
    """
    a0, a1 = (d0, d1) if along_d else (s0, s1)
    t0, t1 = (s0, s1) if along_d else (d0, d1)
    am = (a0 + a1) / 2.0
    half_w = min(open_width / 2.0, (a1 - a0) / 2.0 - 0.06)
    rise = z_head - z_spring
    assert rise > 0.05 and z_top > z_head + 0.03, (name, z_spring, z_head, z_top)

    ts = np.linspace(0.0, 1.0, segs + 1)
    left_curve = [
        (am - half_w * math.cos(t * math.pi / 2.0) ** 1.15, z_spring + rise * math.sin(t * math.pi / 2.0))
        for t in ts
    ]
    right_curve = [
        (am + half_w * math.cos(t * math.pi / 2.0) ** 1.15, z_spring + rise * math.sin(t * math.pi / 2.0))
        for t in ts
    ]

    def clean(poly):
        out = [poly[0]]
        for pt in poly[1:]:
            if math.hypot(pt[0] - out[-1][0], pt[1] - out[-1][1]) > 1e-4:
                out.append(pt)
        return out

    poly_l = clean([(a0, z_spring)] + left_curve + [(am, z_top), (a0, z_top)])
    poly_r = clean([(am, z_top)] + list(reversed(right_curve)) + [(a1, z_spring), (a1, z_top)])

    def extrude(part_name, poly):
        if along_d:
            r0 = [(*xy(t0, a), z) for a, z in poly]
            r1 = [(*xy(t1, a), z) for a, z in poly]
        else:
            r0 = [(*xy(a, t0), z) for a, z in poly]
            r1 = [(*xy(a, t1), z) for a, z in poly]
        b.loft(part_name, r0, r1, mat=mat, group=group)

    extrude(name + "_L", poly_l)
    extrude(name + "_R", poly_r)


def sd_dormer(
    b,
    prefix,
    sc,
    d_front,
    d_back,
    width,
    z_base,
    z_eave,
    z_peak,
    mat=MAT_WALL,
    slate_mat=MAT_SLATE,
    group="General",
):
    """Steep gabled Gothic stone dormer projecting from a main roof slope toward Camera A."""
    hw = width / 2.0
    # Dormer cheeks and recessed dark window
    sd_box(b, f"{prefix}_Body", sc - hw, sc + hw, d_front + 0.35, d_back, z_base, z_eave, mat=mat, group=group)
    sd_box(b, f"{prefix}_PierL", sc - hw, sc - hw + 0.42, d_front, d_front + 0.45, z_base, z_eave, mat=mat, group=group)
    sd_box(b, f"{prefix}_PierR", sc + hw - 0.42, sc + hw, d_front, d_front + 0.45, z_base, z_eave, mat=mat, group=group)
    sd_box(b, f"{prefix}_Sill", sc - hw - 0.08, sc + hw + 0.08, d_front - 0.08, d_front + 0.45, z_base, z_base + 0.24, mat=MAT_TRIM, group=group)
    sd_box(b, f"{prefix}_Glass", sc - hw + 0.40, sc + hw - 0.40, d_front + 0.22, d_front + 0.40, z_base + 0.22, z_eave - 0.15, mat=MAT_DARK, group=group)
    # Gable pediment + pitched slate roof running back into the main roof slope
    sd_gable(b, f"{prefix}_GableFront", sc - hw - 0.08, sc + hw + 0.08, d_front - 0.06, d_front + 0.34, z_eave, z_peak, cross=True, mat=MAT_TRIM, group=group)
    sd_gable(b, f"{prefix}_Roof", sc - hw - 0.12, sc + hw + 0.12, d_front + 0.20, d_back, z_eave - 0.06, z_peak - 0.12, cross=True, mat=slate_mat, group=group)


def sd_chimney(b, prefix, sc, dc, ws, wd, z0, z1, group="General"):
    """Stepped stone chimney stack with overhanging drip cap."""
    sd_box(b, f"{prefix}_Shaft", sc - ws / 2.0, sc + ws / 2.0, dc - wd / 2.0, dc + wd / 2.0, z0, z1 - 0.30, mat=MAT_WALL, group=group)
    sd_box(b, f"{prefix}_Cap", sc - ws / 2.0 - 0.16, sc + ws / 2.0 + 0.16, dc - wd / 2.0 - 0.16, dc + wd / 2.0 + 0.16, z1 - 0.30, z1, mat=MAT_TRIM, group=group)
