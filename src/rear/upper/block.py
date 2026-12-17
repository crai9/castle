"""Right-hand block, stepped crenellated roofline, lower crag outshot, and terminal needle.

Replaces Pass 2 Alternative A's single 26 x 13 m slab with five articulated bays
measured from winter_block.jpg (U = -26.0..-51.6, N_back = 18.0 aligned with HighRange,
N_front articulated 28.4..30.4), a lower terraced arcaded outshot & corner turret
emerging from the NW rock crag (U = -51.6..-64.5), and the stepped terminal needle
tower with flared corbelled balcony reaching Z=130.55 (4988, 94).

Both NE (rear) and SW (garden-facing) faces are articulated so the block integrates
naturally with the garden skyline rather than looming as a blank slab.
"""

import math

from .common import (
    DATUMS,
    GALLERY_ANGLE,
    MAT_DARK,
    MAT_SLATE,
    MAT_TRIM,
    MAT_WALL,
    point,
)

GROUP = "RightBlock"


def _battlements(b, prefix, u0, u1, n0, n1, z_wall, z_merlon, pitch=1.45, width=0.84):
    """Crenellated parapet wall + merlons + cap stones along gallery U."""
    b.gbox(f"{prefix}_Wall", u0, u1, n0, n1, z_wall, z_merlon - 0.55, MAT_WALL, GROUP)
    count = max(1, int(round((u1 - u0) / pitch)))
    step = (u1 - u0) / count
    for i in range(count):
        um = u0 + (i + 0.5) * step
        hw = min(width / 2.0, step * 0.34)
        b.gbox(f"{prefix}_M{i}", um - hw, um + hw, n0, n1, z_merlon - 0.55, z_merlon, MAT_WALL, GROUP)
        b.gbox(
            f"{prefix}_C{i}",
            um - hw - 0.05,
            um + hw + 0.05,
            n0 - 0.04,
            n1 + 0.04,
            z_merlon,
            z_merlon + 0.10,
            MAT_TRIM,
            GROUP,
        )


def _window_column(b, prefix, u_center, n_face, outward_sign, tiers, width=1.45, depth=0.38):
    """Projecting stone Gothic arched surrounds framing dark recessed panes on a wall face."""
    # Frame projects cleanly outward from the solid core so dark openings are never occluded.
    if outward_sign > 0:
        n0, n1 = n_face - 0.04, n_face + depth
        dn0, dn1 = n_face - 0.02, n_face + 0.10
        sn0, sn1 = n_face - 0.02, n_face + depth + 0.14
    else:
        n0, n1 = n_face - depth, n_face + 0.04
        dn0, dn1 = n_face - 0.10, n_face + 0.02
        sn0, sn1 = n_face - depth - 0.14, n_face + 0.02
    for idx, (z0, z1) in enumerate(tiers):
        hw = width / 2.0
        z_spring = z1 - min(0.85, width * 0.48)
        # Dark recessed pane slightly proud of core, framed deep inside the jambs & arch spandrel
        b.gbox(f"{prefix}_Rec{idx}", u_center - hw, u_center + hw, dn0, dn1, z0, z1 - 0.05, MAT_DARK, GROUP)
        # Sill ledge & upper hood lintel
        b.gbox(f"{prefix}_Sill{idx}", u_center - hw - 0.24, u_center + hw + 0.24, sn0, sn1, z0 - 0.22, z0 + 0.04, MAT_TRIM, GROUP)
        # Flanking jamb surrounds & central vertical mullion
        for s_tag, sign in (("L", -1), ("R", 1)):
            ju = u_center + sign * (hw + 0.13)
            b.gbox(f"{prefix}_J{s_tag}{idx}", ju - 0.13, ju + 0.13, n0, n1, z0, z1 + 0.24, MAT_TRIM, GROUP)
        b.gbox(f"{prefix}_Mul{idx}", u_center - 0.08, u_center + 0.08, dn1 if outward_sign > 0 else n0 + 0.12, n1 - 0.08 if outward_sign > 0 else dn0, z0, z_spring + 0.15, MAT_TRIM, GROUP)
        # Pointed Gothic arch spandrel framing the top of the opening
        b.pointed_arch_spandrel(
            f"{prefix}_Arch{idx}",
            u_center - hw,
            u_center + hw,
            n0,
            n1,
            z_spring,
            z1 - 0.04,
            z1 + 0.24,
            width,
            segs=4,
            mat=MAT_TRIM,
            group=GROUP,
        )


def _build_main_block(b):
    """Five stepped, projecting/recessed bays from U=-26.0 to U=-51.6."""
    n_back = DATUMS["block_back_n"]  # 18.0 (aligned cleanly with HighRange SW face)
    z_found = 54.00  # Deep foundation embedded into hilltop bedrock/crag

    # Bay definitions: (name, u_start, u_end, n_front, z_wall_head, z_merlon)
    # Note: u_end < u_start because U decreases rightward in winter.
    bays = [
        ("Bay1_LeftBastion", -34.20, -26.00, 30.20, 109.10, 110.35),
        ("Bay2_CenterRecess", -38.40, -34.20, 28.40, 108.45, 109.60),
        ("Bay3_TallPavilion", -42.60, -38.40, 30.40, 110.25, 111.55),
        ("Bay4_StepDown", -45.60, -42.60, 28.60, 107.60, 108.80),
        ("Bay5_NeedleWing", -51.60, -45.60, 29.80, 106.35, 107.45),
    ]

    for name, ua, uc, nf, z_head, z_mer in bays:
        # Solid masonry shell + foundation + roof deck recessed behind parapet
        b.gbox(f"HighBlock_{name}_Core", ua, uc, n_back, nf, z_found, z_head, MAT_WALL, GROUP)
        b.gbox(f"HighBlock_{name}_RoofDeck", ua + 0.45, uc - 0.45, n_back + 0.45, nf - 0.45, z_head - 0.10, z_head + 0.18, MAT_SLATE, GROUP)

        # Overhanging corbelled cornice band along both NE and SW heads
        b.gbox(f"HighBlock_{name}_CorniceNE", ua - 0.12, uc + 0.12, nf - 0.35, nf + 0.36, z_head - 0.48, z_head, MAT_TRIM, GROUP)
        b.gbox(f"HighBlock_{name}_CorniceSW", ua - 0.12, uc + 0.12, n_back - 0.32, n_back + 0.35, z_head - 0.48, z_head, MAT_TRIM, GROUP)

        # Crenellated battlements on NE (rear) and SW (garden) parapets
        _battlements(b, f"HighBlock_{name}_ParNE", ua + 0.10, uc - 0.10, nf - 0.62, nf + 0.08, z_head, z_mer)
        _battlements(b, f"HighBlock_{name}_ParSW", ua + 0.10, uc - 0.10, n_back - 0.08, n_back + 0.62, z_head, z_mer)

        # Continuous horizontal stringcourses on NE and SW faces
        for z_str in [79.20, 88.50, 96.80, 102.20]:
            if z_str < z_head - 1.2:
                b.gbox(f"HighBlock_{name}_BandNE_{int(z_str)}", ua, uc, nf - 0.05, nf + 0.24, z_str - 0.28, z_str, MAT_TRIM, GROUP)
                b.gbox(f"HighBlock_{name}_BandSW_{int(z_str)}", ua, uc, n_back - 0.22, n_back + 0.05, z_str - 0.28, z_str, MAT_TRIM, GROUP)

    # Return parapet on the far-right NW gable/end wall (U=-51.60)
    b.gbox("HighBlock_EndReturn_Par", -51.68, -51.00, n_back, 29.80, 106.35, 107.30, MAT_WALL, GROUP)
    b.gbox("HighBlock_EndReturn_Cornice", -51.96, -51.25, n_back - 0.28, 30.16, 105.87, 106.35, MAT_TRIM, GROUP)

    # 2. Left-front corner watch turret / bartizan above Bay 1 (matches winter peak at 4480, 550)
    b.gbox("HighBlock_LeftTurret", -28.45, -26.00, 27.65, 30.60, 104.50, 110.85, MAT_WALL, GROUP)
    b.gbox("HighBlock_LeftTurret_Cornice", -28.65, -25.85, 27.50, 30.82, 110.45, 110.90, MAT_TRIM, GROUP)
    tcx, tcy = point(-27.22, 29.12)
    b.hip_roof("HighBlock_LeftTurret_Cap", tcx, tcy, 2.75, 3.25, 110.85, 111.75, 0.85, 1.05, GALLERY_ANGLE, MAT_SLATE, GROUP)

    # 3. Projecting foreground stone terrace parapet in front of Bay 1 (matches winter v=915 parapet)
    b.gbox("HighBlock_FrontTerrace", -34.40, -25.80, 30.00, 32.10, 58.00, 95.35, MAT_WALL, GROUP)
    _battlements(b, "HighBlock_FrontTerrace_Par", -34.25, -26.00, 31.45, 32.15, 95.35, 96.25, pitch=1.35, width=0.78)

    # 4. Projecting stone oriel / bay window on Bay 3 NE face (winter x=4750..4840, v=810..895)
    b.gbox("HighBlock_Bay3_OrielCorbel", -41.75, -39.25, 30.35, 31.15, 94.20, 95.35, MAT_TRIM, GROUP)
    b.gbox("HighBlock_Bay3_OrielBody", -41.85, -39.15, 30.35, 31.35, 95.35, 100.85, MAT_WALL, GROUP)
    b.gbox("HighBlock_Bay3_OrielWin", -41.35, -39.65, 31.22, 31.42, 96.10, 99.85, MAT_DARK, GROUP)
    b.gbox("HighBlock_Bay3_OrielCap", -41.95, -39.05, 30.35, 31.48, 100.85, 101.40, MAT_TRIM, GROUP)

    # 5. Recessed Gothic window bays on NE (rear) face
    _window_column(b, "HighBlock_NE_B1a", -29.80, 30.20, +1, [(97.4, 101.2), (103.0, 107.2)], width=1.65)
    _window_column(b, "HighBlock_NE_B1b", -32.60, 30.20, +1, [(97.4, 101.2), (103.0, 107.2)], width=1.55)
    _window_column(b, "HighBlock_NE_B2", -36.30, 28.40, +1, [(97.4, 101.2), (103.0, 106.8)], width=1.80)
    _window_column(b, "HighBlock_NE_B3", -40.50, 30.40, +1, [(103.0, 107.8)], width=1.75)
    _window_column(b, "HighBlock_NE_B4", -44.10, 28.60, +1, [(97.4, 101.2), (102.8, 106.2)], width=1.45)
    _window_column(b, "HighBlock_NE_B5a", -47.40, 29.80, +1, [(90.0, 95.2), (97.4, 101.2), (102.6, 105.4)], width=1.55)
    _window_column(b, "HighBlock_NE_B5b", -49.90, 29.80, +1, [(90.0, 95.2), (97.4, 101.2), (102.6, 105.4)], width=1.55)

    # 6. Articulated SW (garden-facing) pilasters & recessed blind arched bays
    # Transforms the blank wall visible left of the garden arcade into a refined castle facade.
    sw_piers = [-26.0, -30.2, -34.2, -38.4, -42.6, -47.1, -51.6]
    for k, u_p in enumerate(sw_piers):
        b.gbox(f"HighBlock_SW_Pil_{k}", u_p - 0.42, u_p + 0.42, n_back - 0.44, n_back, 64.00, 106.20, MAT_WALL, GROUP)
    for k, (ua, uc) in enumerate(zip(sw_piers[1:], sw_piers[:-1])):
        um = (ua + uc) / 2.0
        _window_column(
            b,
            f"HighBlock_SW_Bay{k}",
            um,
            n_back,
            -1,
            [(80.2, 86.8), (89.6, 95.2), (97.8, 101.4), (103.0, 105.8)],
            width=min(1.90, (uc - ua) * 0.46),
            depth=0.40,
        )


def _build_lower_right_outshot(b):
    """Visible lower right-hand arcaded outshot & crag bastion (winter x=5065..5405, v=940..1350).

    Follows the descending rocky spur cleanly without inventing any concealed rear perimeter.
    """
    # 1. Lower arcaded loggia wing (U = -51.6..-59.2, N = 21.5..29.8, eave Z=91.6, hipped slate roof Z=94.0)
    u0, u1 = -59.20, -51.60
    n0, n1 = 21.50, 29.80
    b.gbox("HighBlock_Outshot_Base", u0, u1, n0, n1, 48.00, 79.00, MAT_WALL, GROUP)
    b.gbox("HighBlock_Outshot_Core", u0, u1, n0, n1 - 0.90, 79.00, 91.60, MAT_WALL, GROUP)
    b.gbox("HighBlock_Outshot_Band", u0 - 0.15, u1 + 0.15, n0 - 0.15, n1 + 0.25, 78.60, 79.10, MAT_TRIM, GROUP)
    b.gbox("HighBlock_Outshot_Cornice", u0 - 0.22, u1 + 0.22, n0 - 0.22, n1 + 0.30, 91.15, 91.65, MAT_TRIM, GROUP)

    # Three tall deep-recessed arched openings on the NE face (winter x=5090..5230, v=1040..1250)
    bay_w = (u1 - u0) / 3.0
    for i in range(3):
        a = u0 + i * bay_w
        c = a + bay_w
        b.gbox(f"HighBlock_Outshot_PL{i}", a, a + 0.42, n1 - 0.90, n1, 79.00, 91.60, MAT_WALL, GROUP)
        b.gbox(f"HighBlock_Outshot_PR{i}", c - 0.42, c, n1 - 0.90, n1, 79.00, 91.60, MAT_WALL, GROUP)
        b.pointed_arch_spandrel(
            f"HighBlock_Outshot_Arch{i}",
            a + 0.42,
            c - 0.42,
            n1 - 0.90,
            n1,
            88.20,
            90.65,
            91.60,
            bay_w - 0.84,
            segs=5,
            mat=MAT_WALL,
            group=GROUP,
        )
        b.gbox(
            f"HighBlock_Outshot_Dark{i}",
            a + 0.46,
            c - 0.46,
            n1 - 0.94,
            n1 - 0.80,
            79.10,
            90.50,
            MAT_DARK,
            GROUP,
        )

    ocx, ocy = point((u0 + u1) / 2.0, (n0 + n1) / 2.0)
    b.hip_roof("HighBlock_Outshot_Roof", ocx, ocy, u1 - u0 + 0.30, n1 - n0 + 0.30, 91.60, 93.45, 1.8, 3.6, GALLERY_ANGLE, MAT_SLATE, GROUP)

    # 2. Far-right terminal crag turret (U = -64.5..-59.2, N = 21.0..27.6, parapet 91.8, hipped cap 95.8)
    tu0, tu1 = -64.50, -59.20
    tn0, tn1 = 21.00, 27.60
    b.gbox("HighBlock_CragTurret_Body", tu0, tu1, tn0, tn1, 46.00, 91.00, MAT_WALL, GROUP)
    b.gbox("HighBlock_CragTurret_Cornice", tu0 - 0.24, tu1 + 0.24, tn0 - 0.24, tn1 + 0.28, 90.55, 91.05, MAT_TRIM, GROUP)
    _battlements(b, "HighBlock_CragTurret_Par", tu0, tu1, tn1 - 0.55, tn1 + 0.12, 91.05, 91.85, pitch=1.32, width=0.72)
    tcx, tcy = point((tu0 + tu1) / 2.0, (tn0 + tn1) / 2.0)
    b.hip_roof("HighBlock_CragTurret_Cap", tcx, tcy, 4.40, 5.40, 91.45, 95.85, 1.6, 2.0, GALLERY_ANGLE, MAT_SLATE, GROUP)


def _build_needle(b):
    """Terminal needle tower at U=-47.65, N=26.20 reaching Z=130.55 (winter 4988, 94)."""
    cx, cy = point(DATUMS["needle_u"], DATUMS["needle_n"])

    # 1. Grounded structural shaft rising from inside Bay 5 up to corbelled balcony (Z=116.8)
    b.profile_tower(
        "HighNeedle_Shaft",
        cx,
        cy,
        [
            (64.00, 2.35, 2.35),
            (106.50, 2.35, 2.35),
            (107.20, 2.18, 2.18),
            (116.80, 2.15, 2.15),
        ],
        sides=16,
        yaw_deg=GALLERY_ANGLE,
        mat=MAT_WALL,
        group=GROUP,
    )
    # Recessed narrow lancet openings on the upper needle drum
    for k in range(6):
        a = math.radians(GALLERY_ANGLE + k * 60.0)
        wx = cx + 2.12 * math.cos(a)
        wy = cy + 2.12 * math.sin(a)
        b.box(f"HighNeedle_Slit_{k}", wx, wy, 0.20, 0.44, 110.20, 114.60, math.degrees(a), MAT_DARK, GROUP)

    # 2. Flared corbelled balcony / overhanging gallery (matches winter x=4922..5036, v=385..425)
    b.profile_tower(
        "HighNeedle_Balcony",
        cx,
        cy,
        [
            (116.75, 2.15, 2.15),
            (117.65, 2.75, 2.75),
            (118.40, 2.88, 2.88),
            (118.95, 2.88, 2.88),
        ],
        sides=16,
        yaw_deg=GALLERY_ANGLE,
        mat=MAT_TRIM,
        group=GROUP,
    )
    for k in range(12):
        a = math.radians(GALLERY_ANGLE + k * 30.0)
        bx = cx + 2.45 * math.cos(a)
        by = cy + 2.45 * math.sin(a)
        b.box(f"HighNeedle_Corbel_{k}", bx, by, 0.55, 0.24, 116.90, 118.10, math.degrees(a), MAT_TRIM, GROUP)
    # Parapet merlons around the flared gallery ring
    for k in range(8):
        a = math.radians(GALLERY_ANGLE + k * 45.0)
        mx = cx + 2.68 * math.cos(a)
        my = cy + 2.68 * math.sin(a)
        b.box(f"HighNeedle_ParM_{k}", mx, my, 0.36, 0.72, 118.90, 119.55, math.degrees(a), MAT_WALL, GROUP)

    # 3. Stepped-in slender octagonal lantern stage (Z=118.90..122.30, r=1.65 m)
    b.profile_tower(
        "HighNeedle_Lantern",
        cx,
        cy,
        [
            (118.85, 1.68, 1.68),
            (121.95, 1.62, 1.62),
            (122.30, 1.78, 1.78),
        ],
        sides=8,
        yaw_deg=GALLERY_ANGLE + 22.5,
        mat=MAT_WALL,
        group=GROUP,
    )
    for k in range(4):
        a = math.radians(GALLERY_ANGLE + 22.5 + k * 90.0)
        gx = cx + 1.58 * math.cos(a)
        gy = cy + 1.58 * math.sin(a)
        b.pyramid(f"HighNeedle_Gablet_{k}", gx, gy, 0.45, 0.45, 121.80, 123.60, sides=4, yaw_deg=math.degrees(a), mat=MAT_TRIM, group=GROUP)

    # 4. Tall slender octagonal slate needle spire reaching Z=130.55 (winter 4988, 94)
    b.pyramid(
        "HighNeedleCap",
        cx,
        cy,
        1.76,
        1.76,
        122.25,
        130.55,
        sides=8,
        yaw_deg=GALLERY_ANGLE + 22.5,
        mat=MAT_SLATE,
        group=GROUP,
    )


def build(b):
    """Build the right-hand block, lower crag outshot, and terminal needle."""
    _build_main_block(b)
    _build_lower_right_outshot(b)
    _build_needle(b)
