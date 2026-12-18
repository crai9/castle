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
):
    """Build a fortified circular/polygonal stone drum tower with corbelled machicolations & battlements."""
    cx, cy = xy(sc, dc)
    cx, cy = float(cx), float(cy)
    r_plinth = r_shaft + 0.35

    # Hold the shaft back until the lip to leave deep slots between brackets.
    b.profile_tower(
        f"{name}_Shaft",
        cx,
        cy,
        [
            (z_found, r_plinth + 0.18, r_plinth + 0.18),
            (50.00, r_plinth + 0.08, r_plinth + 0.08),
            (54.50, r_shaft, r_shaft),
            (z_corbel_bot, r_shaft, r_shaft),
            (z_parapet_bot - 0.29, r_shaft, r_shaft),
            (z_parapet_bot, r_crown, r_crown),
            (z_parapet_bot + 0.55, r_crown, r_crown),
        ],
        sides=sides,
        yaw_deg=VIEW_ANGLE,
        mat=MAT_WALL,
        group=group,
    )

    # Recessed stone deck inside the parapet ring (closes top cleanly below merlons)
    b.profile_tower(
        f"{name}_Deck",
        cx,
        cy,
        [(z_parapet_bot + 0.45, r_crown - 0.58, r_crown - 0.58), (z_parapet_bot + 0.65, r_crown - 0.58, r_crown - 0.58)],
        sides=sides,
        yaw_deg=VIEW_ANGLE,
        mat=MAT_PAVING,
        group=group,
    )

    # Dressed stone stringcourses at plinth top and machicolation lip
    b.profile_tower(
        f"{name}_CorbelLip",
        cx,
        cy,
        [(z_parapet_bot - 0.24, r_crown + 0.12, r_crown + 0.12), (z_parapet_bot + 0.08, r_crown + 0.12, r_crown + 0.12)],
        sides=sides,
        yaw_deg=VIEW_ANGLE,
        mat=MAT_TRIM,
        group=group,
    )

    # 2. Rhythmic corbel brackets ringing the underside of the overhang
    for j in range(n_corbels):
        ang = VIEW_ANGLE + j * (360.0 / n_corbels)
        rm = (r_shaft + r_crown) / 2
        bx, by = local_xy(cx, cy, rm, 0.0, ang)
        b.box(
            f"{name}_Corbel_{j}",
            bx,
            by,
            r_crown - r_shaft + 0.16,
            0.28,
            z_corbel_bot - 0.11,
            z_parapet_bot - 0.15,
            ang,
            MAT_TRIM,
            group,
        )

        # Narrow foot, wider bearing at the projecting course.
        b.box(f"{name}_Bearing_{j}", bx, by, r_crown - r_shaft + 0.22,
              0.40, z_parapet_bot - 0.43, z_parapet_bot - 0.22, ang, MAT_TRIM, group)

    # 3. Bold crenellated merlons with overhanging dressed coping stones
    merlon_base = z_parapet_bot + 0.48
    merlon_w = min(1.35, 2.0 * math.pi * (r_crown - 0.25) / n_merlons * 0.54)
    merlon_t = min(0.72, max(0.46, r_crown * 0.16))
    for j in range(n_merlons):
        ang = VIEW_ANGLE + (j + 0.5) * (360.0 / n_merlons)
        mx, my = local_xy(cx, cy, r_crown - merlon_t * 0.46, 0.0, ang)
        b.box(f"{name}_Merlon_{j}", mx, my, merlon_t, merlon_w, merlon_base, z_crown - 0.16, ang, MAT_WALL, group)
        b.box(
            f"{name}_MerlonCap_{j}",
            mx,
            my,
            merlon_t + 0.18,
            merlon_w + 0.18,
            z_crown - 0.18,
            z_crown,
            ang,
            MAT_TRIM,
            group,
        )

    # 4. Flush dark arrow slits / embrasures on visible outer faces
    for fi, ang_off in enumerate((-90.0, -52.0, -128.0)):
        ang = VIEW_ANGLE + ang_off
        wx, wy = local_xy(cx, cy, r_shaft - 0.05, 0.0, ang)
        for zi, (za, zb) in enumerate(slit_levels):
            b.box(f"{name}_Slit_{fi}_{zi}", wx, wy, 0.16, 0.44, za, zb, ang, MAT_DARK, group)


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
