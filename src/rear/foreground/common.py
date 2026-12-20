"""Shared coordinates, datums and fortification primitives for Pass 5.

Reuses Pass 3/4's closed-solid ShellBuilder and material roles, adding fortified
cylindrical drum battlements, corbelled machicolation rings, angled retaining/curtain
walls with crenellations, and multi-faceted rock crag helpers for the foreground
enclosure and right-hand descent.
"""

import math
import numpy as np

from ..mass import A, ANGLE as VIEW_ANGLE, FRAME, ROOT, VIEWS, hit, rect, sd, xy
from ..upper.common import (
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
from ..approach.common import (
    P4_DATUMS,
    sd_box,
    sd_chimney,
    sd_crow_stepped_gable,
    sd_gable,
    sd_hip_roof,
    sd_pointed_arch_spandrel,
)

DEST = ROOT / "build/study/pass5"

P5_DATUMS = {
    "shelf_z": 50.00,
    "enclosure_found_z": 38.00,  # Deep bedrock embedment under Z=50 shelf & edges
    "descent_found_z": 34.00,
    # Foreground enclosure (resolving Drum-Wall 1.16m gap, Return-Projection 0.16m gap, ChimneyGable 46mm pinch)
    "drum_s": -33.60,
    "drum_d": 173.00,
    "drum_crown_z": 70.00,  # Winter (2231, 1668)
    "front_wall_p0": (-30.80, 170.50),  # Embeds solidly into Drum right flank
    "front_wall_p1": (-6.60, 168.00),  # Embeds solidly into Projection left flank
    "projection_s0": -7.80,
    "projection_s1": -3.40,
    "projection_d0": 166.80,
    "projection_d1": 171.80,
    "projection_eave_z": 65.50,
    "projection_peak_z": 67.48,  # Winter (3015, 1755)
    "chimney_gable_s0": -23.50,
    "chimney_gable_s1": -11.50,
    "chimney_gable_d0": 172.00,  # ~1.8 m clear behind FrontWall back face (D~170.1)
    "chimney_gable_d1": 182.50,  # Ties cleanly into LowRoof
    "chimney_gable_eave_z": 66.70,
    "chimney_gable_ridge_z": 72.55,  # Winter (2680, 1599)
    "chimney_cap_z": 75.05,  # Winter (2680, 1530)
    "low_roof_s0": -35.20,  # Extends cleanly behind Drum to match winter x=2200..3235
    "low_roof_s1": 1.80,
    "low_roof_d0": 180.50,
    "low_roof_d1": 192.00,
    "low_roof_eave_z": 71.75,
    "low_roof_ridge_z": 76.55,
    "short_return_s0": -4.20,  # Embeds 0.8 m solidly into Projection right flank
    "short_return_s1": 10.50,
    "short_return_d0": 169.30,
    "short_return_d1": 172.60,
    "short_return_top_z": 66.95,
    # Lower right descent (unresolved 7.54 m drop to Pass 3 upper stair foot Z=56.44 kept open)
    "lower_steps_top_z": 48.90,
    "lower_steps_foot_z": 43.72,
    "lower_shelf_z": 48.90,
}


def local_xy(cx, cy, lx, ly, yaw_deg):
    a = math.radians(yaw_deg)
    c, s = math.cos(a), math.sin(a)
    return cx + lx * c - ly * s, cy + lx * s + ly * c


def _annular_ring(b, prefix, cx, cy, r_in, r_out, z0, z1, sides, yaw_deg, mat, group):
    """Build a closed hollow annular stone ring from `sides` watertight radial wedges."""
    a = np.arange(sides) * (2.0 * math.pi / sides) + math.radians(yaw_deg)
    ca, sa = np.cos(a), np.sin(a)
    for k in range(sides):
        kn = (k + 1) % sides
        ring = [
            (cx + r_in * ca[k], cy + r_in * sa[k]),
            (cx + r_out * ca[k], cy + r_out * sa[k]),
            (cx + r_out * ca[kn], cy + r_out * sa[kn]),
            (cx + r_in * ca[kn], cy + r_in * sa[kn]),
        ]
        b.loft(
            f"{prefix}_{k}",
            [(x, y, z0) for x, y in ring],
            [(x, y, z1) for x, y in ring],
            mat=mat,
            group=group,
        )


def crenellated_drum(
    b,
    name,
    sc,
    dc,
    r_shaft,
    r_crown,
    z_found,
    z_corbel_bot,
    z_parapet_bot,
    z_crown,
    sides=16,
    n_merlons=10,
    n_corbels=16,
    slit_levels=(),
    group="ForegroundEnclosure",
    *,
    corbel_style="stepped",
    recessed_walk=True,
    returned_coping=True,
    merlon_ratio=0.58,
    merlon_angle_off=0.0,
    crown_slit_levels=(),
    plinth_z=50.0,
    plinth_flare=0.36,
    parapet_h=None,
):
    """Build a fortified circular/polygonal stone drum tower with articulated corbels & battlements.

    corbel_style:
      - "stepped": 3-tier stepped tapered cantilevers with discrete dark recessed machicolation
        throats, varied bearings, and continuous outer lip (F1 main drum).
      - "solid_flare": smooth solid flared crown drum without open corbel teeth (F6 cluster turrets).
      - "shallow_ring": compact moulded collar with shallow 2-tier corbel ring (F2/F8 side drums).
    """
    cx, cy = xy(sc, dc)
    cx, cy = float(cx), float(cy)
    r_plinth = r_shaft + plinth_flare
    overhang = max(0.18, r_crown - r_shaft)
    parapet_t = min(0.76, max(0.42, r_crown * 0.145))
    r_inner = max(0.35, r_crown - parapet_t)
    p_h = parapet_h if parapet_h is not None else (0.58 if r_crown > 3.5 else 0.46)
    merlon_base = z_parapet_bot + p_h
    z_deck = (z_parapet_bot - 0.58) if (recessed_walk and r_crown > 3.5) else (
        (z_parapet_bot - 0.25) if (recessed_walk and r_crown > 2.0) else (z_parapet_bot + 0.10)
    )
    if recessed_walk and r_crown <= 2.0:
        z_deck = z_parapet_bot + 0.15

    # 1. Core shaft & lower battered plinth (embedded deeply to z_found)
    if corbel_style == "stepped":
        h_c = max(0.6, z_parapet_bot - z_corbel_bot)
        shaft_stages = [
            (z_found, r_plinth + 0.24, r_plinth + 0.24),
            (plinth_z, r_plinth + 0.08, r_plinth + 0.08),
            (plinth_z + 4.80, r_shaft, r_shaft),
            (z_corbel_bot + 0.12 * h_c, r_shaft, r_shaft),
            (z_corbel_bot + 0.40 * h_c, r_shaft + 0.15 * overhang, r_shaft + 0.15 * overhang),
            (z_parapet_bot - 0.24, r_shaft + 0.18 * overhang, r_shaft + 0.18 * overhang),
            (z_parapet_bot - 0.02, r_crown - 0.04, r_crown - 0.04),
        ]
        # Stop solid core at z_parapet_bot - 0.02 or z_deck? To create a real recessed walk
        # inside the parapet ring while closing the throat ceiling beneath the overhang,
        # keep the central core recessed at z_deck and build the overhang ring around it.
        if recessed_walk:
            core_top = min(z_deck, z_parapet_bot - 0.28)
            shaft_stages = [
                (z_found, r_plinth + 0.24, r_plinth + 0.24),
                (plinth_z, r_plinth + 0.08, r_plinth + 0.08),
                (plinth_z + 4.80, r_shaft, r_shaft),
                (min(core_top, z_corbel_bot), r_shaft, r_shaft),
                (core_top, r_shaft + 0.12 * overhang, r_shaft + 0.12 * overhang),
            ]
    elif corbel_style == "solid_flare":
        h_c = max(0.4, z_parapet_bot - z_corbel_bot)
        core_top = z_deck if recessed_walk else merlon_base
        shaft_stages = [
            (z_found, r_plinth + 0.20, r_plinth + 0.20),
            (plinth_z, r_plinth + 0.06, r_plinth + 0.06),
            (plinth_z + 4.20, r_shaft, r_shaft),
            (z_corbel_bot, r_shaft, r_shaft),
            (z_corbel_bot + 0.45 * h_c, r_shaft + 0.48 * overhang, r_shaft + 0.48 * overhang),
            (min(core_top, z_parapet_bot), r_crown, r_crown),
        ]
        if core_top > z_parapet_bot:
            shaft_stages.append((core_top, r_crown, r_crown))
    else:  # shallow_ring
        h_c = max(0.4, z_parapet_bot - z_corbel_bot)
        core_top = z_deck if recessed_walk else merlon_base
        shaft_stages = [
            (z_found, r_plinth + 0.20, r_plinth + 0.20),
            (plinth_z, r_plinth + 0.06, r_plinth + 0.06),
            (plinth_z + 4.40, r_shaft, r_shaft),
            (z_corbel_bot, r_shaft, r_shaft),
            (min(core_top, z_parapet_bot - 0.15), r_shaft + 0.30 * overhang, r_shaft + 0.30 * overhang),
        ]
        if core_top > z_parapet_bot - 0.15:
            shaft_stages.append((core_top, r_crown, r_crown))

    # Ensure strictly increasing z in shaft_stages
    clean_stages = [shaft_stages[0]]
    for z, rx, ry in shaft_stages[1:]:
        if z > clean_stages[-1][0] + 0.02:
            clean_stages.append((z, rx, ry))
    b.profile_tower(
        f"{name}_Shaft",
        cx,
        cy,
        clean_stages,
        sides=sides,
        yaw_deg=VIEW_ANGLE,
        mat=MAT_WALL,
        group=group,
    )

    # 2. Recessed stone deck & annular parapet wall ring (genuine recessed parapet walk)
    if recessed_walk:
        # Close the upper shaft throat wall cleanly up to z_parapet_bot around the recessed deck
        if corbel_style == "stepped":
            _annular_ring(
                b,
                f"{name}_ThroatCore",
                cx,
                cy,
                max(0.3, r_inner - 0.18),
                r_shaft + 0.18 * overhang,
                clean_stages[-1][0] - 0.06,
                z_parapet_bot - 0.18,
                sides,
                VIEW_ANGLE,
                MAT_WALL,
                group,
            )
            # Continuous soffit slab under the parapet wall tying shaft to outer lip
            _annular_ring(
                b,
                f"{name}_Soffit",
                cx,
                cy,
                max(0.3, r_inner - 0.18),
                r_crown,
                z_parapet_bot - 0.22,
                z_parapet_bot + 0.04,
                sides,
                VIEW_ANGLE,
                MAT_WALL,
                group,
            )
        elif corbel_style == "shallow_ring":
            _annular_ring(
                b,
                f"{name}_Soffit",
                cx,
                cy,
                max(0.3, r_inner - 0.14),
                r_crown,
                clean_stages[-1][0] - 0.06,
                z_parapet_bot + 0.04,
                sides,
                VIEW_ANGLE,
                MAT_WALL,
                group,
            )

        # Recessed paving deck floor (radius strictly inside corbel bearing inner radius, non-coplanar top)
        deck_r = min(r_inner + 0.02, clean_stages[-1][1] + 0.02)
        b.profile_tower(
            f"{name}_Deck",
            cx,
            cy,
            [(z_deck - 0.12, deck_r, deck_r), (z_deck + 0.06, deck_r, deck_r)],
            sides=sides,
            yaw_deg=VIEW_ANGLE,
            mat=MAT_PAVING,
            group=group,
        )
        # Inner fighting banquette / walk step around the recessed perimeter (on larger drums)
        if r_inner > 1.85:
            bench_in = max(0.8, r_inner - 0.78)
            _annular_ring(
                b,
                f"{name}_WalkBench",
                cx,
                cy,
                bench_in,
                r_inner + 0.06,
                z_deck + 0.04,
                z_deck + 0.42,
                sides,
                VIEW_ANGLE,
                MAT_PAVING,
                group,
            )
        # Hollow annular parapet breastwork wall rising to crenel sill
        wall_bot = z_parapet_bot - 0.04 if corbel_style != "solid_flare" else (z_deck - 0.06)
        _annular_ring(
            b,
            f"{name}_ParapetWall",
            cx,
            cy,
            r_inner,
            r_crown,
            wall_bot,
            merlon_base,
            sides,
            VIEW_ANGLE,
            MAT_WALL,
            group,
        )
        # Continuous returned crenel sill coping around the breastwork top
        if returned_coping:
            _annular_ring(
                b,
                f"{name}_SillCoping",
                cx,
                cy,
                max(0.25, r_inner - 0.06),
                r_crown + 0.07,
                merlon_base - 0.03,
                merlon_base + 0.08,
                sides,
                VIEW_ANGLE,
                MAT_TRIM,
                group,
            )
    else:
        b.profile_tower(
            f"{name}_Deck",
            cx,
            cy,
            [(z_parapet_bot + 0.40, r_inner, r_inner), (z_parapet_bot + 0.58, r_inner, r_inner)],
            sides=sides,
            yaw_deg=VIEW_ANGLE,
            mat=MAT_PAVING,
            group=group,
        )

    # 3. Continuous overhanging outer lip / cornice ring
    lip_h = 0.28 if r_crown > 3.5 else 0.22
    lip_out = 0.14 if r_crown > 3.5 else 0.10
    if corbel_style == "solid_flare":
        b.profile_tower(
            f"{name}_CorbelLip",
            cx,
            cy,
            [
                (z_parapet_bot - 0.18, r_crown - 0.06, r_crown - 0.06),
                (z_parapet_bot - 0.04, r_crown + lip_out, r_crown + lip_out),
                (z_parapet_bot + 0.10, r_crown + lip_out, r_crown + lip_out),
                (z_parapet_bot + 0.16, r_crown + 0.02, r_crown + 0.02),
            ],
            sides=sides,
            yaw_deg=VIEW_ANGLE,
            mat=MAT_TRIM,
            group=group,
        )
    else:
        b.profile_tower(
            f"{name}_CorbelLip",
            cx,
            cy,
            [
                (z_parapet_bot - lip_h, r_crown - 0.06, r_crown - 0.06),
                (z_parapet_bot - lip_h * 0.45, r_crown + lip_out, r_crown + lip_out),
                (z_parapet_bot + 0.05, r_crown + lip_out, r_crown + lip_out),
                (z_parapet_bot + 0.11, r_crown + 0.02, r_crown + 0.02),
            ],
            sides=sides,
            yaw_deg=VIEW_ANGLE,
            mat=MAT_TRIM,
            group=group,
        )

    # 4. Corbel undersides (style-dependent: stepped tapered cantilevers vs shallow ring vs none)
    if corbel_style == "stepped" and n_corbels > 0:
        h_c = max(0.6, (z_parapet_bot - lip_h + 0.04) - z_corbel_bot)
        pitch = 2.0 * math.pi * ((r_shaft + r_crown) * 0.5) / n_corbels
        w_base = min(0.36, pitch * 0.42)
        for j in range(n_corbels):
            ang = VIEW_ANGLE + j * (360.0 / n_corbels)
            # Subtle rhythmic variation in bearing width and foot depth so it reads as hand-laid masonry
            var = ((j * 7) % 3 - 1) * 0.022
            z0_j = z_corbel_bot + ((j * 5) % 3 - 1) * 0.035

            # Tier 1: tapered lower foot emerging from shaft
            r_in1 = r_shaft - 0.14
            r_out1 = r_shaft + 0.42 * overhang
            z1a, z1b = z0_j, z_corbel_bot + 0.40 * h_c
            w1 = max(0.18, w_base * 0.72 + var)
            bx1, by1 = local_xy(cx, cy, (r_in1 + r_out1) * 0.5, 0.0, ang)
            b.box(f"{name}_CorbelLo_{j}", bx1, by1, r_out1 - r_in1, w1, z1a, z1b, ang, MAT_TRIM, group)

            # Tier 2: middle projecting cantilever step
            r_in2 = r_shaft - 0.10
            r_out2 = r_shaft + 0.74 * overhang
            z2a, z2b = z1b - 0.06, z_corbel_bot + 0.72 * h_c
            w2 = max(0.22, w_base * 0.88 + var)
            bx2, by2 = local_xy(cx, cy, (r_in2 + r_out2) * 0.5, 0.0, ang)
            b.box(f"{name}_CorbelMid_{j}", bx2, by2, r_out2 - r_in2, w2, z2a, z2b, ang, MAT_TRIM, group)

            # Tier 3: upper bearing head supporting the continuous outer lip
            r_in3 = r_shaft - 0.06
            r_out3 = r_crown + 0.05 + (0.02 if j % 2 else 0.0)
            z3a, z3b = z2b - 0.06, z_parapet_bot - lip_h + 0.06
            w3 = min(pitch * 0.54, max(0.26, w_base * 1.14 + var * 1.4))
            bx3, by3 = local_xy(cx, cy, (r_in3 + r_out3) * 0.5, 0.0, ang)
            b.box(f"{name}_CorbelHi_{j}", bx3, by3, r_out3 - r_in3, w3, z3a, z3b, ang, MAT_TRIM, group)

            # Discrete dark recessed machicolation throat tucked strictly between adjacent brackets
            ang_gap = VIEW_ANGLE + (j + 0.5) * (360.0 / n_corbels)
            gap_w = max(0.16, min(pitch - w3 - 0.08, pitch * 0.40))
            r_th = r_shaft + 0.22 * overhang
            tx, ty = local_xy(cx, cy, r_th, 0.0, ang_gap)
            b.box(
                f"{name}_Throat_Slit_{j}",
                tx,
                ty,
                max(0.12, 0.22 * overhang),
                gap_w,
                z_corbel_bot + 0.58 * h_c,
                z_parapet_bot - lip_h + 0.02,
                ang_gap,
                MAT_DARK,
                group,
            )
    elif corbel_style == "shallow_ring" and n_corbels > 0:
        h_c = max(0.35, (z_parapet_bot - lip_h + 0.04) - z_corbel_bot)
        pitch = 2.0 * math.pi * ((r_shaft + r_crown) * 0.5) / n_corbels
        w_base = min(0.30, pitch * 0.44)
        for j in range(n_corbels):
            ang = VIEW_ANGLE + j * (360.0 / n_corbels)
            # Two compact stepped courses directly beneath the moulded lip
            r_in1, r_out1 = r_shaft - 0.08, r_shaft + 0.56 * overhang
            bx1, by1 = local_xy(cx, cy, (r_in1 + r_out1) * 0.5, 0.0, ang)
            b.box(
                f"{name}_CorbelLo_{j}",
                bx1,
                by1,
                r_out1 - r_in1,
                w_base * 0.80,
                z_corbel_bot,
                z_corbel_bot + 0.52 * h_c,
                ang,
                MAT_TRIM,
                group,
            )
            r_in2, r_out2 = r_shaft - 0.02, r_crown + 0.03
            bx2, by2 = local_xy(cx, cy, (r_in2 + r_out2) * 0.5, 0.0, ang)
            b.box(
                f"{name}_CorbelHi_{j}",
                bx2,
                by2,
                r_out2 - r_in2,
                w_base * 1.06,
                z_corbel_bot + 0.44 * h_c,
                z_parapet_bot - lip_h + 0.02,
                ang,
                MAT_TRIM,
                group,
            )

    # 5. Crenellated merlons with finer bevelled caps and returned side coping stones
    merlon_w = min(1.52, 2.0 * math.pi * (r_crown - parapet_t * 0.45) / n_merlons * merlon_ratio)
    merlon_t = parapet_t
    cap_h = 0.13 if r_crown > 3.5 else 0.11
    for j in range(n_merlons):
        ang = VIEW_ANGLE + merlon_angle_off + (j + 0.5) * (360.0 / n_merlons)
        mx, my = local_xy(cx, cy, r_crown - merlon_t * 0.50, 0.0, ang)
        b.box(
            f"{name}_Merlon_{j}",
            mx,
            my,
            merlon_t,
            merlon_w,
            merlon_base - 0.02,
            z_crown - cap_h,
            ang,
            MAT_WALL,
            group,
        )
        # Finer stepped coping cap: lower drip overhang + slightly inset bevelled top saddle
        b.box(
            f"{name}_MerlonCap_{j}",
            mx,
            my,
            merlon_t + 0.14,
            merlon_w + 0.14,
            z_crown - cap_h - 0.01,
            z_crown - cap_h * 0.42,
            ang,
            MAT_TRIM,
            group,
        )
        b.box(
            f"{name}_MerlonCapTop_{j}",
            mx,
            my,
            merlon_t + 0.04,
            merlon_w + 0.04,
            z_crown - cap_h * 0.46,
            z_crown,
            ang,
            MAT_TRIM,
            group,
        )
        if returned_coping:
            # Returned vertical cheek stones framing both embrasure edges of the merlon
            for side_sign, tag in ((-1, "L"), (1, "R")):
                rx, ry = local_xy(
                    cx,
                    cy,
                    r_crown - merlon_t * 0.50,
                    side_sign * (merlon_w * 0.50 + 0.02),
                    ang,
                )
                b.box(
                    f"{name}_MerlonRet{tag}_{j}",
                    rx,
                    ry,
                    merlon_t + 0.06,
                    0.09,
                    merlon_base + 0.05,
                    z_crown - cap_h + 0.01,
                    ang,
                    MAT_TRIM,
                    group,
                )

    # 6. Recessed narrow slits on shaft and optional upper crown drum
    for fi, ang_off in enumerate((-90.0, -52.0, -128.0)):
        ang = VIEW_ANGLE + ang_off
        wx, wy = local_xy(cx, cy, r_shaft - 0.06, 0.0, ang)
        for zi, (za, zb) in enumerate(slit_levels):
            b.box(f"{name}_Slit_{fi}_{zi}", wx, wy, 0.16, 0.30, za, zb, ang, MAT_DARK, group)
            # Subtle stone sill & head frame for real architectural depth
            fx, fy = local_xy(cx, cy, r_shaft - 0.01, 0.0, ang)
            b.box(f"{name}_SlitSill_{fi}_{zi}", fx, fy, 0.22, 0.44, za - 0.09, za + 0.02, ang, MAT_TRIM, group)
            b.box(f"{name}_SlitHead_{fi}_{zi}", fx, fy, 0.20, 0.42, zb - 0.02, zb + 0.09, ang, MAT_TRIM, group)

    for fi, ang_off in enumerate((-108.0, -72.0, -142.0, -38.0)):
        ang = VIEW_ANGLE + ang_off
        wx, wy = local_xy(cx, cy, r_crown - 0.04, 0.0, ang)
        for zi, (za, zb) in enumerate(crown_slit_levels):
            b.box(f"{name}_Crown_Slit_{fi}_{zi}", wx, wy, 0.14, 0.18, za, zb, ang, MAT_DARK, group)


def rock_crag(b, name, sc, dc, rx, ry, z_bed, z_mid, z_peak, yaw_off=0.0, mat=MAT_CRAG, group="LowerDescent"):
    """Sculpted multi-faceted stratified rock outcrop (closed outward solid)."""
    cx, cy = xy(sc, dc)
    angles = np.deg2rad([0, 44, 96, 150, 204, 258, 312])
    rmult = [1.06, 0.88, 1.12, 0.90, 1.08, 0.84, 0.96]
    rot = np.deg2rad(VIEW_ANGLE + yaw_off)
    c, s = np.cos(rot), np.sin(rot)
    rmat = np.array([[c, s], [-s, c]])

    def ring(scale, z_val, z_jit):
        pts = []
        for idx, (ang, m) in enumerate(zip(angles, rmult)):
            lx = np.cos(ang) * rx * m * scale
            ly = np.sin(ang) * ry * m * scale
            wx, wy = np.array([cx, cy]) + np.array([lx, ly]) @ rmat
            pts.append((float(wx), float(wy), float(z_val + z_jit[idx])))
        return pts

    r0 = ring(1.38, z_bed, [0.0] * 7)
    r1 = ring(0.96, z_mid, [0.7, -1.0, 1.1, -0.6, 0.8, -0.9, 0.4])
    r2 = ring(0.45, z_peak, [0.5, -0.6, 0.7, -0.3, 0.4, -0.5, 0.2])
    b.loft_chain(name, [r0, r1, r2], mat=mat, group=group)
