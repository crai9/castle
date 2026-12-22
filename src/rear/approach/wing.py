"""True-scale east wing, fitted cliff plinths, stepped connecting gallery and hillside integration.

Replaces the provisional 0.812 lawn-centred scaling and raw rectangular underbuild boxes
with plumb, level, metre-scale Gothic architecture anchored to the south-east cliff promontory:
- STR_EastConicalTower & STR_EastSpireTower: fitted 24-sided circular and 8-sided octagonal
  battered plinths embedded into sculpted bedrock crags (zero protruding square corners).
- STR_EastGothicWing: fitted -17 deg battered basement with stepped cliff buttresses and blind
  relieving arches, full-scale south and north Gothic facades, unified cross-gable roof and
  a roofed two-stage stepped connecting gallery tying back into P4_EastWingReturn strictly
  behind WestCone & InnerCone (zero protrusion left of WestCone in A or B, zero sky loss above
  v=190 in below.png, full doorway clearance and courtyard enclosure).
- STUDY_Skyline_EastRange & STUDY_Skyline_EastLanterns (east half): rebuilt from 1:1 metric
  profiles with regenerated 189 x 300 mm split slates and world-metre 21/6 m stone UVs.
"""

from math import atan2, cos, hypot, pi, radians, sin

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

try:
    from greybox import promoted_layout as pl
except ImportError:
    from src.greybox import promoted_layout as pl
from study import surfaces
from study.masonry import Block, Face, LEAD, PANE, SLATE, TRIM, WALL, corbels, radial
from study.skyline import lead_spire

# Explicit world-metre architectural datums shared with the promoted greybox.
FLOOR_Z = pl.EAST_FLOOR_Z
PLINTH_MID_Z = pl.EAST_PLINTH_MID_Z
FOOTING_Z = pl.EAST_FOOTING_Z

WING_XY = pl.EAST_WING_XY
WING_YAW = pl.EAST_WING_YAW_RAD
WING_HALF_L = pl.EAST_WING_HALF_L
WING_HALF_W = pl.EAST_WING_HALF_W
WING_EAVE = pl.EAST_WING_EAVE_Z
WING_RIDGE = pl.EAST_WING_RIDGE_Z

CROSS_U = pl.EAST_CROSS_U
CROSS_HALF_U = pl.EAST_CROSS_HALF_U
CROSS_HALF_V = pl.EAST_CROSS_HALF_V
CROSS_EAVE = pl.EAST_CROSS_EAVE_Z
CROSS_PEAK = pl.EAST_CROSS_PEAK_Z

BAY_US = (-4.55, -1.46, 1.62, 4.71, 7.79)  # 5 bays at 3.09 m pitch

CONICAL_XY = pl.EAST_CONICAL_XY
CONICAL_EAVE = pl.EAST_CONICAL_EAVE_Z
CONICAL_PEAK = pl.EAST_CONICAL_PEAK_Z

SPIRE_XY = pl.EAST_SPIRE_XY
SPIRE_SHAFT_TOP = pl.EAST_SPIRE_SHAFT_TOP_Z
SPIRE_EAVE = pl.EAST_SPIRE_EAVE_Z
SPIRE_PEAK = pl.EAST_SPIRE_PEAK_Z

# Stepped Gothic connecting gallery centreline stations (world XY, hidden behind WestCone).
LINK_LOWER_A = pl.EAST_LINK_LOWER["pa"]
LINK_LOWER_B = pl.EAST_LINK_LOWER["pb"]
LINK_UPPER_A = pl.EAST_LINK_UPPER["pa"]
LINK_UPPER_B = pl.EAST_LINK_UPPER["pb"]

OAK = "STUDY_Hall_Oak"
FLAGS = "MAT_Greybox_Paving"


def _world_pt(u, v, z):
    c, s = cos(WING_YAW), sin(WING_YAW)
    return WING_XY[0] + u * c - v * s, WING_XY[1] + u * s + v * c, z


def _battered_rect(b, u0, u1, v0, v1, z0, z1, flare0, flare1, mat=WALL):
    """Closed battered rectangular frustum in the wing's local (u, v, z) frame."""
    lo = [
        (u0 - flare0, v0 - flare0, z0),
        (u1 + flare0, v0 - flare0, z0),
        (u1 + flare0, v1 + flare0, z0),
        (u0 - flare0, v1 + flare0, z0),
    ]
    hi = [
        (u0 - flare1, v0 - flare1, z1),
        (u1 + flare1, v0 - flare1, z1),
        (u1 + flare1, v1 + flare1, z1),
        (u0 - flare1, v1 + flare1, z1),
    ]
    b.loft(lo, hi, mat)


def _add_oak_door(face, u_mid, sill_z, width=1.60, height=3.00, depth=0.0):
    """Full-scale Gothic oak doorway (>= 1.40 x 2.60 m) with jambs, hood and threshold."""
    spring = sill_z + height - 0.65
    # Recessed oak door leaf & planks
    face.box(u_mid, width, sill_z, sill_z + height - 0.12, depth - 0.28, depth - 0.12, OAK)
    n_planks = 8
    pw = width / n_planks
    for k in range(n_planks):
        pu = u_mid - width / 2 + (k + 0.5) * pw
        face.box(pu, pw - 0.015, sill_z + 0.03, sill_z + height - 0.18, depth - 0.13, depth - 0.08, OAK)
    # Iron strap hinges
    for hz in (sill_z + 0.55, sill_z + 1.55, sill_z + 2.25):
        face.box(u_mid, width * 0.88, hz, hz + 0.085, depth - 0.09, depth - 0.05, LEAD)
    # Dressed stone jambs, threshold step, imposts and pointed hood mould
    t = 0.22
    for side in (-1, 1):
        jx = u_mid + side * (width / 2 + t / 2)
        face.box(jx, t, sill_z - 0.06, spring, depth - 0.30, depth + 0.22, TRIM)
        face.box(jx, t * 1.4, spring - 0.16, spring + 0.06, depth - 0.26, depth + 0.28, TRIM)
        face.box(jx, t * 1.4, sill_z - 0.06, sill_z + 0.28, depth - 0.26, depth + 0.28, TRIM)
    face.hood(u_mid, width, spring, 0.72, 0.22, depth - 0.28, depth + 0.24, TRIM)
    face.hood(u_mid, width + 0.36, spring, 0.90, 0.11, depth - 0.04, depth + 0.32, TRIM)
    face.box(u_mid, width + 0.70, sill_z - 0.18, sill_z + 0.02, depth - 0.35, depth + 0.55, FLAGS)


def _spire_finial(b, x, y, apex, eave, r, sides, phase=0.0, tip_h=0.92):
    """Full-scale folded lead hips and finial seated cleanly within the below.png skyline."""
    for f in radial(b, x, y, 0.0, sides, phase * sides / (2 * pi)):
        b.loft_chain(
            [
                [
                    f.point(u, radius + d, h)
                    for u, d in ((-0.042, -0.07), (0.042, -0.07), (0.036, 0.036), (-0.036, 0.036))
                ]
                for radius, h in ((r, eave), (r * 0.05, apex - (apex - eave) * 0.05))
            ],
            LEAD,
        )
    s = tip_h / 1.14
    for lo, hi, a, c in (
        (-0.68 * s, -0.14 * s, 0.09, 0.055),
        (-0.15 * s, 0.02 * s, 0.065, 0.075),
        (0.0, 0.18 * s, 0.070, 0.038),
        (0.17 * s, tip_h, 0.038, 0.0),
    ):
        b.add_cylinder(x, y, apex + lo, apex + hi, a, c, 10, mat=LEAD)


def _build_conical_tower(shell, detail):
    """STR_EastConicalTower: fitted 24-sided battered plinth, shaft, cone and 1:1 dressings."""
    cx, cy = CONICAL_XY
    r_base = 3.15
    r_top = 2.39
    r_eave = 2.60

    # 1. Fitted 24-sided circular battered plinth (zero protruding square corners)
    shell.add_cylinder(cx, cy, FOOTING_Z, PLINTH_MID_Z, 4.14, 3.68, 24, mat=WALL)
    shell.add_cylinder(cx, cy, PLINTH_MID_Z - 0.14, PLINTH_MID_Z + 0.24, 3.82, 3.72, 24, mat=TRIM)
    shell.add_cylinder(cx, cy, PLINTH_MID_Z, FLOOR_Z, 3.62, 3.38, 24, mat=WALL)
    shell.add_cylinder(cx, cy, FLOOR_Z - 0.24, FLOOR_Z + 0.18, 3.52, 3.32, 24, mat=TRIM)

    # 2. Tapered 24-sided shaft, cornice collar and steep conical slate roof
    shell.add_cylinder(cx, cy, FLOOR_Z, CONICAL_EAVE - 0.82, r_base, r_top, 24, mat=WALL)
    shell.add_cylinder(cx, cy, CONICAL_EAVE - 0.84, CONICAL_EAVE, r_top + 0.20, r_eave + 0.02, 24, mat=TRIM)
    shell.add_cylinder(cx, cy, CONICAL_EAVE, CONICAL_PEAK, r_eave, 0.0, 24, mat=SLATE)

    # 3. Full-scale 1:1 metric dressings in STUDY_Skyline_EastLanterns
    slope = (r_base - r_top) / (CONICAL_EAVE - 0.82 - FLOOR_Z)

    def radius_at(z):
        return r_top + slope * max(0.0, (CONICAL_EAVE - 0.82) - z)

    for lo, hi, width, trim_w, count in (
        (4.10, 1.35, 0.72, 0.120, 8),
        (9.20, 6.90, 0.48, 0.095, 8),
        (14.60, 12.10, 0.44, 0.085, 4),
    ):
        sill = CONICAL_EAVE - lo
        top = CONICAL_EAVE - hi
        mid_r = radius_at(0.5 * (sill + top)) - (0.012 if lo < 6.0 else 0.024)
        for f in radial(detail, cx, cy, 0.0, count):
            f.light(0.0, width, sill, top, trim=trim_w, depth=mid_r)

    for level in (CONICAL_EAVE - 5.20, CONICAL_EAVE - 1.05, FLOOR_Z + 9.50):
        detail.add_cylinder(cx, cy, level, level + 0.20, radius_at(level) + 0.02, segments=24, mat=TRIM)

    corbels(detail, cx, cy, r_top - 0.07, CONICAL_EAVE - 0.34, 20, 0.28)
    for f in radial(detail, cx, cy, r_top - 0.05, 8, 0.5):
        f.box(0.0, 0.22, CONICAL_EAVE - 5.10, CONICAL_EAVE - 0.88, -0.22, 0.14)
        f.box(0.0, 0.30, CONICAL_EAVE - 1.45, CONICAL_EAVE - 0.84, -0.22, 0.17)
    _spire_finial(detail, cx, cy, CONICAL_PEAK, CONICAL_EAVE - 0.14, r_eave - 0.03, 12, 0.0, tip_h=0.58)


def _build_spire_tower(shell, detail):
    """STR_EastSpireTower: fitted 8-sided battered plinth, shaft, octagonal lantern & spire."""
    cx, cy = SPIRE_XY
    phase = pi / 8
    r_base = 3.70
    r_top = 2.64
    r_lantern = 2.28
    r_spire = 2.48

    # 1. Fitted 8-sided octagonal battered plinth (zero protruding square corners)
    shell.add_cylinder(cx, cy, FOOTING_Z, PLINTH_MID_Z, 4.70, 4.20, 8, phase, WALL)
    shell.add_cylinder(cx, cy, PLINTH_MID_Z - 0.15, PLINTH_MID_Z + 0.25, 4.36, 4.24, 8, phase, TRIM)
    shell.add_cylinder(cx, cy, PLINTH_MID_Z, FLOOR_Z, 4.14, 3.88, 8, phase, WALL)
    shell.add_cylinder(cx, cy, FLOOR_Z - 0.24, FLOOR_Z + 0.18, 4.02, 3.80, 8, phase, TRIM)

    # 2. Tapered octagonal shaft, gallery cornice, lantern cupola drum and steep spire
    shell.add_cylinder(cx, cy, FLOOR_Z, SPIRE_SHAFT_TOP - 0.60, r_base, r_top, 8, phase, WALL)
    shell.add_cylinder(cx, cy, SPIRE_SHAFT_TOP - 0.72, SPIRE_SHAFT_TOP + 0.16, r_top + 0.22, r_top + 0.24, 8, phase, TRIM)
    shell.add_cylinder(cx, cy, SPIRE_SHAFT_TOP + 0.14, SPIRE_EAVE - 0.62, r_lantern + 0.06, r_lantern, 8, phase, TRIM)
    shell.add_cylinder(cx, cy, SPIRE_EAVE - 0.66, SPIRE_EAVE + 0.02, r_spire + 0.04, r_spire + 0.04, 8, phase, TRIM)
    shell.add_cylinder(cx, cy, SPIRE_EAVE, SPIRE_PEAK, r_spire, 0.0, 8, phase, SLATE)

    # 3. Full-scale 1:1 metric dressings in STUDY_Skyline_EastLanterns
    slope = (r_base - r_top) / (SPIRE_SHAFT_TOP - 0.60 - FLOOR_Z)
    apothem = cos(pi / 8)

    def radius_at(z):
        return r_top + slope * max(0.0, (SPIRE_SHAFT_TOP - 0.60) - z)

    for lo, hi, width, trim_w, count in (
        (4.15, 1.35, 0.72, 0.125, 8),
        (9.20, 6.80, 0.48, 0.105, 8),
        (14.50, 11.95, 0.46, 0.110, 4),
    ):
        sill = SPIRE_SHAFT_TOP - lo
        top = SPIRE_SHAFT_TOP - hi
        depth = radius_at(0.5 * (sill + top)) * apothem - 0.008
        for f in radial(detail, cx, cy, 0.0, count):
            f.light(0.0, width, sill, top, trim=trim_w, depth=depth)

    for level in (SPIRE_SHAFT_TOP - 5.15, SPIRE_SHAFT_TOP - 0.95, FLOOR_Z + 10.2):
        detail.add_cylinder(
            cx, cy, level, level + 0.20, radius_at(level) + 0.05, segments=8, phase_rad=phase, mat=TRIM
        )
    corbels(detail, cx, cy, r_top * apothem - 0.08, SPIRE_SHAFT_TOP - 0.28, 22, 0.28)

    # Full-scale arched octagonal lantern arcade & corner spirelets seated inside gallery lip
    lan_face = (r_lantern + 0.03) * apothem + 0.005
    for f in radial(detail, cx, cy, lan_face, 8):
        f.light(0.0, 0.72, SPIRE_SHAFT_TOP + 0.45, SPIRE_EAVE - 0.84, trim=0.125)
        f.hood(0.0, 1.12, SPIRE_EAVE - 1.38, 1.94, 0.125, -0.14, 0.15)
        f.box(0.78, 0.15, SPIRE_SHAFT_TOP + 0.30, SPIRE_EAVE - 0.12, -0.16, 0.14)
        px, py, _ = f.point(0.76, 0.04, 0.0)
        detail.add_cylinder(px, py, SPIRE_EAVE - 0.18, SPIRE_EAVE + 0.72, 0.15, 0.022, 6, mat=TRIM)

    _spire_finial(detail, cx, cy, SPIRE_PEAK, SPIRE_EAVE - 0.14, r_spire - 0.04, 8, phase, tip_h=0.42)


def _build_wing_and_connecting_gallery(shell, detail):
    """STR_EastGothicWing + STUDY_Skyline_EastRange: fitted cliff basement, hall, gables & link."""
    # === A. Main 5-bay Gothic Hall & West Cross-Gable (in local u, v, z frame) ===
    # 1. Fitted battered cliff basement (strictly aligned to -17 deg footprint)
    _battered_rect(shell, -WING_HALF_L, WING_HALF_L, -WING_HALF_W, WING_HALF_W, FOOTING_Z, PLINTH_MID_Z, 0.56, 0.32, WALL)
    _battered_rect(shell, -WING_HALF_L, WING_HALF_L, -WING_HALF_W, WING_HALF_W, PLINTH_MID_Z - 0.16, PLINTH_MID_Z + 0.24, 0.50, 0.42, TRIM)
    _battered_rect(shell, -WING_HALF_L, WING_HALF_L, -WING_HALF_W, WING_HALF_W, PLINTH_MID_Z, FLOOR_Z, 0.30, 0.08, WALL)
    _battered_rect(shell, -WING_HALF_L, WING_HALF_L, -WING_HALF_W, WING_HALF_W, FLOOR_Z - 0.28, FLOOR_Z + 0.14, 0.36, 0.24, TRIM)

    # Cross-gable fitted battered plinth
    cg_u0, cg_u1 = CROSS_U - CROSS_HALF_U, CROSS_U + CROSS_HALF_U
    _battered_rect(shell, cg_u0, cg_u1, -CROSS_HALF_V, CROSS_HALF_V, FOOTING_Z, PLINTH_MID_Z, 0.56, 0.32, WALL)
    _battered_rect(shell, cg_u0, cg_u1, -CROSS_HALF_V, CROSS_HALF_V, PLINTH_MID_Z - 0.16, PLINTH_MID_Z + 0.24, 0.50, 0.42, TRIM)
    _battered_rect(shell, cg_u0, cg_u1, -CROSS_HALF_V, CROSS_HALF_V, PLINTH_MID_Z, FLOOR_Z, 0.30, 0.08, WALL)
    _battered_rect(shell, cg_u0, cg_u1, -CROSS_HALF_V, CROSS_HALF_V, FLOOR_Z - 0.28, FLOOR_Z + 0.14, 0.36, 0.24, TRIM)

    # 2. Main hall masonry box & pitched slate roof deck
    shell.add_box(-WING_HALF_L, WING_HALF_L, -WING_HALF_W, WING_HALF_W, FLOOR_Z, WING_EAVE, WALL)
    shell.add_gable_roof(
        -WING_HALF_L,
        WING_HALF_L,
        -WING_HALF_W - 0.18,
        WING_HALF_W + 0.18,
        WING_EAVE,
        WING_RIDGE,
        ridge_axis="X",
        mat=SLATE,
    )

    # 3. West cross-gable masonry box & steep slate cross-roof deck
    shell.add_box(cg_u0, cg_u1, -CROSS_HALF_V, CROSS_HALF_V, FLOOR_Z, CROSS_EAVE, WALL)
    shell.add_gable_roof(
        cg_u0,
        cg_u1,
        -CROSS_HALF_V - 0.16,
        CROSS_HALF_V + 0.16,
        CROSS_EAVE,
        CROSS_PEAK,
        ridge_axis="Y",
        mat=SLATE,
    )

    # 4. South 5-bay facade (full-scale 1:1 metric Gothic details preserving below.png landmarks)
    south = Face(detail, 0.0, -WING_HALF_W, 0.0)
    pier_us = [u - 1.54 for u in BAY_US] + [BAY_US[-1] + 1.54]
    for u in BAY_US:
        # Upper paired clerestory arched lights + sub-hoods
        south.light(u, 1.84, 68.88, 73.08, lights=2, trim=0.155)
        for side in (-1, 1):
            south.hood(u + side * 0.45, 0.78, 71.32, 0.80, 0.095, 0.02, 0.22)
        # Lower tall paired Gothic lights
        south.light(u, 1.38, 62.95, 68.14, lights=2, trim=0.14)
        # Recessed blind pointed relieving arch in the cliff basement (Z=47.6..52.2)
        south.hood(u, 1.92, 50.65, 1.42, 0.20, -0.04, 0.28, TRIM)
        south.panel(
            [(u - 0.90, 47.65), (u + 0.90, 47.65), (u + 0.90, 50.85), (u, 52.00), (u - 0.90, 50.85)],
            -0.06,
            0.12,
            WALL,
        )

    # 6 full-scale stepped Gothic buttresses carrying the bay piers into the cliff promontory
    for pu in pier_us:
        south.box(pu, 0.46, FLOOR_Z, 73.42, -0.14, 0.46, TRIM)
        south.box(pu, 0.64, 73.18, 73.68, -0.14, 0.58, TRIM)
        # Upper basement stepped buttress
        south.box(pu, 0.58, PLINTH_MID_Z, FLOOR_Z + 0.05, -0.12, 0.74, WALL)
        south.box(pu, 0.72, FLOOR_Z - 0.26, FLOOR_Z + 0.16, -0.12, 0.84, TRIM)
        # Lower rock-bedded cliff buttress
        south.box(pu, 0.70, FOOTING_Z + 4.0, PLINTH_MID_Z + 0.05, -0.10, 0.98, WALL)
        south.box(pu, 0.84, PLINTH_MID_Z - 0.14, PLINTH_MID_Z + 0.26, -0.10, 1.06, TRIM)

    # Full-scale horizontal stringcourses, eaves cornice, lead gutter and slate ridge crest
    for z_str in (62.45, 68.46, 73.58):
        south.box(1.90, 17.50, z_str, z_str + 0.30, -0.18, 0.30, TRIM)
    south.box(1.90, 17.56, 73.76, 73.98, -0.16, 0.42, LEAD)
    detail.add_box(-4.85, WING_HALF_L + 0.02, -0.14, 0.14, WING_RIDGE - 0.22, WING_RIDGE + 0.02, SLATE)

    # 5. North 5-bay facade (previously 100% blank! Now full Gothic elevation + doorway)
    north = Face(detail, 0.0, WING_HALF_W, pi)
    for idx, u in enumerate(BAY_US):
        # Face rotated pi: local x = -u
        nu = -u
        north.light(nu, 1.72, 68.90, 72.85, lights=2, trim=0.145)
        if idx == 0:
            # Ground-level full-scale Gothic doorway (1.60 x 3.00 m) at west bay
            _add_oak_door(north, nu, FLOOR_Z, width=1.60, height=3.00, depth=0.0)
            north.light(nu, 1.24, 63.20, 67.60, lights=2, trim=0.13)
        else:
            north.light(nu, 1.30, 63.10, 67.85, lights=2, trim=0.135)
            north.light(nu, 0.72, 56.20, 59.80, lights=1, trim=0.12)
    for pu in pier_us:
        nu = -pu
        north.box(nu, 0.46, FLOOR_Z, 73.42, -0.14, 0.44, TRIM)
        north.box(nu, 0.62, 73.18, 73.68, -0.14, 0.56, TRIM)
        north.box(nu, 0.58, PLINTH_MID_Z, FLOOR_Z + 0.05, -0.12, 0.70, WALL)
        north.box(nu, 0.70, FLOOR_Z - 0.26, FLOOR_Z + 0.16, -0.12, 0.78, TRIM)
        north.box(nu, 0.70, FOOTING_Z + 4.0, PLINTH_MID_Z + 0.05, -0.10, 0.92, WALL)
    for z_str in (62.45, 68.46, 73.58):
        north.box(-1.90, 17.50, z_str, z_str + 0.30, -0.18, 0.30, TRIM)
    north.box(-1.90, 17.56, 73.76, 73.98, -0.16, 0.42, LEAD)

    # 6. West Cross-Gable — BOTH South (below.png primary) and North (courtyard/rear) faces
    for side_sign, face_v, ang in ((1, -CROSS_HALF_V, 0.0), (-1, CROSS_HALF_V, pi)):
        fg = Face(detail, CROSS_U, face_v, ang)
        # Masonry gable face up to peak + raking dressed stone copings
        fg.box(0.0, 2 * CROSS_HALF_U, FLOOR_Z, CROSS_EAVE + 0.02, -0.18, 0.28, WALL)
        fg.panel([(-CROSS_HALF_U, CROSS_EAVE), (CROSS_HALF_U, CROSS_EAVE), (0.0, CROSS_PEAK)], -0.18, 0.28, WALL)
        for s in (-1, 1):
            fg.panel(
                [(s * CROSS_HALF_U, CROSS_EAVE - 0.06), (0.0, CROSS_PEAK - 0.12), (0.0, CROSS_PEAK + 0.16), (s * (CROSS_HALF_U + 0.24), CROSS_EAVE - 0.02)],
                -0.28,
                0.44,
                TRIM,
            )
        # Full-scale gable windows (triple paired lancets south; twin tall lancets north)
        if side_sign > 0:
            for ux in (-1.62, 0.0, 1.62):
                fg.light(ux, 1.14, 66.20, 72.42, lights=2, depth=0.28, trim=0.135)
            for ux in (-0.72, 0.72):
                fg.light(ux, 0.84, 72.90, 74.66, depth=0.29, trim=0.12)
            fg.light(0.0, 0.74, 75.50, 77.22, depth=0.29, trim=0.115)
        else:
            for ux in (-1.35, 1.35):
                fg.light(ux, 1.18, 66.40, 72.10, lights=2, depth=0.28, trim=0.135)
            fg.light(0.0, 0.86, 73.60, 76.60, depth=0.29, trim=0.125)
        fg.box(0.0, 2 * CROSS_HALF_U + 0.30, 72.48, 72.76, -0.18, 0.54, TRIM)
        for ux in (-CROSS_HALF_U + 0.22, CROSS_HALF_U - 0.22):
            fg.box(ux, 0.68, 59.80, 72.88, -0.24, 0.38, TRIM)
            px, py, _ = fg.point(ux, 0.0, 0.0)
            detail.add_cylinder(px, py, 72.84, 73.96, 0.50, 0.42, 4, pi / 4, TRIM)
            detail.add_cylinder(px, py, 73.92, 76.24, 0.52, 0.0, 4, pi / 4, TRIM)

    # Full-scale twin chimney stacks behind the south cross-gable (matching below.png picks)
    for cu, cv, top_z in ((-8.08, -1.62, 79.68), (-5.38, -2.30, 78.58)):
        detail.add_box(cu - 0.27, cu + 0.27, cv - 0.27, cv + 0.27, 73.20, top_z, WALL)
        detail.add_box(cu - 0.31, cu + 0.31, cv - 0.31, cv + 0.31, top_z - 0.14, top_z + 0.10, TRIM)
        detail.add_cylinder(cu, cv, top_z + 0.06, top_z + 0.42, 0.28, 0.18, 4, pi / 4, TRIM)

    # === B. Two-Stage Stepped Gothic Connecting Gallery (world space -> wing local frame) ===
    # Transforms a world point (wx, wy, wz) into wing local (u, v, z) so both shell & detail share one object.
    c_inv, s_inv = cos(-WING_YAW), sin(-WING_YAW)

    def to_local(wx, wy, wz):
        dx, dy = wx - WING_XY[0], wy - WING_XY[1]
        return dx * c_inv - dy * s_inv, dx * s_inv + dy * c_inv, wz

    def build_gallery_segment(pa, pb, width, z_foot, z_plinth, z_eave, z_ridge, n_bays, add_door=False):
        """Build one plumb, level, roofed Gothic connecting wing segment between world XY pa and pb."""
        vx, vy = pb[0] - pa[0], pb[1] - pa[1]
        length = hypot(vx, vy)
        tx, ty = vx / length, vy / length
        # Right-hand outward normal (+n points east/hillside when going south->north)
        nx, ny = ty, -tx
        hw = width / 2.0

        def box_seg(s0, s1, n0, n1, z0, z1, mat, target_block):
            ring_lo = [
                to_local(pa[0] + tx * s + nx * n, pa[1] + ty * s + ny * n, z0)
                for s, n in ((s0, n0), (s1, n0), (s1, n1), (s0, n1))
            ]
            ring_hi = [
                to_local(pa[0] + tx * s + nx * n, pa[1] + ty * s + ny * n, z1)
                for s, n in ((s0, n0), (s1, n0), (s1, n1), (s0, n1))
            ]
            target_block.loft(ring_lo, ring_hi, mat)

        def frustum_seg(s0, s1, n0, n1, z0, z1, fl0, fl1, mat, target_block):
            ring_lo = [
                to_local(pa[0] + tx * s + nx * n, pa[1] + ty * s + ny * n, z0)
                for s, n in ((s0 - fl0, n0 - fl0), (s1 + fl0, n0 - fl0), (s1 + fl0, n1 + fl0), (s0 - fl0, n1 + fl0))
            ]
            ring_hi = [
                to_local(pa[0] + tx * s + nx * n, pa[1] + ty * s + ny * n, z1)
                for s, n in ((s0 - fl1, n0 - fl1), (s1 + fl1, n0 - fl1), (s1 + fl1, n1 + fl1), (s0 - fl1, n1 + fl1))
            ]
            target_block.loft(ring_lo, ring_hi, mat)

        # 1. Fitted battered plinth & upper masonry wall
        frustum_seg(0.0, length, -hw, hw, z_foot, z_plinth, 0.55, 0.14, WALL, shell)
        box_seg(-0.14, length + 0.14, -hw - 0.24, hw + 0.24, z_plinth - 0.24, z_plinth + 0.14, TRIM, shell)
        box_seg(0.0, length, -hw, hw, z_plinth, z_eave, WALL, shell)

        # 2. Pitched slate gable roof (clean 4-vertex slope quads for roofing.build_tiles!)
        ov = 0.22
        pts_roof = [
            to_local(pa[0] + nx * (-hw - ov), pa[1] + ny * (-hw - ov), z_eave),
            to_local(pa[0] + nx * (hw + ov), pa[1] + ny * (hw + ov), z_eave),
            to_local(pa[0], pa[1], z_ridge),
            to_local(pb[0] + nx * (-hw - ov), pb[1] + ny * (-hw - ov), z_eave),
            to_local(pb[0] + nx * (hw + ov), pb[1] + ny * (hw + ov), z_eave),
            to_local(pb[0], pb[1], z_ridge),
        ]
        rv = [shell.bm.verts.new(p) for p in pts_roof]
        rfaces = [
            shell.bm.faces.new([rv[0], rv[2], rv[1]]),
            shell.bm.faces.new([rv[3], rv[4], rv[5]]),
            shell.bm.faces.new([rv[0], rv[1], rv[4], rv[3]]),
            shell.bm.faces.new([rv[0], rv[3], rv[5], rv[2]]),
            shell.bm.faces.new([rv[1], rv[2], rv[5], rv[4]]),
        ]
        shell._assign_mat_and_normals(rfaces, SLATE)

        # 3. Full-scale cornice, stringcourse, ridge cresting, gable copings, buttresses & windows
        box_seg(-0.12, length + 0.12, -hw - 0.28, hw + 0.28, z_eave - 0.34, z_eave + 0.04, TRIM, detail)
        box_seg(-0.12, length + 0.12, -hw - 0.36, hw + 0.36, z_eave - 0.10, z_eave + 0.10, LEAD, detail)
        box_seg(0.0, length, -0.20, 0.20, z_ridge - 0.14, z_ridge + 0.16, SLATE, detail)
        z_mid = z_plinth + 0.48 * (z_eave - z_plinth)
        box_seg(-0.08, length + 0.08, -hw - 0.18, hw + 0.18, z_mid - 0.14, z_mid + 0.14, TRIM, detail)

        # Stepped stone gable coping at the exposed south end (s=0)
        g_pts = [
            to_local(pa[0] + nx * (-hw - 0.24), pa[1] + ny * (-hw - 0.24), z_eave - 0.10),
            to_local(pa[0] + nx * (hw + 0.24), pa[1] + ny * (hw + 0.24), z_eave - 0.10),
            to_local(pa[0], pa[1], z_ridge + 0.38),
        ]
        g_pts_back = [
            to_local(pa[0] + tx * 0.52 + nx * (-hw - 0.24), pa[1] + ty * 0.52 + ny * (-hw - 0.24), z_eave - 0.10),
            to_local(pa[0] + tx * 0.52 + nx * (hw + 0.24), pa[1] + ty * 0.52 + ny * (hw + 0.24), z_eave - 0.10),
            to_local(pa[0] + tx * 0.52, pa[1] + ty * 0.52, z_ridge + 0.38),
        ]
        detail.loft(g_pts, g_pts_back, TRIM)

        # Local-frame angle of the east & west side faces for Face.light and _add_oak_door
        seg_ang_world = atan2(vy, vx)
        seg_ang_local = seg_ang_world - WING_YAW
        east_ox, east_oy, _ = to_local(pa[0] + nx * hw, pa[1] + ny * hw, 0.0)
        west_ox, west_oy, _ = to_local(pa[0] - nx * hw, pa[1] - ny * hw, 0.0)
        # Face(x, y, angle) has +X = (cos a, sin a) and outward normal = (sin a, -cos a).
        # For east face: outward normal = (ty, -tx) = (sin(seg_ang), -cos(seg_ang)) -> angle = seg_ang_local.
        # For west face: outward normal = (-ty, tx) -> angle = seg_ang_local + pi (and along-s runs -x).
        east_face = Face(detail, east_ox, east_oy, seg_ang_local)
        west_face = Face(detail, west_ox, west_oy, seg_ang_local + pi)

        pitch = (length - 3.0) / n_bays
        for k in range(n_bays + 1):
            sb = 1.5 + k * pitch
            # Stepped hillside buttresses along east flank (and matching west piers)
            box_seg(sb - 0.26, sb + 0.26, hw - 0.10, hw + 0.52, z_plinth, z_eave - 0.32, WALL, detail)
            box_seg(sb - 0.32, sb + 0.32, hw - 0.10, hw + 0.62, z_eave - 0.54, z_eave - 0.26, TRIM, detail)
            box_seg(sb - 0.32, sb + 0.32, hw - 0.10, hw + 0.78, z_foot + 3.0, z_plinth + 0.06, WALL, detail)
            box_seg(sb - 0.38, sb + 0.38, hw - 0.10, hw + 0.86, z_plinth - 0.24, z_plinth + 0.16, TRIM, detail)
            box_seg(sb - 0.24, sb + 0.24, -hw - 0.36, -hw + 0.10, z_plinth, z_eave - 0.32, WALL, detail)
            box_seg(sb - 0.30, sb + 0.30, -hw - 0.44, -hw + 0.10, z_eave - 0.52, z_eave - 0.26, TRIM, detail)

        for k in range(n_bays):
            sc = 1.5 + (k + 0.5) * pitch
            t_frac = sc / length
            # Upper Gothic lancets on both flanks (stepping along the lower gallery slope)
            z_sill_e = (z_mid + 0.55) if z_plinth > 60.0 else (z_plinth + 1.4 + 4.8 * t_frac)
            z_top_e = min(z_eave - 0.75, z_sill_e + 3.10)
            east_face.light(sc, 1.02, z_sill_e, z_top_e, lights=1, trim=0.13)
            west_face.light(-sc, 1.02, z_sill_e, z_top_e, lights=1, trim=0.13)
            if add_door and k == 2:
                # Real full-scale courtyard doorway (1.60 x 3.00 m) opening onto Z=64 campus courtyard
                _add_oak_door(west_face, -sc, 64.0, width=1.60, height=3.00, depth=0.0)
            elif z_plinth > 60.0:
                west_face.light(-sc, 0.84, 65.25, 67.90, lights=1, trim=0.12)
                east_face.light(sc, 0.72, 65.40, 67.85, lights=1, trim=0.115)

    # Lower stepped cliff gallery: ties EastGothicWing north face (Z=53.13) up to Z=64 plateau edge
    build_gallery_segment(
        LINK_LOWER_A,
        LINK_LOWER_B,
        width=6.20,
        z_foot=34.0,
        z_plinth=55.2,
        z_eave=68.60,
        z_ridge=71.75,
        n_bays=4,
        add_door=False,
    )
    # Upper courtyard connecting range: encloses Z=64 courtyard east edge and bonds into P4_EastWingReturn
    build_gallery_segment(
        LINK_UPPER_A,
        LINK_UPPER_B,
        width=6.40,
        z_foot=48.0,
        z_plinth=64.0,
        z_eave=73.60,
        z_ridge=76.80,
        n_bays=5,
        add_door=True,
    )


def _strip_east_lanterns(obj):
    """Remove only the old east-wing towers (world X > 66) from STUDY_Skyline_EastLanterns."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    world = obj.matrix_world
    remove = [v for v in bm.verts if (world @ v.co).x > 66.0]
    if remove:
        bmesh.ops.delete(bm, geom=remove, context="VERTS")
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def _append_block_into(target_obj, block):
    """Append world-space Block geometry into an existing object, preserving its world transform."""
    bmesh.ops.recalc_face_normals(block.bm, faces=block.bm.faces[:])
    mesh = target_obj.data
    local = target_obj.matrix_world.inverted()
    mat_lookup = {m.name: i for i, m in enumerate(mesh.materials) if m}
    slot_map = []
    for mname in block.materials:
        if mname not in mat_lookup:
            mat = bpy.data.materials.get(mname) or bpy.data.materials[WALL]
            mesh.materials.append(mat)
            mat_lookup[mname] = len(mesh.materials) - 1
        slot_map.append(mat_lookup[mname])

    bm = bmesh.new()
    bm.from_mesh(mesh)
    vmap = [bm.verts.new(local @ v.co) for v in block.bm.verts]
    for f in block.bm.faces:
        nf = bm.faces.new([vmap[v.index] for v in f.verts])
        nf.material_index = slot_map[f.material_index]
    bm.to_mesh(mesh)
    bm.free()
    block.bm.free()
    mesh.update()


def _reproject_uvs(obj):
    """Ensure a single clean world-metre Study_Metres UV layer on a rebuilt east-wing mesh."""
    mesh = obj.data
    for layer in list(mesh.uv_layers):
        mesh.uv_layers.remove(layer)
    surfaces.project(obj)


def _trim_plateau_and_vacated_cliff(scene):
    """Trim STR_CampusPlateauSlabs back behind the new courtyard range and smooth the vacated shelf."""
    # Trim the eastern slab edge from X=132 back to X=85.0 (enclosed by the upper connecting wing),
    # completely removing the exposed slab sliver around winter (990, 1550) while preserving
    # the full courtyard around STR_ClockBellTower (X <= 70.3) and SOCK_ClockBellTower_Base (65, 11.1).
    slab = scene.objects["STR_CampusPlateauSlabs"]
    for vertex in slab.data.vertices:
        if abs(vertex.co.x - 132.0) < 0.001:
            vertex.co.x = pl.EAST_PLATEAU_MAX_X
    slab.data.update()

    # Smoothly lower the vacated eastern plateau shelf of TER_MainCliffCampus (X > 88, Y in [-20, 58])
    # below our sculpted receding P3_RockHill shoulder and all the way out to the natural eastern
    # slope drop-off so no flat 61 m ridge at Y=-5..0 or vertical rim at X=132..146 can remain.
    cliff = scene.objects["TER_MainCliffCampus"]
    local = cliff.matrix_world.inverted()
    for v in cliff.data.vertices:
        p = cliff.matrix_world @ v.co
        if p.x > 88.0 and -20.0 < p.y < 58.0 and p.z > 20.0:
            tx = min(1.0, max(0.0, (p.x - 88.0) / 8.0))
            ty = min(1.0, max(0.0, (p.y + 20.0) / 14.0)) * min(1.0, max(0.0, (58.0 - p.y) / 10.0))
            w = tx * tx * (3.0 - 2.0 * tx) * ty * ty * (3.0 - 2.0 * ty)
            target_z = (
                59.5
                - 0.42 * max(0.0, p.x - 88.0)
                - 0.55 * max(0.0, 2.0 - p.y)
                - 0.14 * max(0.0, 32.0 - p.y)
            )
            if target_z < p.z:
                p.z = p.z + w * (target_z - p.z)
                v.co = local @ p
    cliff.data.update()


def apply():
    """Rebuild the east wing, towers, details, UVs and 189 x 300 mm slates in world metres."""
    from src.rear.roofing import build_tiles

    scene = bpy.context.scene
    scene["rear_wing_scale"] = 1.0

    shell_names = ("STR_EastConicalTower", "STR_EastGothicWing", "STR_EastSpireTower")
    detail_name = "STUDY_Skyline_EastRange"
    lantern_name = "STUDY_Skyline_EastLanterns"

    # Remember target collections before replacing shells & range details
    collections = {name: scene.objects[name].users_collection[0] for name in (*shell_names, detail_name)}
    slates_prefix = tuple("STUDY_Slate_" + n for n in shell_names)
    for obj in list(scene.objects):
        if obj.name in (*shell_names, detail_name) or obj.name.startswith(slates_prefix):
            bpy.data.objects.remove(obj, do_unlink=True)

    # Rebuild the three primary shells + range dressings + east-tower lantern dressings at 1:1 scale
    b_con = Block("STR_EastConicalTower")
    b_wing = Block("STR_EastGothicWing")
    b_spi = Block("STR_EastSpireTower")
    b_range = Block("STUDY_Skyline_EastRange")
    b_east_lan = Block("EastLanterns_Temp")

    _build_conical_tower(b_con, b_east_lan)
    _build_spire_tower(b_spi, b_east_lan)
    _build_wing_and_connecting_gallery(b_wing, b_range)

    obj_con = b_con.place(collections["STR_EastConicalTower"])
    obj_spi = b_spi.place(collections["STR_EastSpireTower"])
    obj_wing = b_wing.place(collections["STR_EastGothicWing"], WING_XY[0], WING_XY[1], WING_YAW)
    obj_range = b_range.place(collections[detail_name], WING_XY[0], WING_XY[1], WING_YAW)

    # Update only the east half (X > 66) of STUDY_Skyline_EastLanterns, preserving BellTowerTurret
    obj_lan = scene.objects[lantern_name]
    _strip_east_lanterns(obj_lan)
    _append_block_into(obj_lan, b_east_lan)

    _trim_plateau_and_vacated_cliff(scene)
    bpy.context.view_layer.update()

    # Reproject world-metre UVs (21 beds / 6 m ashlar, 13 beds / 5.4 m freestone, 13 / 7.8 m flags)
    for obj in (obj_con, obj_wing, obj_spi, obj_range, obj_lan):
        _reproject_uvs(obj)

    # Regenerate true 189 x 300 mm split slates across every east-wing & connecting-gallery pitch
    build_tiles([obj_con, obj_wing, obj_spi])
    bpy.context.view_layer.update()


def seat_trees(scene):
    """Seat original east-cliff trees on the final combined terrain, clear of rebuilt masonry.

    Called after P3_RockHill, P3_RockCrags and P4_ApproachRockBench are assembled so every
    transplanted or hillside-adjacent tree embeds cleanly into the final terrain with zero
    floating roots, zero building intersections, and zero crowns poking above the below.png roof.
    """
    ground_objs = [
        scene.objects[n]
        for n in ("TER_MainCliffCampus", "P3_RockHill", "P3_RockCrags", "P4_ApproachRockBench")
        if n in scene.objects
    ]
    verts, faces = [], []
    offset = 0
    for obj in ground_objs:
        mesh = obj.data
        mesh.calc_loop_triangles()
        mw = obj.matrix_world
        verts.extend((mw @ v.co) for v in mesh.vertices)
        faces.extend((offset + t.vertices[0], offset + t.vertices[1], offset + t.vertices[2]) for t in mesh.loop_triangles)
        offset += len(mesh.vertices)
    ground_tree = BVHTree.FromPolygons(verts, faces, all_triangles=True)

    # Reposition trees displaced by the moved wing, connecting gallery or reshaped eastern shelf
    # onto natural staggered stations along the receding eastern slope, strictly clear of
    # masonry and strictly below the below.png east wing skyline.
    positions = {
        "Canopy_105": (111.5, 19.0),
        "Canopy_106": (117.5, 11.5),
        "Canopy_107": (106.5, 15.5),
        "Canopy_108": (102.5, 8.5),
        "Canopy_109": (122.0, 18.0),
        "Canopy_110": (115.5, 25.5),
        "Cluster_C05_07": (102.0, 23.0),
        "Cluster_C05_08": (109.5, 9.5),
        # Also re-seat trees caught in the new connecting gallery corridor or lowered eastern shelf
        "Cluster_C05_06": (95.5, -2.5),
        "Canopy_148": (73.5, 10.5),
        "Cluster_C05_09": (101.0, 0.5),
        "Cluster_C05_10": (107.0, 1.5),
        "Canopy_111": (104.5, -6.5),
        "Canopy_74": (129.8, 17.6),
        "Canopy_75": (132.1, 22.0),
    }
    for name, (x, y) in positions.items():
        wood = scene.objects.get("STUDY_Foliage_Wood_" + name)
        leaves = scene.objects.get("STUDY_Foliage_Leaves_" + name)
        if not wood or not leaves:
            continue
        foot = min((wood.matrix_world @ v.co for v in wood.data.vertices), key=lambda p: p.z)
        hit_pt = ground_tree.ray_cast((x, y, 130.0), (0, 0, -1), 160.0)[0]
        assert hit_pt is not None, (name, x, y)
        delta = hit_pt - foot - Vector((0.0, 0.0, 0.40))
        wood.location += delta
        leaves.location += delta
    bpy.context.view_layer.update()
