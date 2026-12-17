"""Central spire (MiddleSpire) and stepped stair-turret shoulder between Step and EndGable.

Anchored to winter's focal spire tip at (3087, 566) at D=240.0 m (S=-4.33, Z=112.46):
- Grounded 12-sided/octagonal shaft embedded to Z=52.0 m with battered plinth and stringcourses
- Narrow vertical shaft slits on outer faces
- Cantilevered corbelled flare & arched octagonal belfry/lantern stage (Z=96.0..100.6)
- Four steep triangular lucarne spire gablets ringing the spire base (winter v=740..830)
- Steep octagonal slate spire peaking at exact winter tip (3087, 566)
- Stepped left stair-turret shoulder bridging cleanly into Step's right wing.
"""

import math

from .common import (
    MAT_DARK,
    MAT_SLATE,
    MAT_TRIM,
    MAT_WALL,
    P4_DATUMS,
    VIEW_ANGLE,
    hit,
    poly_ring,
    sd_box,
    sd_crow_stepped_gable,
    sd_gable,
    xy,
)

GROUP = "MiddleSpire"


def _local_xy(cx, cy, lx, ly, yaw_deg):
    a = math.radians(yaw_deg)
    c, s = math.cos(a), math.sin(a)
    return cx + lx * c - ly * s, cy + lx * s + ly * c


def build(b):
    """Build MiddleSpire and its attached left stair-turret shoulder."""
    d_sp = P4_DATUMS["middle_spire_d"]  # 240.0
    s_tip, _, z_tip = hit(3087, 566, d_sp)
    cx, cy = xy(s_tip, d_sp)
    cx, cy = float(cx), float(cy)
    z_found = P4_DATUMS["foundation_z"]  # 52.0
    yaw = VIEW_ANGLE
    off = 22.5  # Flat face square to Camera A

    # 1. Foundation, battered plinth & tall octagonal/16-sided shaft (Z=52..94.8)
    b.profile_tower(
        "MiddleSpire_Shaft",
        cx,
        cy,
        [
            (z_found, 3.85, 3.85),
            (64.00, 3.65, 3.65),
            (71.50, 3.30, 3.30),
            (94.80, 3.25, 3.25),
        ],
        sides=8,
        yaw_deg=yaw,
        offset_deg=off,
        mat=MAT_WALL,
        group=GROUP,
    )

    # Horizontal dressed stone stringcourses along the tall shaft
    for k, zb in enumerate([71.50, 78.60, 86.40, 94.50]):
        b.profile_tower(
            f"MiddleSpire_Band_{k}",
            cx,
            cy,
            [(zb - 0.28, 3.44, 3.44), (zb + 0.10, 3.44, 3.44)],
            sides=8,
            yaw_deg=yaw,
            offset_deg=off,
            mat=MAT_TRIM,
            group=GROUP,
        )

    # Narrow vertical recessed slit windows on the shaft faces
    for fi in range(8):
        ang = yaw + fi * 45.0
        wx, wy = _local_xy(cx, cy, 3.04, 0.0, ang)
        for zi, (za, zb) in enumerate([(80.5, 83.4), (88.4, 91.6)]):
            b.box(f"MiddleSpire_Slit_{fi}_{zi}", wx, wy, 0.24, 0.58, za, zb, ang, MAT_DARK, GROUP)

    # 2. Corbelled flare to cantilevered arched belfry/lantern stage (Z=94.8..96.4)
    b.profile_tower(
        "MiddleSpire_CorbelFlare",
        cx,
        cy,
        [
            (94.60, 3.25, 3.25),
            (95.40, 3.52, 3.52),
            (96.15, 3.74, 3.74),
            (96.55, 3.74, 3.74),
        ],
        sides=8,
        yaw_deg=yaw,
        offset_deg=off,
        mat=MAT_TRIM,
        group=GROUP,
    )
    for j in range(16):
        ang = yaw + j * 22.5
        bx, by = _local_xy(cx, cy, 3.35, 0.0, ang)
        b.box(f"MiddleSpire_Corbel_{j}", bx, by, 0.56, 0.24, 94.80, 96.25, ang, MAT_TRIM, GROUP)

    # 3. Arched octagonal belfry/lantern chamber (Z=96.5..100.6 -> winter v=825..925)
    b.profile_tower(
        "MiddleSpire_BelfryCore",
        cx,
        cy,
        [(96.40, 2.75, 2.75), (100.70, 2.75, 2.75)],
        sides=8,
        yaw_deg=yaw,
        offset_deg=off,
        mat=MAT_DARK,
        group=GROUP,
    )
    corner_ring = poly_ring(cx, cy, 3.48, 3.48, 8, yaw_deg=yaw, offset_deg=off)
    for idx, (px, py) in enumerate(corner_ring):
        ang = yaw + off + idx * 45.0
        b.box(f"MiddleSpire_BelfryPier_{idx}", float(px), float(py), 0.72, 0.72, 96.40, 100.80, ang, MAT_WALL, GROUP)
    # Upper belfry lintel & overhanging spire eave cornice (winter v=820..840)
    b.profile_tower(
        "MiddleSpire_EaveCornice",
        cx,
        cy,
        [
            (100.15, 3.65, 3.65),
            (100.65, 3.92, 3.92),
            (101.00, 3.92, 3.92),
        ],
        sides=8,
        yaw_deg=yaw,
        offset_deg=off,
        mat=MAT_TRIM,
        group=GROUP,
    )

    # 4. Four steep triangular lucarne spire gablets leaning back into the spire cone (zero side ears)
    for fi in range(4):
        ang = yaw + fi * 90.0
        # 5-vertex closed spire dormer pyramid: base spans inner r=1.40 to outer r=3.52, apex leans onto spire at r=2.72
        p_in_l = (*_local_xy(cx, cy, 1.40, -1.05, ang), 100.55)
        p_in_r = (*_local_xy(cx, cy, 1.40, 1.05, ang), 100.55)
        p_out_r = (*_local_xy(cx, cy, 3.52, 0.98, ang), 100.55)
        p_out_l = (*_local_xy(cx, cy, 3.52, -0.98, ang), 100.55)
        p_apex = (*_local_xy(cx, cy, 2.72, 0.0, ang), 104.45)
        b.solid(
            f"MiddleSpire_Lucarne_{fi}",
            [p_in_l, p_in_r, p_out_r, p_out_l, p_apex],
            [(3, 2, 1, 0), (0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)],
            mat=MAT_TRIM,
            group=GROUP,
        )
        # Recessed dark triangular lucarne vent on the outer face
        v_in_l = (*_local_xy(cx, cy, 3.10, -0.44, ang), 100.85)
        v_in_r = (*_local_xy(cx, cy, 3.10, 0.44, ang), 100.85)
        v_out_r = (*_local_xy(cx, cy, 3.44, 0.44, ang), 100.85)
        v_out_l = (*_local_xy(cx, cy, 3.44, -0.44, ang), 100.85)
        v_apex = (*_local_xy(cx, cy, 2.92, 0.0, ang), 103.35)
        b.solid(
            f"MiddleSpire_LucarneVent_{fi}",
            [v_in_l, v_in_r, v_out_r, v_out_l, v_apex],
            [(3, 2, 1, 0), (0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)],
            mat=MAT_DARK,
            group=GROUP,
        )

    # 5. Steep octagonal slate spire peaking at exact winter tip (3087, 566)
    b.pyramid(
        "MiddleSpireCap",
        cx,
        cy,
        3.62,
        3.62,
        100.65,
        float(z_tip),
        sides=8,
        yaw_deg=yaw,
        offset_deg=off,
        mat=MAT_SLATE,
        group=GROUP,
    )

    # 6. Attached stepped left stair-turret shoulder (winter x=2965..3025, v=795..950)
    # Links MiddleSpire cleanly into Step's right shoulder without floating gaps.
    sd_box(b, "MiddleSpire_StairShoulder", -9.6, -6.5, 236.2, 241.8, z_found, 96.4, MAT_WALL, GROUP)
    sd_box(b, "MiddleSpire_StairBand", -9.7, -6.4, 236.0, 241.9, 96.1, 96.55, MAT_TRIM, GROUP)
    sd_crow_stepped_gable(
        b,
        "MiddleSpire_StairGable",
        -9.65,
        -6.45,
        236.15,
        236.85,
        96.4,
        99.8,
        steps=4,
        cross=True,
        parapet_extra=0.28,
        finial_h=0.45,
        mat=MAT_WALL,
        trim_mat=MAT_TRIM,
        group=GROUP,
    )
    sd_gable(b, "MiddleSpire_StairRoof", -9.55, -6.55, 236.6, 241.7, 96.4, 99.6, cross=True, mat=MAT_SLATE, group=GROUP)
