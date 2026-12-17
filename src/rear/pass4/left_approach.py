"""Left approach buildings: WestCone, InnerCone, EastWingReturn, LeftLantern, LeftGable, LeftShoulder.

Replaces Pass 2's simple cylinders/boxes with coherent primary architectural shells:
- WestCone (1150, 910) & InnerCone (1239, 910): 16-sided corbelled conical turrets anchored to
  the blind northern shoulder of STR_EastGothicWing via EastWingReturn while clearing the 4.0 m road.
- LeftLantern (1346, 595): octagonal 3-story Gothic lantern tower with overhanging cornice ledges,
  cantilevered corbelled gallery, 8 lucarne gablets and steep slate spire at pinned D=204.5 m
  (keeping below.png upper sky loss strictly zero).
- LeftGable & LeftShoulder: crow-stepped gabled front with tall recessed 3-light Gothic window,
  slate roof, and projecting lower shoulder wing bridging cleanly into Middle's left end.
"""

import math
import numpy as np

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
    sd_pointed_arch_spandrel,
    xy,
)

GROUP = "LeftApproach"


def _local_xy(cx, cy, lx, ly, yaw_deg):
    a = math.radians(yaw_deg)
    c, s = math.cos(a), math.sin(a)
    return cx + lx * c - ly * s, cy + lx * s + ly * c


def _build_conical_turret(b, name, target_uv, d_depth, r_shaft, r_eave, z_eave, z_found=52.0, add_slits=True):
    """Build a 16-sided Gothic conical turret matching a winter apex pixel pick."""
    s_tip, _, z_tip = hit(target_uv[0], target_uv[1], d_depth)
    cx, cy = xy(s_tip, d_depth)
    cx, cy = float(cx), float(cy)
    r_plinth = r_shaft + 0.28

    # 1. Foundation, battered plinth, cylindrical shaft & corbelled eave flare
    b.profile_tower(
        f"{name}_Shaft",
        cx,
        cy,
        [
            (z_found, r_plinth + 0.14, r_plinth + 0.14),
            (64.00, r_plinth + 0.06, r_plinth + 0.06),
            (71.50, r_plinth, r_plinth),
            (73.20, r_shaft, r_shaft),
            (z_eave - 1.35, r_shaft, r_shaft),
            (z_eave - 0.65, r_shaft + (r_eave - r_shaft) * 0.55, r_shaft + (r_eave - r_shaft) * 0.55),
            (z_eave, r_eave, r_eave),
        ],
        sides=16,
        yaw_deg=VIEW_ANGLE,
        mat=MAT_WALL,
        group=GROUP,
    )

    # 2. Horizontal dressed stone stringcourses & eave cornice lip
    for k, zb in enumerate([73.20, 78.80, 84.20]):
        if zb < z_eave - 2.0:
            b.profile_tower(
                f"{name}_Band_{k}",
                cx,
                cy,
                [(zb - 0.24, r_shaft + 0.14, r_shaft + 0.14), (zb + 0.08, r_shaft + 0.14, r_shaft + 0.14)],
                sides=16,
                yaw_deg=VIEW_ANGLE,
                mat=MAT_TRIM,
                group=GROUP,
            )
    b.profile_tower(
        f"{name}_Cornice",
        cx,
        cy,
        [(z_eave - 0.25, r_eave + 0.10, r_eave + 0.10), (z_eave + 0.06, r_eave + 0.12, r_eave + 0.12)],
        sides=16,
        yaw_deg=VIEW_ANGLE,
        mat=MAT_TRIM,
        group=GROUP,
    )

    # 3. Corbel brackets ringing the overhang
    n_corb = 12
    for j in range(n_corb):
        ang = VIEW_ANGLE + j * (360.0 / n_corb)
        bx, by = _local_xy(cx, cy, r_shaft + (r_eave - r_shaft) * 0.45, 0.0, ang)
        b.box(f"{name}_Corbel_{j}", bx, by, 0.48, 0.24, z_eave - 1.25, z_eave - 0.18, ang, MAT_TRIM, GROUP)

    # 4. Small recessed dark lancet windows on visible faces (set flush into shaft)
    if add_slits:
        for fi, ang_off in enumerate((-90.0, -55.0, -125.0)):
            ang = VIEW_ANGLE + ang_off
            wx, wy = _local_xy(cx, cy, r_shaft - 0.05, 0.0, ang)
            for zi, (za, zb) in enumerate([(75.6, 77.6), (80.6, 82.7), (85.3, 87.2)]):
                if zb < z_eave - 1.2:
                    b.box(f"{name}_Slit_{fi}_{zi}", wx, wy, 0.16, 0.54, za, zb, ang, MAT_DARK, GROUP)

    # 5. Steep conical slate cap peaking at exact winter pick
    b.pyramid(
        f"{name}Cap",
        cx,
        cy,
        r_eave + 0.14,
        r_eave + 0.14,
        z_eave + 0.02,
        float(z_tip),
        sides=16,
        yaw_deg=VIEW_ANGLE,
        mat=MAT_SLATE,
        group=GROUP,
    )
    return float(s_tip), float(z_tip)


def _build_east_wing_return(b):
    """Clean masonry return joining STR_EastGothicWing's blind north shoulder to WestCone & InnerCone.

    STR_EastGothicWing north shoulder runs from SD=(-94.63, 235.44) to (-102.32, 231.85).
    WestCone sits at SD=(-92.76, 228.50) and InnerCone at SD=(-87.72, 226.00).
    This stepped stone shoulder range embeds solidly into STR_EastGothicWing's blind north wall
    and links both conical turrets while tucked behind WestCone's left silhouette in Camera A
    and clearing the 4.0 m road passage (S >= -84.4 m at D=226 m).
    """
    z_found = P4_DATUMS["foundation_z"]
    # Rear return arm tucked cleanly behind WestCone (D >= 228.8) & InnerCone, tying solidly into STR_EastGothicWing
    sd_box(b, "EastWingReturn_Foundation", -96.4, -87.6, 228.8, 237.6, z_found, 64.5, MAT_DARK, GROUP)
    sd_box(b, "EastWingReturn_Plinth", -96.2, -87.8, 228.9, 237.4, 64.0, 71.8, MAT_TRIM, GROUP)
    sd_box(b, "EastWingReturn_Wall", -96.0, -88.0, 229.0, 237.2, 71.8, 85.2, MAT_WALL, GROUP)
    # Direct masonry tie embedding cleanly into STR_EastGothicWing north face (S=-99.2..-94.4, D=231.5..237.6)
    sd_box(b, "EastWingReturn_WingTie", -99.2, -94.4, 231.5, 237.6, z_found, 85.2, MAT_WALL, GROUP)
    sd_box(b, "EastWingReturn_Cornice", -96.1, -87.9, 228.8, 237.4, 84.9, 85.6, MAT_TRIM, GROUP)
    sd_box(b, "EastWingReturn_Parapet", -95.9, -88.1, 229.0, 229.7, 85.6, 86.5, MAT_WALL, GROUP)
    sd_box(b, "EastWingReturn_ParapetCap", -96.0, -88.0, 228.9, 229.8, 86.5, 86.75, MAT_TRIM, GROUP)
    # Pitched slate roof tucked cleanly below EastGothicWing cornice and turret eaves
    sd_gable(b, "EastWingReturn_Roof", -95.8, -88.1, 229.2, 237.0, 85.4, 88.9, cross=True, mat=MAT_SLATE, group=GROUP)
    # Recessed lancets on road-facing return wall (S=-88.0)
    sd_box(b, "EastWingReturn_Slit0", -88.08, -87.88, 230.2, 231.3, 75.5, 79.0, MAT_DARK, GROUP)
    sd_box(b, "EastWingReturn_Slit1", -88.08, -87.88, 232.6, 233.7, 75.5, 79.0, MAT_DARK, GROUP)


def _build_left_lantern(b):
    """Build LeftLantern: octagonal 3-story Gothic lantern tower at pinned D=204.5 m."""
    d_lan = P4_DATUMS["left_lantern_d"]
    s_tip, _, z_tip = hit(1346, 595, d_lan)
    cx, cy = xy(s_tip, d_lan)
    cx, cy = float(cx), float(cy)
    z_found = 50.0  # Deep embedment where slope drops below Z=64 at D=201..204
    yaw = VIEW_ANGLE
    off = 22.5  # Flat octagonal face directly facing Camera A

    # 1. Foundation, battered plinth and 3-story stepped octagonal shaft
    b.profile_tower(
        "LeftLantern_Shaft",
        cx,
        cy,
        [
            (z_found, 3.55, 3.55),
            (64.00, 3.35, 3.35),
            (71.60, 3.00, 3.00),
            (77.20, 2.98, 2.98),
            (83.20, 2.92, 2.92),
            (90.20, 2.86, 2.86),
        ],
        sides=8,
        yaw_deg=yaw,
        offset_deg=off,
        mat=MAT_WALL,
        group=GROUP,
    )

    # 2. Prominent overhanging horizontal cornice ledges (winter snow bands at v=1420, 1295, 1150)
    for k, (zb, r_c) in enumerate([(71.50, 3.26), (77.15, 3.32), (83.15, 3.32)]):
        b.profile_tower(
            f"LeftLantern_Ledge_{k}",
            cx,
            cy,
            [
                (zb - 0.35, 2.94, 2.94),
                (zb - 0.05, r_c, r_c),
                (zb + 0.24, r_c, r_c),
                (zb + 0.36, 2.96, 2.96),
            ],
            sides=8,
            yaw_deg=yaw,
            offset_deg=off,
            mat=MAT_TRIM,
            group=GROUP,
        )

    # Recessed Gothic arched windows on the 5 visible front/side octagonal faces across stories 2 & 3
    for fi in range(8):
        ang = yaw + fi * 45.0
        # Face normal direction (mid-edge is at fi*45 deg since vertices are offset by 22.5 deg)
        fx, fy = _local_xy(cx, cy, 2.74, 0.0, ang)
        # Story 1 lower slit
        b.box(f"LeftLantern_S1Win_{fi}", fx, fy, 0.24, 0.68, 73.2, 75.8, ang, MAT_DARK, GROUP)
        # Story 2 arched window
        b.box(f"LeftLantern_S2Win_{fi}", fx, fy, 0.26, 0.92, 78.3, 81.9, ang, MAT_DARK, GROUP)
        # Story 3 tall lancet
        b.box(f"LeftLantern_S3Win_{fi}", fx, fy, 0.28, 1.02, 84.4, 88.8, ang, MAT_DARK, GROUP)

    # 3. Heavy cantilevered corbelled gallery cornice (Z=90.2..92.9 -> winter v=955..995)
    b.profile_tower(
        "LeftLantern_CorbelFlare",
        cx,
        cy,
        [
            (90.00, 2.86, 2.86),
            (90.90, 3.16, 3.16),
            (91.85, 3.52, 3.52),
            (92.45, 3.64, 3.64),
            (92.95, 3.64, 3.64),
        ],
        sides=8,
        yaw_deg=yaw,
        offset_deg=off,
        mat=MAT_TRIM,
        group=GROUP,
    )
    # Corbel brackets under the gallery overhang
    for j in range(16):
        ang = yaw + j * 22.5
        bx, by = _local_xy(cx, cy, 3.12, 0.0, ang)
        b.box(f"LeftLantern_Corbel_{j}", bx, by, 0.62, 0.24, 90.25, 92.30, ang, MAT_TRIM, GROUP)

    # Low octagonal gallery parapet wall
    b.profile_tower(
        "LeftLantern_Parapet",
        cx,
        cy,
        [(92.90, 3.56, 3.56), (93.85, 3.56, 3.56)],
        sides=8,
        yaw_deg=yaw,
        offset_deg=off,
        mat=MAT_WALL,
        group=GROUP,
    )
    b.profile_tower(
        "LeftLantern_ParapetCap",
        cx,
        cy,
        [(93.82, 3.64, 3.64), (94.04, 3.64, 3.64)],
        sides=8,
        yaw_deg=yaw,
        offset_deg=off,
        mat=MAT_TRIM,
        group=GROUP,
    )

    # 4. Open/recessed octagonal Gothic lantern belfry stage (Z=93.8..99.6)
    b.profile_tower(
        "LeftLantern_BelfryCore",
        cx,
        cy,
        [(93.60, 2.28, 2.28), (99.60, 2.28, 2.28)],
        sides=8,
        yaw_deg=yaw,
        offset_deg=off,
        mat=MAT_DARK,
        group=GROUP,
    )
    # Eight corner Gothic buttress piers framing the tall lantern openings
    corner_ring = poly_ring(cx, cy, 2.98, 2.98, 8, yaw_deg=yaw, offset_deg=off)
    for idx, (px, py) in enumerate(corner_ring):
        ang = yaw + off + idx * 45.0
        b.box(f"LeftLantern_Pier_{idx}", float(px), float(py), 0.68, 0.68, 93.60, 100.10, ang, MAT_WALL, GROUP)
        # Small corner pinnacle finial atop each pier
        b.pyramid(
            f"LeftLantern_Pin_{idx}",
            float(px),
            float(py),
            0.34,
            0.34,
            100.10,
            101.45,
            sides=4,
            yaw_deg=ang,
            mat=MAT_TRIM,
            group=GROUP,
        )

    # Eight steep triangular Gothic lucarne gablets crowning the lantern faces (hugs spire cleanly)
    for fi in range(8):
        ang = yaw + fi * 45.0
        gx, gy = _local_xy(cx, cy, 2.05, 0.0, ang)
        b.gable(
            f"LeftLantern_Gablet_{fi}",
            gx,
            gy,
            1.65,
            1.58,
            98.25,
            101.40,
            angle=ang,
            mat=MAT_TRIM,
            group=GROUP,
        )

    # 5. Steep octagonal slate spire peaking at exact winter pick (1346, 595)
    b.pyramid(
        "LeftLanternCap",
        cx,
        cy,
        2.96,
        2.96,
        99.10,
        float(z_tip),
        sides=8,
        yaw_deg=yaw,
        offset_deg=off,
        mat=MAT_SLATE,
        group=GROUP,
    )

    # 6. Integral masonry neck linking LeftLantern solidly into LeftGable (tucked left of tall window)
    sd_box(b, "LeftLantern_Neck", -76.5, -73.2, 206.0, 216.2, z_found, 87.2, MAT_WALL, GROUP)
    sd_gable(b, "LeftLantern_NeckRoof", -76.3, -73.4, 206.5, 216.5, 87.2, 89.6, cross=True, mat=MAT_SLATE, group=GROUP)


def _build_left_gable_and_shoulder(b):
    """Build crow-stepped LeftGable (apex 1505, 995) and projecting LeftShoulder into Middle."""
    z_found = P4_DATUMS["foundation_z"]
    # LeftGable spans S=-79.2..-65.8 (centred at S=-72.5 -> apex projects to (1505, 995) at D=215.5)
    s0, s1 = -79.20, -65.80
    d0, d1 = P4_DATUMS["left_gable_d0"], P4_DATUMS["left_gable_d1"]  # 215.5..235.5
    z_eave = P4_DATUMS["left_gable_eave"]  # 87.30
    z_ridge = P4_DATUMS["left_gable_ridge"]  # 92.65
    sm = (s0 + s1) / 2.0  # -72.50

    # 1. Foundation, battered plinth & stepped horizontal stringcourse (winter v=1450..1530)
    sd_box(b, "LeftGable_Foundation", s0 - 0.35, s1 + 0.35, d0 - 0.35, d1 + 0.35, z_found, 64.5, MAT_DARK, GROUP)
    sd_box(b, "LeftGable_Plinth", s0 - 0.25, s1 + 0.25, d0 - 0.25, d1 + 0.25, 64.0, 72.2, MAT_WALL, GROUP)
    sd_box(b, "LeftGable_PlinthCornice", s0 - 0.42, s1 + 0.42, d0 - 0.42, d1 + 0.32, 72.1, 73.1, MAT_TRIM, GROUP)

    # 2. Recessed masonry body + tall central 3-light pointed Gothic window on front face (winter x=1525)
    sd_box(b, "LeftGable_Core", s0, s1, d0 + 0.85, d1, 73.1, z_eave, MAT_WALL, GROUP)
    # Front wall piers flanking the tall window (centred at sm+1.2 -> clearly visible right of LeftLantern)
    w_mid = sm + 1.20
    w_s0, w_s1 = w_mid - 2.05, w_mid + 2.05
    sd_box(b, "LeftGable_FrontPierL", s0, w_s0, d0, d0 + 0.90, 73.1, z_eave, MAT_WALL, GROUP)
    sd_box(b, "LeftGable_FrontPierR", w_s1, s1, d0, d0 + 0.90, 73.1, z_eave, MAT_WALL, GROUP)
    sd_box(b, "LeftGable_WinSill", w_s0 - 0.15, w_s1 + 0.15, d0 - 0.12, d0 + 0.90, 73.1, 73.75, MAT_TRIM, GROUP)
    sd_box(b, "LeftGable_WinBack", w_s0 - 0.05, w_s1 + 0.05, d0 + 0.72, d0 + 0.90, 73.6, 85.6, MAT_DARK, GROUP)
    # Two slim vertical stone mullions dividing the tall window into 3 Gothic lights
    for mi, ms in enumerate([w_mid - 0.68, w_mid + 0.68]):
        sd_box(b, f"LeftGable_WinMul_{mi}", ms - 0.12, ms + 0.12, d0 + 0.22, d0 + 0.76, 73.75, 84.4, MAT_TRIM, GROUP)
    # Pointed Gothic arch spandrel above the tall window
    sd_pointed_arch_spandrel(
        b,
        "LeftGable_WinArch",
        w_s0,
        w_s1,
        d0,
        d0 + 0.90,
        z_spring=82.20,
        z_head=85.55,
        z_top=z_eave,
        open_width=w_s1 - w_s0 - 0.14,
        segs=5,
        along_d=False,
        mat=MAT_WALL,
        group=GROUP,
    )

    # 3. Corbelled eave cornice along the right flank (winter x=1630..1840, v=1100..1130)
    sd_box(b, "LeftGable_EaveCornice", s0 - 0.24, s1 + 0.34, d0 - 0.20, d1 + 0.20, z_eave - 0.45, z_eave + 0.05, MAT_TRIM, GROUP)
    # Rhythmic eave corbel brackets along the exposed right eave (S=s1)
    for k in range(12):
        dk = d0 + 0.8 + k * ((d1 - d0 - 1.6) / 11.0)
        sd_box(b, f"LeftGable_EaveCorb_{k}", s1 - 0.05, s1 + 0.36, dk - 0.16, dk + 0.16, z_eave - 0.95, z_eave - 0.40, MAT_TRIM, GROUP)

    # 4. Crow-stepped front gable wall (facing Camera A at D=d0) & rear gable wall (D=d1)
    sd_crow_stepped_gable(
        b,
        "LeftGable_FrontStep",
        s0 - 0.08,
        s1 + 0.08,
        d0 - 0.10,
        d0 + 0.78,
        z_eave,
        z_ridge,
        steps=7,
        cross=True,
        parapet_extra=0.35,
        finial_h=0.45,
        mat=MAT_WALL,
        trim_mat=MAT_TRIM,
        group=GROUP,
    )
    # Steep pitched slate roof seated cleanly behind the crow-stepped gable parapet
    sd_gable(b, "LeftGableRoof", s0 + 0.08, s1 - 0.08, d0 + 0.55, d1 + 0.60, z_eave, z_ridge, cross=True, mat=MAT_SLATE, group=GROUP)

    # Secondary connecting rear roof linking LeftGable seamlessly into BackRoof (D=232..241)
    sd_box(b, "LeftGable_RearLink", -69.5, -62.5, 226.0, 237.0, z_found, 87.6, MAT_WALL, GROUP)
    sd_gable(b, "LeftGable_RearLinkRoof", -69.5, -62.5, 226.0, 237.5, 87.6, 91.8, cross=False, mat=MAT_SLATE, group=GROUP)

    # 5. Projecting LeftShoulder wing linking LeftGable (S=-65.8) cleanly into Middle (S=-57.2)
    sh_s0, sh_s1 = -66.40, -56.60
    sh_d0, sh_d1 = P4_DATUMS["left_shoulder_d0"], P4_DATUMS["left_shoulder_d1"]  # 212.5..225.5
    sh_eave = P4_DATUMS["left_shoulder_eave"]  # 82.00
    sh_ridge = P4_DATUMS["left_shoulder_ridge"]  # 84.80

    sd_box(b, "LeftShoulder_Foundation", sh_s0 - 0.25, sh_s1 + 0.25, sh_d0 - 0.25, sh_d1 + 0.25, z_found, 64.5, MAT_DARK, GROUP)
    sd_box(b, "LeftShoulder_Plinth", sh_s0 - 0.15, sh_s1 + 0.15, sh_d0 - 0.15, sh_d1 + 0.15, 64.0, 72.0, MAT_WALL, GROUP)
    sd_box(b, "LeftShoulder_CorniceLow", sh_s0 - 0.25, sh_s1 + 0.25, sh_d0 - 0.25, sh_d1 + 0.15, 71.9, 72.5, MAT_TRIM, GROUP)
    sd_box(b, "LeftShoulder_Core", sh_s0, sh_s1, sh_d0 + 0.60, sh_d1, 72.5, sh_eave, MAT_WALL, GROUP)

    # Front articulated bays (left tall pointed lancet + right twin lancets matching winter x=1640..1860)
    bays = [(-66.0, -61.6, 73.6, 80.2), (-61.6, -57.0, 74.2, 79.6)]
    sd_box(b, "LeftShoulder_FrontLeftEnd", sh_s0, -66.0, sh_d0, sh_d0 + 0.65, 72.5, sh_eave, MAT_WALL, GROUP)
    sd_box(b, "LeftShoulder_FrontRightEnd", -57.0, sh_s1, sh_d0, sh_d0 + 0.65, 72.5, sh_eave, MAT_WALL, GROUP)
    for bi, (ba, bc, z_sill, z_head) in enumerate(bays):
        sd_box(b, f"LeftShoulder_PierL_{bi}", ba, ba + 0.52, sh_d0, sh_d0 + 0.65, 72.5, sh_eave, MAT_WALL, GROUP)
        sd_box(b, f"LeftShoulder_PierR_{bi}", bc - 0.52, bc, sh_d0, sh_d0 + 0.65, 72.5, sh_eave, MAT_WALL, GROUP)
        sd_box(b, f"LeftShoulder_Sill_{bi}", ba, bc, sh_d0 - 0.08, sh_d0 + 0.65, 72.5, z_sill, MAT_WALL, GROUP)
        sd_box(b, f"LeftShoulder_SillCap_{bi}", ba, bc, sh_d0 - 0.12, sh_d0 + 0.65, z_sill - 0.18, z_sill + 0.06, MAT_TRIM, GROUP)
        sd_box(b, f"LeftShoulder_Back_{bi}", ba + 0.46, bc - 0.46, sh_d0 + 0.50, sh_d0 + 0.65, z_sill, z_head + 0.10, MAT_DARK, GROUP)
        bm = (ba + bc) / 2.0
        sd_box(b, f"LeftShoulder_Mul_{bi}", bm - 0.12, bm + 0.12, sh_d0 + 0.18, sh_d0 + 0.55, z_sill, z_head - 0.35, MAT_TRIM, GROUP)
        sd_pointed_arch_spandrel(
            b,
            f"LeftShoulder_Arch_{bi}",
            ba + 0.52,
            bc - 0.52,
            sh_d0,
            sh_d0 + 0.65,
            z_spring=z_head - 1.40,
            z_head=z_head,
            z_top=sh_eave,
            open_width=(bc - ba) - 1.12,
            segs=4,
            along_d=False,
            mat=MAT_WALL,
            group=GROUP,
        )

    sd_box(b, "LeftShoulder_EaveCornice", sh_s0 - 0.20, sh_s1 + 0.20, sh_d0 - 0.22, sh_d1 + 0.15, sh_eave - 0.28, sh_eave + 0.06, MAT_TRIM, GROUP)
    # Low-pitched slate roof sloping gracefully down from LeftGable into Middle
    sd_gable(b, "LeftShoulderRoof", sh_s0 - 0.10, sh_s1 + 0.10, sh_d0 - 0.08, sh_d1 + 0.20, sh_eave, sh_ridge, cross=False, mat=MAT_SLATE, group=GROUP)


def build(b):
    """Build all Pass 4 Left Approach architectural shells."""
    _build_conical_turret(
        b,
        "WestCone",
        target_uv=(1150, 910),
        d_depth=P4_DATUMS["west_cone_d"],
        r_shaft=2.05,
        r_eave=2.48,
        z_eave=89.10,
        z_found=P4_DATUMS["foundation_z"],
        add_slits=True,
    )
    _build_conical_turret(
        b,
        "InnerCone",
        target_uv=(1239, 910),
        d_depth=P4_DATUMS["inner_cone_d"],
        r_shaft=1.92,
        r_eave=2.35,
        z_eave=89.40,
        z_found=P4_DATUMS["foundation_z"],
        add_slits=True,
    )
    _build_east_wing_return(b)
    _build_left_lantern(b)
    _build_left_gable_and_shoulder(b)
