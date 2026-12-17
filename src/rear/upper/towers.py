"""Projecting lantern, left flanking cone, and distant secondary peak.

All three tower groups inherit Alternative A's positions and winter landmarks
while replacing Pass 2's simple cylinders/cones with measured architectural profiles:
- HighLantern: cardinal-aligned rectangular shaft (8.2 x 7.8 m) with cantilevered
  corbelled belfry (10.4 x 10.0 m), corner bartizan pinnacles, 4 roof dormers,
  pyramidal slate roof, and open cupola finial peaking at Z=134.0 (3991, 23).
- HighFarPeak: grounded rectangular tower rising cleanly through the gallery roof
  with wider measured shaft (8.6 x 8.2 m), corbelled cornice, corner shoulders,
  and steep pyramidal slate roof peaking at Z=128.5 (3828, 189).
- HighCone: 16-sided cylindrical drum (r=3.35 m) with battered plinth, stringcourses,
  corbelled overhang (r=4.15 m), and steep conical slate roof peaking at Z=120.85 (3541, 370).
"""

import math
import numpy as np

from .common import (
    DATUMS,
    GALLERY_ANGLE,
    MAT_DARK,
    MAT_SLATE,
    MAT_TRIM,
    MAT_WALL,
    point,
    rect_ring,
)

GROUP = "Towers"


def _local_xy(cx, cy, lx, ly, yaw_deg):
    a = math.radians(yaw_deg)
    c, s = math.cos(a), math.sin(a)
    return cx + lx * c - ly * s, cy + lx * s + ly * c


def _build_lantern(b):
    """Projecting lantern tower at U=-6.0, N=33.10, cardinal yaw=-90 deg."""
    cx, cy = point(DATUMS["lantern_u"], DATUMS["lantern_n"])
    yaw = DATUMS["lantern_yaw"]  # -90 deg (cardinal alignment -> winter 3:2 face ratio)
    z_found = DATUMS["foundation_z"]  # 56.0
    z_terr = DATUMS["terrace_z"]  # 64.0

    # 1. Integral rear masonry neck bridging solidly into HighRange (N=26.8..33.1)
    # Keeps a continuous structural junction without projecting past the lantern flanks.
    b.gbox(
        "HighLantern_Neck",
        DATUMS["lantern_u"] - 3.60,
        DATUMS["lantern_u"] + 3.60,
        DATUMS["range_front_n"] - 1.20,
        DATUMS["lantern_n"] - 0.40,
        z_found,
        DATUMS["eave_z"] + 0.30,
        MAT_WALL,
        GROUP,
    )
    b.gbox(
        "HighLantern_NeckRoof",
        DATUMS["lantern_u"] - 3.30,
        DATUMS["lantern_u"] + 3.30,
        DATUMS["range_front_n"] - 0.80,
        DATUMS["lantern_n"] - 0.40,
        DATUMS["eave_z"] + 0.30,
        DATUMS["ridge_z"] - 0.30,
        MAT_SLATE,
        GROUP,
    )

    # 2. Foundation & battered base plinth (compact 8.6 x 8.2 m at Z=64 -> 8.2 x 7.8 m shaft)
    # Compact lower shaft pulls back ~2 m from Pass 2's 13.2 m octagon, improving stair clearance!
    b.rect_profile_tower(
        "HighLantern_Shaft",
        cx,
        cy,
        [
            (z_found, 8.90, 8.50),
            (z_terr, 8.60, 8.20),
            (68.20, 8.20, 7.80),
            (113.20, 8.20, 7.80),
        ],
        yaw_deg=yaw,
        mat=MAT_WALL,
        group=GROUP,
    )

    # Corner vertical buttress pilasters & stringcourses on the lower shaft
    for idx, (sx, sy) in enumerate([(-1, -1), (1, -1), (1, 1), (-1, 1)]):
        px, py = _local_xy(cx, cy, sx * 3.88, sy * 3.68, yaw)
        b.box(f"HighLantern_CornerPil_{idx}", px, py, 0.88, 0.88, z_terr, 113.20, yaw, MAT_WALL, GROUP)
    for k, z_band in enumerate([68.20, 82.00, 97.90, 105.00, 112.60]):
        b.box(f"HighLantern_Band_{k}", cx, cy, 8.56, 8.16, z_band - 0.32, z_band + 0.08, yaw, MAT_TRIM, GROUP)

    # Tall narrow recessed shaft slit windows on the visible faces
    for f_idx, (lx, ly, fw, fd) in enumerate(
        [
            (0.0, 3.92, 1.35, 0.24),
            (0.0, -3.92, 1.35, 0.24),
            (4.12, 0.0, 0.24, 1.35),
            (-4.12, 0.0, 0.24, 1.35),
        ]
    ):
        wx, wy = _local_xy(cx, cy, lx, ly, yaw)
        for z_idx, (za, zb) in enumerate([(86.0, 90.5), (99.2, 103.0), (106.5, 110.2)]):
            b.box(f"HighLantern_Slit_{f_idx}_{z_idx}", wx, wy, fw, fd, za, zb, yaw, MAT_DARK, GROUP)

    # 3. Heavy 3-tier corbelled machicolation flare (Z=113.2..116.2 -> matches winter v=445..515)
    b.rect_profile_tower(
        "HighLantern_CorbelFlare",
        cx,
        cy,
        [
            (113.20, 8.20, 7.80),
            (114.00, 8.95, 8.55),
            (114.95, 9.80, 9.40),
            (115.65, 10.50, 10.10),
            (116.25, 10.65, 10.25),
        ],
        yaw_deg=yaw,
        mat=MAT_TRIM,
        group=GROUP,
    )
    # Rhythmic projecting corbel brackets around all four faces under the belfry floor
    for side_idx in range(4):
        ang = yaw + side_idx * 90.0
        span = 9.40 if side_idx % 2 == 0 else 9.00
        offset_n = 4.65 if side_idx % 2 == 0 else 4.85
        for j in range(7):
            t = -span / 2.0 + (j + 0.5) * span / 7.0
            bx, by = _local_xy(cx, cy, t, offset_n, ang)
            b.box(f"HighLantern_Corbel_{side_idx}_{j}", bx, by, 0.42, 0.95, 113.60, 115.85, ang, MAT_TRIM, GROUP)

    # 4. Cantilevered upper belfry / lantern chamber (Z=116.25..121.65)
    # Recessed dark belfry core (8.4 x 8.0 m) framed by bold corner piers + central mullions
    b.box("HighLantern_BelfryCore", cx, cy, 8.60, 8.20, 116.25, 121.65, yaw, MAT_DARK, GROUP)
    # Four heavy corner piers (2.2 x 2.2 m each) framing wide recessed arched belfry openings
    for idx, (sx, sy) in enumerate([(-1, -1), (1, -1), (1, 1), (-1, 1)]):
        px, py = _local_xy(cx, cy, sx * 4.15, sy * 3.95, yaw)
        b.box(f"HighLantern_BelfryPier_{idx}", px, py, 2.25, 2.25, 116.25, 121.65, yaw, MAT_WALL, GROUP)
    # Upper spandrel lintel beam & lower balustrade parapet across all 4 faces
    b.box("HighLantern_BelfryBalustrade", cx, cy, 10.55, 10.15, 116.25, 117.15, yaw, MAT_TRIM, GROUP)
    b.box("HighLantern_BelfryHeader", cx, cy, 10.55, 10.15, 120.30, 121.65, yaw, MAT_WALL, GROUP)
    # Central mullion piers dividing each wide belfry opening into twin arched lights
    for f_idx, (lx, ly, mw, md) in enumerate(
        [(0.0, 4.78, 0.52, 0.72), (0.0, -4.78, 0.52, 0.72), (4.98, 0.0, 0.72, 0.52), (-4.98, 0.0, 0.72, 0.52)]
    ):
        mx, my = _local_xy(cx, cy, lx, ly, yaw)
        b.box(f"HighLantern_BelfryMul_{f_idx}", mx, my, mw, md, 117.15, 120.45, yaw, MAT_TRIM, GROUP)

    # 5. Overhanging upper cornice / machicolated eave parapet (Z=121.25..122.45)
    b.rect_profile_tower(
        "HighLantern_EaveCornice",
        cx,
        cy,
        [
            (121.20, 10.55, 10.15),
            (121.85, 11.20, 10.80),
            (122.40, 11.20, 10.80),
        ],
        yaw_deg=yaw,
        mat=MAT_TRIM,
        group=GROUP,
    )

    # 6. Four overhanging corner bartizan turrets / pinnacles (matching winter v=220..240)
    for idx, (sx, sy) in enumerate([(-1, -1), (1, -1), (1, 1), (-1, 1)]):
        tx, ty = _local_xy(cx, cy, sx * 5.05, sy * 4.85, yaw)
        b.profile_tower(
            f"HighLantern_Bartizan_{idx}",
            tx,
            ty,
            [
                (119.80, 0.58, 0.58),
                (121.20, 0.98, 0.98),
                (123.15, 0.98, 0.98),
                (123.40, 1.08, 1.08),
            ],
            sides=8,
            yaw_deg=yaw + 22.5,
            mat=MAT_WALL,
            group=GROUP,
        )
        b.pyramid(
            f"HighLantern_BartizanCap_{idx}",
            tx,
            ty,
            1.14,
            1.14,
            123.35,
            125.75,
            sides=8,
            yaw_deg=yaw + 22.5,
            mat=MAT_SLATE,
            group=GROUP,
        )

    # 7. Steep main pyramidal slate roof (Z=122.25..128.60)
    b.rect_profile_tower(
        "HighLantern_MainRoof",
        cx,
        cy,
        [
            (122.25, 10.70, 10.30),
            (128.60, 2.75, 2.75),
        ],
        yaw_deg=yaw,
        mat=MAT_SLATE,
        group=GROUP,
    )

    # 8. Four steep gabled roof dormers on the main roof faces (matching winter peaks at v=152..165)
    for d_idx in range(4):
        ang = yaw + d_idx * 90.0
        dist_out = 3.95 if d_idx % 2 == 0 else 4.15
        dx, dy = _local_xy(cx, cy, 0.0, dist_out, ang)
        # Dormer front wall + dark window recess + steep pitched slate gable roof
        b.box(f"HighLantern_DormerWall_{d_idx}", dx, dy, 2.55, 2.60, 122.10, 124.85, ang, MAT_WALL, GROUP)
        wx, wy = _local_xy(cx, cy, 0.0, dist_out + 1.22, ang)
        b.box(f"HighLantern_DormerWin_{d_idx}", wx, wy, 1.10, 0.28, 122.55, 124.55, ang, MAT_DARK, GROUP)
        # Gable roof running perpendicular to the face (ridge points outward along ang+90)
        b.gable(f"HighLantern_DormerRoof_{d_idx}", dx, dy, 3.20, 2.85, 124.80, 127.65, ang + 90.0, MAT_SLATE, GROUP)

    # 9. Crown cupola lantern & slender finial spire reaching Z=134.0 (winter pick 3991, 23)
    b.profile_tower(
        "HighLantern_CupolaBase",
        cx,
        cy,
        [(128.45, 1.55, 1.55), (128.85, 1.65, 1.65)],
        sides=8,
        yaw_deg=yaw + 22.5,
        mat=MAT_TRIM,
        group=GROUP,
    )
    b.profile_tower(
        "HighLantern_CupolaCore",
        cx,
        cy,
        [(128.85, 0.92, 0.92), (130.95, 0.92, 0.92)],
        sides=8,
        yaw_deg=yaw + 22.5,
        mat=MAT_DARK,
        group=GROUP,
    )
    # Eight slim cupola piers framing the open crown lantern
    for k in range(8):
        a = math.radians(yaw + 22.5 + k * 45.0)
        px = cx + 1.22 * math.cos(a)
        py = cy + 1.22 * math.sin(a)
        b.box(f"HighLantern_CupolaPier_{k}", px, py, 0.24, 0.24, 128.85, 130.95, yaw, MAT_TRIM, GROUP)
    b.profile_tower(
        "HighLantern_CupolaCornice",
        cx,
        cy,
        [(130.85, 1.38, 1.38), (131.20, 1.52, 1.52)],
        sides=8,
        yaw_deg=yaw + 22.5,
        mat=MAT_TRIM,
        group=GROUP,
    )
    b.pyramid(
        "HighLanternCap",
        cx,
        cy,
        1.48,
        1.48,
        131.15,
        134.10,
        sides=8,
        yaw_deg=yaw + 22.5,
        mat=MAT_SLATE,
        group=GROUP,
    )


def _build_cone(b):
    """Left flanking cylindrical cone tower at U=15.0, N=24.6, apex Z=120.85 (3541, 370)."""
    cx, cy = point(DATUMS["cone_u"], DATUMS["cone_n"])
    z_found = DATUMS["foundation_z"]  # 56.0
    z_terr = DATUMS["terrace_z"]  # 64.0

    # 1. Foundation, battered circular plinth & 16-sided drum shaft (r=3.35 m matches winter shaft)
    b.profile_tower(
        "HighCone_Shaft",
        cx,
        cy,
        [
            (z_found, 4.10, 4.10),
            (z_terr, 3.85, 3.85),
            (68.50, 3.35, 3.35),
            (108.30, 3.35, 3.35),
        ],
        sides=16,
        yaw_deg=GALLERY_ANGLE,
        mat=MAT_WALL,
        group=GROUP,
    )
    # Stone stringcourses around the drum (matching winter horizontal shadow bands at v=645, 755)
    for k, z_ring in enumerate([82.00, 97.90, 103.50, 108.25]):
        b.profile_tower(
            f"HighCone_Ring_{k}",
            cx,
            cy,
            [(z_ring - 0.25, 3.55, 3.55), (z_ring + 0.10, 3.55, 3.55)],
            sides=16,
            yaw_deg=GALLERY_ANGLE,
            mat=MAT_TRIM,
            group=GROUP,
        )

    # Tall narrow recessed window niches around the upper drum
    for k in range(6):
        a = math.radians(GALLERY_ANGLE + k * 60.0)
        wx = cx + 3.28 * math.cos(a)
        wy = cy + 3.28 * math.sin(a)
        b.box(f"HighCone_Win_{k}", wx, wy, 0.24, 0.72, 104.20, 107.10, math.degrees(a), MAT_DARK, GROUP)

    # 2. Corbelled overhanging upper drum / machicolated eave (r=3.35 -> 4.15 m matches winter eave)
    b.profile_tower(
        "HighCone_Corbel",
        cx,
        cy,
        [
            (108.25, 3.35, 3.35),
            (109.10, 3.78, 3.78),
            (109.65, 4.12, 4.12),
            (110.25, 4.15, 4.15),
        ],
        sides=16,
        yaw_deg=GALLERY_ANGLE,
        mat=MAT_TRIM,
        group=GROUP,
    )
    for k in range(16):
        a = math.radians(GALLERY_ANGLE + k * 22.5)
        bx = cx + 3.65 * math.cos(a)
        by = cy + 3.65 * math.sin(a)
        b.box(f"HighCone_Bracket_{k}", bx, by, 0.65, 0.30, 108.40, 109.75, math.degrees(a), MAT_TRIM, GROUP)

    # 3. Steep 16-sided conical slate roof (Z=110.20..120.85, eave overhang r=4.28 m)
    b.pyramid(
        "HighConeCap",
        cx,
        cy,
        4.28,
        4.28,
        110.20,
        120.85,
        sides=16,
        yaw_deg=GALLERY_ANGLE,
        mat=MAT_SLATE,
        group=GROUP,
    )


def _build_far_peak(b):
    """Distant secondary peak tower at U=1.65, N=24.8, apex Z=128.50 (3828, 189).

    Structurally grounded down to Z=56 through HighRange rather than perched on the roof.
    Wider measured shaft (8.6 x 8.2 m) fixes Pass 2's 40 px left-edge under-width and
    preserves a strong independent peak silhouette beside the projecting lantern.
    """
    cx, cy = point(DATUMS["far_peak_u"], DATUMS["far_peak_n"])
    yaw = GALLERY_ANGLE
    z_found = DATUMS["foundation_z"]  # 56.0
    z_eave = DATUMS["eave_z"]  # 104.70

    # 1. Grounded structural shaft rising cleanly through HighRange to Z=115.2
    # Keep N depth 8.2 m centered at N=24.8 -> N=20.7..28.9 (recessed inside SW wall, proud 0.9 m on NE)
    b.rect_profile_tower(
        "HighFarPeak_Shaft",
        cx,
        cy,
        [
            (z_found, 8.60, 8.20),
            (z_eave - 0.10, 8.60, 8.20),
            (107.20, 8.80, 8.20),
            (115.20, 8.80, 8.20),
        ],
        yaw_deg=yaw,
        mat=MAT_WALL,
        group=GROUP,
    )
    # Roof-seat flashing collar where HighRidge and HighLeftRidge abut the tower
    b.box("HighFarPeak_RoofSeat", cx, cy, 9.05, 8.45, z_eave - 0.15, 107.30, yaw, MAT_TRIM, GROUP)
    b.box("HighFarPeak_Band", cx, cy, 9.10, 8.50, 110.10, 110.45, yaw, MAT_TRIM, GROUP)

    # Recessed arched upper openings on visible SE/NE/SW faces
    for f_idx, (lx, ly, fw, fd) in enumerate(
        [
            (0.0, 4.08, 2.20, 0.30),
            (0.0, -4.08, 2.20, 0.30),
            (4.38, 0.0, 0.30, 2.20),
        ]
    ):
        wx, wy = _local_xy(cx, cy, lx, ly, yaw)
        b.box(f"HighFarPeak_Win_{f_idx}", wx, wy, fw, fd, 110.90, 114.20, yaw, MAT_DARK, GROUP)

    # 2. Cantilevered corbelled cornice & tucked corner shoulder (winter x=3708..3732, v=455..490)
    b.rect_profile_tower(
        "HighFarPeak_Cornice",
        cx,
        cy,
        [
            (115.15, 8.80, 8.20),
            (116.05, 9.30, 8.70),
            (116.75, 9.30, 8.70),
        ],
        yaw_deg=yaw,
        mat=MAT_TRIM,
        group=GROUP,
    )
    # Flush left-front corner shoulder/bartizan aligned cleanly with winter left edge
    sx, sy = _local_xy(cx, cy, 4.10, 3.85, yaw)
    b.box("HighFarPeak_LeftShoulder", sx, sy, 1.35, 1.35, 114.80, 116.90, yaw, MAT_WALL, GROUP)
    b.pyramid("HighFarPeak_LeftShoulderCap", sx, sy, 0.96, 0.96, 116.85, 118.45, sides=4, yaw_deg=yaw + 45.0, mat=MAT_SLATE, group=GROUP)

    # 3. Steep pyramidal slate roof peaking at Z=128.50 (matches winter 3828, 189 & exposes >12k px)
    b.pyramid(
        "HighFarPeakCap",
        cx,
        cy,
        5.85,
        5.55,
        116.70,
        128.50,
        sides=4,
        yaw_deg=yaw + 45.0,
        mat=MAT_SLATE,
        group=GROUP,
    )


def build(b):
    """Build all three Pass 3 tower groups."""
    _build_lantern(b)
    _build_cone(b)
    _build_far_peak(b)
