"""Rear winter foreground enclosure in metres (F1–F8).

The chimney house, guard bay, and four-turret bastion share a 24-degree turned
plan while the main drum and curtain wall anchor the western rock spur.
D is horizontal distance away from Camera A. Winter constrains silhouettes,
openings, roof laps, and the depth order of the four turrets; unseen rear
elevations, hidden rock depths, and interior spaces remain inferred while
leaving the unknown rear perimeter open.
"""

import math
import numpy as np

from ..mass import FRAME, xy
from ..upper.common import (
    MAT_DARK,
    MAT_PAVING,
    MAT_RETAINING,
    MAT_SLATE,
    MAT_TRIM,
    MAT_WALL,
    ShellBuilder,
    VIEW_ANGLE,
)
from ..approach.common import sd_pointed_arch_spandrel
from ..foreground import enclosure as previous
from ..foreground.common import P5_DATUMS, crenellated_drum, local_xy, sd_box

GROUP = previous.GROUP
GABLE = (-17.68, 176.0, 72.01)  # winter apex target (2688,1599)
CAP = (-17.78, 176.0, 74.51)  # winter chimney cap target (2680,1530)
YAW = 24.0
GATE = (-0.68, 167.0)

# Individual local (u, v) turret positions & collar/crown datums inside the 24°
# turned bastion group. Preserves measured depth order:
#   Cluster1 (near-L) < Cluster3 (near-R) < Cluster0 (far-L) < Cluster2 (far-R).
CLUSTER_SPECS = (
    # (name, u, v, r_shaft, r_crown, z_corbel_bot, z_parapet_bot, z_crown, is_near)
    ("Cluster0", 0.14, 9.55, 1.32, 1.64, 68.18, 68.82, 71.26, False),
    ("Cluster1", 0.04, 0.00, 1.40, 1.76, 68.12, 68.90, 71.24, True),
    ("Cluster2", 9.14, 9.60, 1.34, 1.66, 68.32, 68.98, 71.50, False),
    ("Cluster3", 9.04, 0.00, 1.40, 1.76, 68.12, 68.90, 71.26, True),
)


def _place(b, parts, anchor, yaw=YAW, pivot=(0, 0)):
    """Rigidly place a local set of S,D solids, keeping dimensions in world axes."""
    c, s = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
    transform = FRAME.T @ [[c, s], [-s, c]] @ FRAME
    for name, (verts, faces) in parts.parts.items():
        v = verts.copy()
        v[:, :2] = (v[:, :2] - xy(*pivot)) @ transform + xy(*anchor)
        b.solid(name, v, faces, parts.materials[name], GROUP)


def _box(b, name, u0, u1, v0, v1, z0, z1, mat=MAT_WALL):
    sd_box(b, name, u0, u1, v0, v1, z0, z1, mat, GROUP)


def _stepped_end(b, name, u, halfspan, base, rise, steps, side=False, depth=0.40, cap_depth=0.54):
    """Deep crow-stepped stone gable with bold projecting skew stones and saddle caps."""

    def block(label, a, c, d_lo, d_hi, z0, z1, mat):
        bounds = (d_lo, d_hi, a, c) if side else (a, c, d_lo, d_hi)
        _box(
            b,
            name + label,
            bounds[0] + u[0],
            bounds[1] + u[0],
            bounds[2] + u[1],
            bounds[3] + u[1],
            z0,
            z1,
            mat,
        )

    for i in range(steps):
        z0 = base + i * rise / steps
        z1 = base + (i + 1) * rise / steps
        w = halfspan * (1.0 - i / steps)
        block(f"_Step{i}", -w, w, -depth, depth, z0, z1, MAT_WALL)
        a = max(0.0, w - halfspan / steps)
        for sign in (-1, 1):
            lo, hi = sorted([sign * a, sign * (w + 0.08)])
            # Lower overhanging skew drip stone + inset bevelled cap
            block(f"_Coping{i}_{sign}", lo, hi, -cap_depth, cap_depth, z1 - 0.03, z1 + 0.09, MAT_TRIM)
            lo2, hi2 = sorted([sign * (a + 0.03), sign * (w + 0.04)])
            if hi2 - lo2 > 0.04:
                block(
                    f"_CopingTop{i}_{sign}",
                    lo2,
                    hi2,
                    -(cap_depth - 0.06),
                    cap_depth - 0.06,
                    z1 + 0.07,
                    z1 + 0.16,
                    MAT_TRIM,
                )


def _stack_with_flues(b, prefix, u, v, ws, wd, z_base, z_top, n_pots=2, pot_h=0.34, along_v=False):
    """Articulated chimney stack with stepped saddle base, collar, cornice cap & separated flue caps."""
    # Stepped weathered base seated cleanly into the roof slope
    _box(b, f"{prefix}_Base", u - ws * 0.58, u + ws * 0.58, v - wd * 0.58, v + wd * 0.58, z_base, z_base + 1.05, MAT_WALL)
    _box(b, f"{prefix}_BaseCap", u - ws * 0.61, u + ws * 0.61, v - wd * 0.61, v + wd * 0.61, z_base + 0.96, z_base + 1.12, MAT_TRIM)
    # Main shaft
    _box(b, f"{prefix}_Shaft", u - ws * 0.50, u + ws * 0.50, v - wd * 0.50, v + wd * 0.50, z_base + 0.90, z_top - 0.34, MAT_WALL)
    # Necking band + overhanging drip cornice
    _box(b, f"{prefix}_Collar", u - ws * 0.55, u + ws * 0.55, v - wd * 0.55, v + wd * 0.55, z_top - 0.62, z_top - 0.46, MAT_TRIM)
    _box(b, f"{prefix}_Cap", u - ws * 0.60, u + ws * 0.60, v - wd * 0.60, v + wd * 0.60, z_top - 0.34, z_top, MAT_TRIM)
    # Separated stone flue bases + individual soot-darkened pots
    span = (wd if along_v else ws) * 0.64
    offsets = [0.0] if n_pots == 1 else np.linspace(-span * 0.5, span * 0.5, n_pots)
    for idx, off in enumerate(offsets):
        pu = u if along_v else u + float(off)
        pv = v + float(off) if along_v else v
        _box(b, f"{prefix}_FlueBase{idx}", pu - 0.24, pu + 0.24, pv - 0.24, pv + 0.24, z_top - 0.02, z_top + 0.14, MAT_TRIM)
        _box(b, f"{prefix}_Pot{idx}", pu - 0.16, pu + 0.16, pv - 0.16, pv + 0.16, z_top + 0.12, z_top + 0.14 + pot_h, MAT_DARK)


def _house(b):
    """F3 + F8: Crow-stepped chimney house, articulated valleys/flues & rear-resolved LowRoof."""
    p = ShellBuilder()
    eave = 66.40
    # Lower battered foundation plinth + main body (keep front v >= -0.23 for walk clearance)
    _box(p, "ChimneyGable_Body", -6.35, 6.35, -0.23, 10.10, 38.0, eave)
    # Subtle rear-side plinth step only on side returns (away from narrow enclosure_walk)
    _box(p, "ChimneyGable_PlinthL", -6.60, -6.28, 0.20, 10.10, 38.0, 52.40, MAT_RETAINING)
    _box(p, "ChimneyGable_PlinthR", 6.28, 6.60, 0.20, 10.10, 38.0, 52.40, MAT_RETAINING)

    # Deeper 13-step crow-stepped front gable with bold skew stones
    _stepped_end(p, "ChimneyGable", (0.0, 0.0), 6.56, eave, 5.61, 13, depth=0.40, cap_depth=0.55)

    # Horizontal weathered stringcourse at eave level breaking up the pale gable triangle
    _box(p, "ChimneyGable_String", -6.48, 6.48, -0.52, -0.16, eave - 0.34, eave - 0.08, MAT_TRIM)
    _box(p, "ChimneyGable_UpperBand", -4.40, 4.40, -0.46, -0.18, 68.55, 68.76, MAT_TRIM)

    # Subtle stepped chimney breast & shoulders descending from the crown stack into the gable
    u_ch = -0.10  # Keeps cap near winter (2680,1530) while apex sits near (2687,1599)
    _box(p, "ChimneyGable_Breast", u_ch - 1.38, u_ch + 1.38, -0.50, -0.16, 68.72, 70.65, MAT_WALL)
    _box(p, "ChimneyGable_ShoulderL", u_ch - 1.56, u_ch - 1.04, -0.60, 0.72, 70.20, 71.55, MAT_WALL)
    _box(p, "ChimneyGable_ShoulderR", u_ch + 1.04, u_ch + 1.56, -0.60, 0.72, 70.20, 71.55, MAT_WALL)
    _box(p, "ChimneyGable_ShoulderCapL", u_ch - 1.64, u_ch - 1.00, -0.68, 0.78, 71.48, 71.68, MAT_TRIM)
    _box(p, "ChimneyGable_ShoulderCapR", u_ch + 1.00, u_ch + 1.64, -0.68, 0.78, 71.48, 71.68, MAT_TRIM)

    # Small recessed attic vent/loop beneath the chimney shoulders
    _box(p, "ChimneyGable_Vent_Slit", u_ch - 0.16, u_ch + 0.16, -0.46, -0.22, 69.20, 70.05, MAT_DARK)
    _box(p, "ChimneyGable_VentJambL", u_ch - 0.30, u_ch - 0.15, -0.60, -0.32, 69.16, 70.12, MAT_TRIM)
    _box(p, "ChimneyGable_VentJambR", u_ch + 0.15, u_ch + 0.30, -0.60, -0.32, 69.16, 70.12, MAT_TRIM)
    _box(p, "ChimneyGable_VentSill", u_ch - 0.36, u_ch + 0.36, -0.64, -0.30, 69.04, 69.20, MAT_TRIM)
    _box(p, "ChimneyGable_VentHead", u_ch - 0.34, u_ch + 0.34, -0.64, -0.30, 70.05, 70.22, MAT_TRIM)

    # Main crown chimney shaft, drip collar, overhanging cap & 3 separated flue caps/pots
    _box(p, "ChimneyGable_Chimney", u_ch - 1.16, u_ch + 1.16, -0.62, 0.82, 70.20, CAP[2] - 0.36, MAT_WALL)
    _box(p, "ChimneyGable_ChimneyCollar", u_ch - 1.26, u_ch + 1.26, -0.70, 0.88, 73.58, 73.78, MAT_TRIM)
    _box(p, "ChimneyGable_ChimneyCap", u_ch - 1.36, u_ch + 1.36, -0.88, 0.92, CAP[2] - 0.36, CAP[2], MAT_TRIM)
    for idx, off in enumerate((-0.74, 0.0, 0.74)):
        pu = u_ch + off
        # Separated raised stone flue blocks + distinct dark flue pots
        _box(p, f"ChimneyGable_FlueCap{idx}", pu - 0.27, pu + 0.27, -0.22, 0.38, CAP[2] - 0.02, CAP[2] + 0.16, MAT_TRIM)
        _box(
            p,
            f"ChimneyGable_Pot{idx}",
            pu - 0.17,
            pu + 0.17,
            -0.12,
            0.28,
            CAP[2] + 0.14,
            CAP[2] + (0.46 if idx == 1 else 0.40),
            MAT_DARK,
        )

    # Joined transverse pitched roof rising back into LowRoof
    near = [(-6.62, 0.22, eave), (6.62, 0.22, eave), (0.0, 0.22, 71.85)]
    far = [(-6.62, 14.35, 69.85), (6.62, 14.35, 69.85), (0.0, 14.35, 75.20)]
    p.loft(
        "ChimneyGableRoof",
        *[[(*xy(a, c), z) for a, c, z in ring] for ring in (near, far)],
        MAT_SLATE,
        GROUP,
    )
    # Ridge stone cresting along the transverse roof (stops cleanly before LowRoof ridge)
    p.loft(
        "ChimneyGableRoof_RidgeCap",
        [(*xy(-0.14, 0.28), 71.82), (*xy(0.14, 0.28), 71.82), (*xy(0.14, 0.28), 71.98), (*xy(-0.14, 0.28), 71.98)],
        [(*xy(-0.14, 13.75), 74.98), (*xy(0.14, 13.75), 74.98), (*xy(0.14, 13.75), 75.14), (*xy(-0.14, 13.75), 75.14)],
        MAT_TRIM,
        GROUP,
    )
    # Flush pitched side-roof valley gutters seated strictly in the true plane crease (no ridge poke-through)
    # Plane intersection between ChimneyGableRoof and LowRoofRoof runs from (±6.40, 9.12, 69.52) to (±0.45, 13.75, 74.66)
    for side, tag in ((-1, "L"), (1, "R")):
        vx0, vy0, vz0 = side * 6.40, 9.12, 69.48
        vx1, vy1, vz1 = side * 0.48, 13.72, 74.56
        p.loft(
            f"ChimneyGableRoof_Valley{tag}",
            [
                (*xy(vx0 - 0.15, vy0 - 0.10), vz0 - 0.12),
                (*xy(vx0 + 0.15, vy0 + 0.10), vz0 - 0.12),
                (*xy(vx0 + 0.15, vy0 + 0.10), vz0 + 0.06),
                (*xy(vx0 - 0.15, vy0 - 0.10), vz0 + 0.06),
            ],
            [
                (*xy(vx1 - 0.15, vy1 - 0.10), vz1 - 0.12),
                (*xy(vx1 + 0.15, vy1 + 0.10), vz1 - 0.12),
                (*xy(vx1 + 0.15, vy1 + 0.10), vz1 + 0.06),
                (*xy(vx1 - 0.15, vy1 - 0.10), vz1 + 0.06),
            ],
            MAT_TRIM,
            GROUP,
        )
        # Side eave fascia & drip gutter on both cheeks of ChimneyGableRoof
        ex = side * 6.48
        p.loft(
            f"ChimneyGableRoof_Eave{tag}",
            [
                (*xy(ex - 0.18, 0.22), eave - 0.18),
                (*xy(ex + 0.18, 0.22), eave - 0.18),
                (*xy(ex + 0.18, 0.22), eave + 0.08),
                (*xy(ex - 0.18, 0.22), eave + 0.08),
            ],
            [
                (*xy(ex - 0.18, 9.55), 68.58),
                (*xy(ex + 0.18, 9.55), 68.58),
                (*xy(ex + 0.18, 9.55), 68.84),
                (*xy(ex - 0.18, 9.55), 68.84),
            ],
            MAT_TRIM,
            GROUP,
        )

    # Close the masonry wedge cleanly under the raking transverse eaves
    slope = [(0.19, eave - 0.12), (10.10, eave - 0.12), (10.10, 68.88), (0.19, eave)]
    p.loft(
        "ChimneyGable_Rake",
        *[[(*xy(a, c), z) for c, z in slope] for a in (-6.35, 6.35)],
        MAT_WALL,
        GROUP,
    )

    # Articulated roof-level stacks on side slope & ridge with stepped bases and separated flue pots
    _stack_with_flues(p, "ChimneyGable_Flank", -4.35, 5.15, 1.48, 2.05, 67.10, 71.50, n_pots=2, pot_h=0.34, along_v=True)
    _stack_with_flues(p, "ChimneyGable_Ridge", -0.55, 9.25, 3.60, 1.40, 70.20, 74.92, n_pots=3, pot_h=0.36, along_v=False)

    # Corner stone kneelers & refined seated finials at both gable eaves
    for side in (-1, 1):
        cx_k = side * 6.22
        _box(p, f"ChimneyGable_Corner{side}", cx_k - 0.40, cx_k + 0.40, -0.48, 0.36, 50.0, 66.85, MAT_TRIM)
        _box(p, f"ChimneyGable_Kneeler{side}", cx_k - 0.48, cx_k + 0.48, -0.58, 0.46, 66.40, 67.12, MAT_TRIM)
        p.pyramid(
            f"ChimneyGable_Pinnacle{side}",
            *xy(cx_k, -0.04),
            0.34,
            0.34,
            67.08,
            68.38 if side == -1 else 68.18,
            4,
            VIEW_ANGLE,
            45,
            MAT_SLATE,
            GROUP,
        )

    # Paired hooded lancets with subtle variation in width, sill height, and deep stone reveals
    lancet_specs = (
        # (idx, x, half_w, z_sill, z_head, z_transom, reveal_d)
        (0, -2.02, 0.39, 65.24, 68.08, 67.12, 0.42),
        (1, 1.96, 0.43, 65.10, 68.26, 67.30, 0.46),
    )
    for i, x, hw, z_sill, z_head, z_tr, rev in lancet_specs:
        name = f"ChimneyGable_Lancet{i}"
        v_glass = -0.22 - (0.04 if i == 0 else 0.0)
        v_face = v_glass - rev
        _box(p, name, x - hw, x + hw, v_glass - 0.14, v_glass + 0.08, z_sill, z_head, MAT_DARK)
        # Weathered projecting sill & shallow stone apron beneath
        _box(p, name + "_Sill", x - hw - 0.28, x + hw + 0.28, v_face - 0.14, -0.10, z_sill - 0.20, z_sill + 0.04, MAT_TRIM)
        _box(p, name + "_Apron", x - hw - 0.18, x + hw + 0.18, v_face + 0.04, -0.14, z_sill - 0.62, z_sill - 0.18, MAT_WALL)
        # Recessed central stone mullion & transom (sits inside the reveal, in front of glass)
        _box(p, name + "_Mullion", x - 0.06, x + 0.06, v_glass - 0.24, v_glass - 0.08, z_sill + 0.02, z_head - 0.08, MAT_TRIM)
        _box(p, name + "_Transom", x - hw, x + hw, v_glass - 0.22, v_glass - 0.08, z_tr - 0.06, z_tr + 0.07, MAT_TRIM)
        # Deep pointed arch hood + outer label drip-mould
        sd_pointed_arch_spandrel(
            p,
            name + "_Hood",
            x - hw - 0.26,
            x + hw + 0.26,
            v_face,
            -0.06,
            z_head - 0.72,
            z_head - 0.06,
            z_head + 0.22,
            hw * 2.0,
            mat=MAT_TRIM,
            group=GROUP,
        )
        _box(p, name + "_Label", x - hw - 0.34, x + hw + 0.34, v_face - 0.09, v_face + 0.08, z_head + 0.16, z_head + 0.28, MAT_TRIM)
        # Deep stepped jamb reveals
        for sign in (-1, 1):
            u_j = x + sign * (hw + 0.13)
            _box(p, name + f"_Jamb{sign}", u_j - 0.13, u_j + 0.13, v_face, -0.08, z_sill, z_head - 0.70, MAT_TRIM)

    # Long LowRoof range behind Drum & ChimneyGable (preserves ~61 px rightward eave rise!)
    _box(p, "LowRoof_Body", -13.0, 26.0, 9.50, 20.0, 38.0, 69.50)
    # Battered lower stone plinth & rear yard curb stop (F8 exposed rear resolution)
    _box(p, "LowRoof_Plinth", -13.30, 26.30, 9.35, 20.38, 38.0, 52.35, MAT_RETAINING)
    _box(p, "LowRoof_RearApron", -13.40, 26.20, 20.30, 21.85, 38.0, 50.10, MAT_PAVING)
    _box(p, "LowRoof_RearCurb", -13.46, 26.26, 21.75, 22.05, 49.80, 50.22, MAT_TRIM)
    _box(p, "LowRoof_Cornice", -13.26, 26.22, 9.20, 20.28, 69.18, 69.60, MAT_TRIM)
    _box(p, "LowRoof_RearString", -13.20, 26.20, 19.95, 20.22, 62.60, 62.88, MAT_TRIM)

    verts = [
        (*xy(a, c), 69.55)
        for a, c in ((-13.35, 9.08), (25.98, 9.08), (25.98, 20.42), (-13.35, 20.42))
    ]
    verts.extend([(*xy(a, 14.75), 75.80) for a in (-7.50, 25.98)])
    p.solid(
        "LowRoofRoof",
        verts,
        [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)],
        MAT_SLATE,
        GROUP,
    )
    # Crisp ridge stone coping along LowRoofRoof
    _box(p, "LowRoofRoof_Ridge", -7.50, 25.95, 14.56, 14.94, 75.70, 75.96, MAT_TRIM)
    # Deeper stepped east gable end on LowRoof
    _stepped_end(p, "LowRoof_Gable", (26.0, 14.75), 5.74, 69.55, 6.48, 14, side=True, depth=0.40, cap_depth=0.54)

    # Articulated ridge stacks with stepped bases and separated flue pots
    for i, (u, v, h) in enumerate(
        [
            (-4.5, 13.6, 76.00),
            (3.8, 13.4, 76.45),
            (11.9, 14.1, 76.95),
            (18.2, 13.0, 76.92),
        ]
    ):
        _stack_with_flues(p, f"LowRoof_Chimney{i}", u, v, 1.75, 1.42, 70.80, h, n_pots=2, pot_h=0.36)

    # Front lights tucked under the long eave (visible between ChimneyGable and Cluster0)
    for i in range(5):
        x = 8.6 + 3.8 * i
        _box(p, f"LowRoof_Light{i}", x - 0.50, x + 0.50, 9.40, 9.62, 64.52, 66.65, MAT_DARK)
        _box(p, f"LowRoof_Sill{i}", x - 0.66, x + 0.66, 9.22, 9.60, 64.34, 64.58, MAT_TRIM)
        _box(p, f"LowRoof_Head{i}", x - 0.62, x + 0.62, 9.26, 9.60, 66.62, 66.84, MAT_TRIM)
        for sign in (-1, 1):
            _box(p, f"LowRoof_Jamb{i}_{sign}", x + sign * 0.55 - 0.09, x + sign * 0.55 + 0.09, 9.28, 9.58, 64.50, 66.68, MAT_TRIM)

    # Restrained recessed rear windows on LowRoof_Body (F8 exposed rear resolution)
    for i, x in enumerate((-8.5, -2.5, 3.5, 9.5, 15.5, 21.0)):
        _box(p, f"LowRoof_LightRear{i}", x - 0.52, x + 0.52, 19.86, 20.06, 64.45, 66.75, MAT_DARK)
        _box(p, f"LowRoof_SillRear{i}", x - 0.68, x + 0.68, 19.90, 20.26, 64.26, 64.50, MAT_TRIM)
        _box(p, f"LowRoof_HeadRear{i}", x - 0.64, x + 0.64, 19.90, 20.22, 66.72, 66.96, MAT_TRIM)
        for sign in (-1, 1):
            _box(p, f"LowRoof_JambRear{i}_{sign}", x + sign * 0.56 - 0.09, x + sign * 0.56 + 0.09, 19.90, 20.18, 64.44, 66.78, MAT_TRIM)

    _place(b, p, GABLE[:2])


def _bastion(b):
    """F6 + F7 + F8: 4-turret bastion, articulated face/gate recess, and flanking right outworks."""
    p = ShellBuilder()
    w, d = 9.20, 9.60

    # 1. Core masonry mass & battered rock-seated foundation plinth
    # Core stops cleanly at z=66.22 (0.28 m below finished Deck top z=66.50 -> zero coplanar Z-fighting!)
    _box(p, "ShortReturn_Core", 0.0, w, 0.46, d, 38.0, 66.22)
    _box(p, "ShortReturn_PlinthRear", -0.25, w + 0.36, d - 0.15, d + 0.42, 38.0, 52.60, MAT_RETAINING)
    _box(p, "ShortReturn_PlinthSideR", w - 0.15, w + 0.36, 0.30, d - 0.16, 38.0, 52.58, MAT_RETAINING)
    _box(p, "ShortReturn_RearApron", -0.45, w + 0.45, d + 0.32, d + 1.65, 38.0, 50.10, MAT_PAVING)
    _box(p, "ShortReturn_RearCurb", -0.50, w + 0.50, d + 1.58, d + 1.84, 49.80, 50.22, MAT_TRIM)

    # Recessed fighting deck inside the four-turret parapet + low rear stair-head curb
    # Inset strictly inside parapet walls (0.08..w-0.08, 0.08..d-0.08) and proud of Core (66.22) & Lip (66.44).
    _box(p, "ShortReturn_Deck", 0.08, w - 0.08, 0.08, d - 0.08, 66.18, 66.50, MAT_PAVING)
    _box(p, "ShortReturn_DeckCurb", 2.20, 6.80, d - 2.35, d - 0.65, 66.48, 66.86, MAT_TRIM)

    # 2. F7: Shaded blind gate recess near winter (3300,2170) — centre u=5.00 -> s=3.89, d=169.03
    # Readable stone threshold (z=51.80) over rock-seated plinth, chamfered jambs, lintel,
    # timber panel (ShortReturn_Shadow -> WOOD) backed solidly by stone Core (no through tunnel!).
    g0, g1 = 3.85, 6.15
    z_thresh = 51.80
    z_lintel = 54.90
    # Lower battered foundation & threshold sill step descending into bedrock below gate
    _box(p, "ShortReturn_GateBase", 0.0, w, -0.34, 0.50, 38.0, z_thresh - 0.20, MAT_RETAINING)
    _box(p, "ShortReturn_GateThreshold", g0 - 0.32, g1 + 0.32, -0.46, 0.50, z_thresh - 0.28, z_thresh + 0.08, MAT_TRIM)
    _box(p, "ShortReturn_GateStep", g0 - 0.20, g1 + 0.20, -0.68, -0.32, z_thresh - 0.58, z_thresh - 0.22, MAT_TRIM)

    # Flanking main wall piers around the blind recess
    _box(p, "ShortReturn_Pier0", 0.0, g0, -0.20, 0.50, z_thresh - 0.22, z_lintel)
    _box(p, "ShortReturn_Pier1", g1, w, -0.20, 0.50, z_thresh - 0.22, z_lintel)
    # Heavy chamfered stone gate jambs & projecting stone lintel
    _box(p, "ShortReturn_GateJambL", g0 - 0.28, g0 + 0.08, -0.32, 0.34, z_thresh, z_lintel - 0.02, MAT_TRIM)
    _box(p, "ShortReturn_GateJambR", g1 - 0.08, g1 + 0.28, -0.32, 0.34, z_thresh, z_lintel - 0.02, MAT_TRIM)
    _box(p, "ShortReturn_GateLintel", g0 - 0.34, g1 + 0.34, -0.36, 0.46, z_lintel - 0.04, z_lintel + 0.54, MAT_TRIM)

    # Recessed oak timber closure (MAT_DARK -> WOOD via finish_lower.py) backed by stone Core!
    _box(p, "ShortReturn_Shadow", g0 + 0.08, g1 - 0.08, 0.24, 0.48, z_thresh + 0.04, z_lintel - 0.04, MAT_DARK)
    # Deep narrow shadow reveal frame at lintel & jamb rebate (MAT_DARK + _Slit -> VOID)
    _box(p, "ShortReturn_Gate_SlitTop", g0 + 0.04, g1 - 0.04, 0.14, 0.28, z_lintel - 0.14, z_lintel - 0.03, MAT_DARK)
    _box(p, "ShortReturn_Gate_SlitL", g0 + 0.04, g0 + 0.14, 0.14, 0.28, z_thresh + 0.06, z_lintel - 0.14, MAT_DARK)
    _box(p, "ShortReturn_Gate_SlitR", g1 - 0.14, g1 - 0.04, 0.14, 0.28, z_thresh + 0.06, z_lintel - 0.14, MAT_DARK)

    # 3. F7: Articulated bastion face above lintel (relieving arch, shallow panels, pilaster offsets, slit rhythm)
    _box(p, "ShortReturn_Lintel", 0.0, w, -0.18, 0.50, z_lintel, 65.90)
    # Flanking projecting masonry buttress offsets framing the central bay
    for idx, (bu0, bu1) in enumerate(((1.35, 2.05), (7.15, 7.85))):
        _box(p, f"ShortReturn_Offset{idx}", bu0, bu1, -0.38, -0.14, 38.0, 59.40, MAT_WALL)
        _box(p, f"ShortReturn_OffsetCap{idx}", bu0 - 0.05, bu1 + 0.05, -0.42, -0.14, 59.32, 59.56, MAT_TRIM)
        _box(p, f"ShortReturn_Pilaster{idx}", bu0 + 0.08, bu1 - 0.08, -0.30, -0.14, 59.52, 64.75, MAT_WALL)

    # Large shallow pointed blind relieving arch carved in matching masonry above the gate lintel
    sd_pointed_arch_spandrel(
        p,
        "ShortReturn_BlindArch",
        3.15,
        6.85,
        -0.30,
        -0.14,
        z_spring=56.25,
        z_head=59.20,
        z_top=59.60,
        open_width=2.85,
        segs=5,
        mat=MAT_WALL,
        group=GROUP,
    )
    _box(p, "ShortReturn_ArchPierL", 3.15, 3.60, -0.30, -0.14, z_lintel + 0.40, 56.30, MAT_WALL)
    _box(p, "ShortReturn_ArchPierR", 6.40, 6.85, -0.30, -0.14, z_lintel + 0.40, 56.30, MAT_WALL)
    _box(p, "ShortReturn_ArchImpL", 3.10, 3.64, -0.34, -0.14, 56.16, 56.34, MAT_TRIM)
    _box(p, "ShortReturn_ArchImpR", 6.36, 6.90, -0.34, -0.14, 56.16, 56.34, MAT_TRIM)
    # Subtle weathered stringcourse across the bastion face
    _box(p, "ShortReturn_MidBand", 1.25, 7.95, -0.28, -0.14, 59.58, 59.80, MAT_TRIM)

    # Replace the two old square black holes with smaller deeply recessed arched openings (winter 3225,1925 & 3335,1915)
    for i, c_u in enumerate((2.42, 6.72)):
        _box(p, f"ShortReturn_Slit{i}", c_u - 0.24, c_u + 0.24, -0.22, -0.04, 60.75, 61.82, MAT_DARK)
        _box(p, f"ShortReturn_Sill{i}", c_u - 0.42, c_u + 0.42, -0.42, -0.14, 60.58, 60.77, MAT_TRIM)
        _box(p, f"ShortReturn_JambL{i}", c_u - 0.36, c_u - 0.22, -0.36, -0.12, 60.75, 61.58, MAT_TRIM)
        _box(p, f"ShortReturn_JambR{i}", c_u + 0.22, c_u + 0.36, -0.36, -0.12, 60.75, 61.58, MAT_TRIM)
        sd_pointed_arch_spandrel(
            p,
            f"ShortReturn_WinHead{i}",
            c_u - 0.36,
            c_u + 0.36,
            -0.36,
            -0.12,
            z_spring=61.52,
            z_head=61.86,
            z_top=62.06,
            open_width=0.44,
            segs=3,
            mat=MAT_TRIM,
            group=GROUP,
        )
    # Restrained upper arrow-slit rhythm tucked higher beneath the corbel table
    for i, c_u in enumerate((3.88, 5.42)):
        _box(p, f"ShortReturn_Up_Slit{i}", c_u - 0.07, c_u + 0.07, -0.22, -0.06, 63.12, 63.94, MAT_DARK)
        _box(p, f"ShortReturn_UpSill{i}", c_u - 0.17, c_u + 0.17, -0.35, -0.14, 63.00, 63.14, MAT_TRIM)
        _box(p, f"ShortReturn_UpHead{i}", c_u - 0.17, c_u + 0.17, -0.35, -0.14, 63.92, 64.06, MAT_TRIM)
        for sgn, tg in ((-1, "L"), (1, "R")):
            ux = c_u + sgn * 0.115
            _box(p, f"ShortReturn_UpJamb{tg}{i}", ux - 0.05, ux + 0.05, -0.34, -0.14, 63.12, 63.94, MAT_TRIM)

    # Exposed rear face openings & stringcourse (F8)
    _box(p, "ShortReturn_RearString", 0.0, w, d - 0.06, d + 0.16, 59.50, 59.78, MAT_TRIM)
    for i, c_u in enumerate((2.85, 6.35)):
        _box(p, f"ShortReturn_Rear_Slit{i}", c_u - 0.16, c_u + 0.16, d - 0.08, d + 0.06, 60.60, 62.20, MAT_DARK)
        _box(p, f"ShortReturn_RearSill{i}", c_u - 0.29, c_u + 0.29, d - 0.04, d + 0.22, 60.44, 60.62, MAT_TRIM)
        _box(p, f"ShortReturn_RearHead{i}", c_u - 0.29, c_u + 0.29, d - 0.04, d + 0.22, 62.18, 62.36, MAT_TRIM)
        for sgn, tg in ((-1, "L"), (1, "R")):
            ux = c_u + sgn * 0.215
            _box(p, f"ShortReturn_RearJamb{tg}{i}", ux - 0.06, ux + 0.06, d - 0.04, d + 0.20, 60.60, 62.20, MAT_TRIM)

    # 4. F7: Compact stepped tapered parapet corbels & articulated crenellated crest on all 4 sides
    # Span trimmed to [0.80, length - 0.80] (embedded solidly inside the 4 corner turrets of radius 1.32-1.76 m)
    # so adjacent sides NEVER overlap coplanarly at the 4 corners!
    for i in range(4):
        a = ShellBuilder()
        length = d if i % 2 else w
        u_lo, u_hi = 0.80, length - 0.80
        # Continuous overhanging machicolation lip & breastwork wall (cleanly below Deck top z=66.50)
        _box(a, f"ShortReturn_Lip{i}", u_lo, u_hi, -0.70, 0.42, 65.94, 66.44, MAT_TRIM)
        _box(a, f"ShortReturn_Wall{i}", u_lo, u_hi, -0.60, 0.10, 66.44, 67.12, MAT_WALL)
        _box(a, f"ShortReturn_SillCoping{i}", u_lo, u_hi, -0.66, 0.16, 67.12, 67.22, MAT_TRIM)

        # 9 compact 2-tier stepped tapered corbel brackets (height 1.18 m, NOT 1.89 m vertical teeth!)
        us = np.linspace(1.85, length - 1.85, 9)
        for j, u in enumerate(us):
            var = ((j * 5) % 3 - 1) * 0.02
            # Lower tapered cantilever step
            _box(a, f"ShortReturn_CorbelLo{i}_{j}", u - 0.11 - var, u + 0.11 + var, -0.52, 0.34, 64.78 + var, 65.40, MAT_TRIM)
            # Upper wider bearing head carrying the lip
            _box(a, f"ShortReturn_CorbelHi{i}_{j}", u - 0.17 - var, u + 0.17 + var, -0.78, 0.34, 65.36, 65.94, MAT_TRIM)
            # Discrete recessed machicolation throat strictly between brackets
            if j < len(us) - 1:
                um = 0.5 * (u + us[j + 1])
                _box(a, f"ShortReturn_Throat_Slit{i}_{j}", um - 0.14, um + 0.14, -0.34, -0.14, 65.38, 65.92, MAT_DARK)

        # Stepped taller central watch-merlon flanked by lower side merlons with returned copings
        for j, (u, hw_m, top) in enumerate(
            (
                (2.25, 0.62, 67.74),
                (length * 0.50, 0.92 if i == 0 else 0.70, 68.38 if i == 0 else 68.18),
                (length - 2.25, 0.62, 67.74),
            )
        ):
            _box(a, f"ShortReturn_Merlon{i}_{j}", u - hw_m, u + hw_m, -0.60, 0.10, 67.22, top - 0.11, MAT_WALL)
            _box(a, f"ShortReturn_Cap{i}_{j}", u - hw_m - 0.08, u + hw_m + 0.08, -0.68, 0.18, top - 0.12, top - 0.04, MAT_TRIM)
            _box(a, f"ShortReturn_CapTop{i}_{j}", u - hw_m - 0.03, u + hw_m + 0.03, -0.63, 0.13, top - 0.05, top + 0.04, MAT_TRIM)
            # Returned vertical cheek stones (strictly between SillCoping top & Cap bottom -> zero coplanar tie)
            for sgn, tg in ((-1, "L"), (1, "R")):
                _box(a, f"ShortReturn_Ret{tg}{i}_{j}", u + sgn * (hw_m + 0.01) - 0.04, u + sgn * (hw_m + 0.01) + 0.04, -0.63, 0.13, 67.22, top - 0.13, MAT_TRIM)

        _place(p, a, [(0.0, 0.0), (w, 0.0), (w, d), (0.0, d)][i], 90 * i)

    # 5. F6: Four cluster turrets with distinct near-pair vs far-pair crowns (NO open tooth-grilles!)
    # Taller solid crown drum walls (parapet_h=1.22 near / 1.12 far) with crisp shorter merlons matching winter.
    for cname, u, v, r_sh, r_cr, z_cb, z_pb, z_top, is_near in CLUSTER_SPECS:
        crenellated_drum(
            p,
            cname,
            u,
            v,
            r_sh,
            r_cr,
            38.0,
            z_cb,
            z_pb,
            z_top,
            sides=16,
            n_merlons=8 if is_near else 7,
            n_corbels=0,
            slit_levels=[(63.40, 64.95)] if is_near else [],
            corbel_style="solid_flare",
            recessed_walk=True,
            returned_coping=True,
            merlon_ratio=0.60 if is_near else 0.54,
            merlon_angle_off=0.0 if is_near else 12.0,
            crown_slit_levels=[(z_pb + 0.30, z_pb + 0.92)] if is_near else [(z_pb + 0.28, z_pb + 0.80)],
            plinth_z=51.5,
            plinth_flare=0.38 if is_near else 0.30,
            parapet_h=1.24 if is_near else 1.12,
        )

        # Distinct collar mouldings: bold double-stepped collar on near pair, clean single collar on far pair
        if is_near:
            p.profile_tower(
                f"{cname}_Collar",
                *xy(u, v),
                [
                    (z_cb + 0.04, r_sh + 0.06, r_sh + 0.06),
                    (z_cb + 0.22, r_sh + 0.34, r_sh + 0.34),
                    (z_cb + 0.38, r_sh + 0.34, r_sh + 0.34),
                    (z_cb + 0.50, r_sh + 0.24, r_sh + 0.24),
                    (z_pb - 0.06, r_cr + 0.14, r_cr + 0.14),
                    (z_pb + 0.10, r_cr + 0.14, r_cr + 0.14),
                    (z_pb + 0.18, r_cr + 0.02, r_cr + 0.02),
                ],
                16,
                VIEW_ANGLE,
                mat=MAT_TRIM,
                group=GROUP,
            )
            # Shaft stringcourses + stepped lower corbelled bartizan shoulder
            for j, z in enumerate((56.85, 62.55, 65.85)):
                p.profile_tower(
                    f"{cname}_Course{j}",
                    *xy(u, v),
                    [
                        (z, r_sh - 0.01, r_sh - 0.01),
                        (z + 0.12, r_sh + 0.12, r_sh + 0.12),
                        (z + 0.26, r_sh + 0.12, r_sh + 0.12),
                        (z + 0.34, r_sh - 0.01, r_sh - 0.01),
                    ],
                    16,
                    VIEW_ANGLE,
                    mat=MAT_TRIM,
                    group=GROUP,
                )
            # Restrained pale shield-shaped stone accent mounted only beneath the near pair (no insignia)
            shield = [
                (-0.48, z_cb + 0.02),
                (0.48, z_cb + 0.02),
                (0.44, z_cb - 0.84),
                (0.0, z_cb - 1.54),
                (-0.44, z_cb - 0.84),
            ]
            rings = [
                [
                    (*xy(u + x * scale, depth), (z_cb - 0.72) + (z - (z_cb - 0.72)) * scale)
                    for x, z in shield
                ]
                for depth, scale in ((-1.32, 1.0), (-1.58, 0.98), (-1.66, 0.84))
            ]
            p.loft_chain(f"{cname}_Shield", rings, MAT_TRIM, GROUP)
        else:
            # Simpler, crisper single collar band on the farther pair (distinct reading from near pair)
            p.profile_tower(
                f"{cname}_Collar",
                *xy(u, v),
                [
                    (z_cb + 0.14, r_sh + 0.08, r_sh + 0.08),
                    (z_cb + 0.34, r_cr + 0.08, r_cr + 0.08),
                    (z_cb + 0.52, r_cr + 0.08, r_cr + 0.08),
                    (z_cb + 0.62, r_cr - 0.02, r_cr - 0.02),
                ],
                16,
                VIEW_ANGLE,
                mat=MAT_TRIM,
                group=GROUP,
            )

    _place(b, p, GATE)

    # Link wall tying Projection cleanly into ShortReturn
    _box(b, "ShortReturn_Link", -4.60, -0.60, 169.40, 171.65, 38.0, 64.90)
    _box(b, "ShortReturn_LinkCap", -4.60, -0.60, 169.25, 171.80, 64.82, 65.16, MAT_TRIM)

    # 6. F8: Resolved right flanking outworks (crenellated RightBastion return + repositioned RightLowDrum)
    # Winter right crenellated return wall spans u=3455..3575, v=1755..2080 (s≈8.5..14.8, d≈171.5..177.2)
    wing = ShellBuilder()
    _box(wing, "RightBastion_Body", -1.60, 5.20, -1.65, 1.95, 38.0, 64.55, MAT_WALL)
    _box(wing, "RightBastion_Plinth", -1.80, 5.45, -2.00, 2.25, 38.0, 53.20, MAT_RETAINING)
    _box(wing, "RightBastion_Deck", -1.45, 5.00, -1.05, 1.65, 64.30, 64.60, MAT_PAVING)
    _box(wing, "RightBastion_Cornice", -1.72, 5.32, -1.82, 2.10, 64.25, 64.65, MAT_TRIM)
    # Prominent vertical front buttress pier (winter u≈3475) + stepped flank buttress
    _box(wing, "RightBastion_Buttress0", 0.05, 1.15, -2.35, -1.50, 38.0, 64.35, MAT_WALL)
    _box(wing, "RightBastion_ButtressCap0", -0.02, 1.22, -2.42, -1.46, 64.28, 64.58, MAT_TRIM)
    _box(wing, "RightBastion_Buttress1", 3.15, 3.95, -2.18, -1.55, 38.0, 61.80, MAT_WALL)
    _box(wing, "RightBastion_ButtressCap1", 3.08, 4.02, -2.25, -1.52, 61.72, 61.98, MAT_TRIM)
    # Stepped crenellated parapet stepping gently down left-to-right (winter v=1760 -> 1790)
    _box(wing, "RightBastion_Parapet", -1.40, 5.15, -1.70, -0.98, 64.55, 65.15, MAT_WALL)
    for k, (u0, u1, zt) in enumerate(((0.10, 1.45, 66.22), (1.95, 3.35, 66.02), (3.85, 5.05, 65.58))):
        _box(wing, f"RightBastion_Merlon{k}", u0, u1, -1.70, -0.98, 65.15, zt - 0.12, MAT_WALL)
        _box(wing, f"RightBastion_Cap{k}", u0 - 0.07, u1 + 0.07, -1.78, -0.90, zt - 0.13, zt, MAT_TRIM)
    # Recessed narrow vertical slit on RightBastion face
    _box(wing, "RightBastion_Slit0", 2.15, 2.45, -1.72, -1.52, 60.40, 62.10, MAT_DARK)
    _box(wing, "RightBastion_SlitSill", 2.02, 2.58, -1.86, -1.54, 60.26, 60.42, MAT_TRIM)
    _box(wing, "RightBastion_SlitHead", 2.02, 2.58, -1.86, -1.54, 62.08, 62.24, MAT_TRIM)
    for sgn, tg in ((-1, "L"), (1, "R")):
        ux = 2.30 + sgn * 0.21
        _box(wing, f"RightBastion_SlitJamb{tg}", ux - 0.065, ux + 0.065, -1.86, -1.54, 60.40, 62.10, MAT_TRIM)

    # Lower stepped curtain wall connecting RightBastion solidly into RightLowDrum
    _box(wing, "RightBastion_LowerWall", 4.60, 10.60, -1.15, 1.25, 36.0, 58.65, MAT_WALL)
    _box(wing, "RightBastion_LowerCap", 4.55, 10.65, -1.28, 1.38, 58.58, 58.90, MAT_TRIM)
    _box(wing, "RightBastion_LowerDeck", 4.70, 10.40, -0.75, 1.05, 58.35, 58.66, MAT_PAVING)
    _place(b, wing, (9.40, 173.40), 31.0)

    # RightLowDrum positioned directly at winter low right bastion drum (u=3590..3710, v=1885..2040)
    crenellated_drum(
        b,
        "RightLowDrum",
        17.05,
        177.80,
        2.06,
        2.36,
        36.0,
        58.92,
        59.62,
        61.18,
        sides=14,
        n_merlons=7,
        n_corbels=14,
        slit_levels=[(56.20, 57.55)],
        corbel_style="shallow_ring",
        recessed_walk=True,
        returned_coping=True,
        merlon_ratio=0.58,
        plinth_z=52.5,
        plinth_flare=0.36,
        parapet_h=0.64,
    )


def _shed(b, name, x, d, width, depth, eave, rise, overhang=0.22):
    """Lean-to / lower stone skirt roof with verge coping & drip edge seated against the wall."""
    _box(b, name, x - width / 2, x + width / 2, d, d + depth, 38.0, eave)
    # Battered foundation plinth seated into rock outcrop
    _box(b, name + "Plinth", x - width / 2 - 0.18, x + width / 2 + 0.18, d - 0.24, d + depth, 38.0, 52.8, MAT_RETAINING)
    for label, profile, material in (
        (
            "Rake",
            [(d, eave - 0.04), (d + depth, eave - 0.04), (d + depth, eave + rise)],
            MAT_WALL,
        ),
        (
            "Roof",
            [
                (d - overhang, eave - overhang * 0.85),
                (d + depth, eave + rise - 0.04),
                (d + depth, eave + rise + 0.16),
                (d - overhang, eave + 0.14 - overhang * 0.85),
            ],
            MAT_SLATE,
        ),
    ):
        w = width / 2 + (0.16 if label == "Roof" else 0.0)
        b.loft(
            name + label,
            *[[(*xy(u, v), z) for v, z in profile] for u in (x - w, x + w)],
            material,
            GROUP,
        )
    # Stone drip flashing along the ridge where the lean-to meets the parent wall
    _box(b, name + "Flashing", x - width / 2 - 0.18, x + width / 2 + 0.18, d + depth - 0.22, d + depth + 0.16, eave + rise + 0.04, eave + rise + 0.28, MAT_TRIM)
    # Stepped stone verge coping on both side cheeks
    for side, tag in ((-1, "L"), (1, "R")):
        ux = x + side * (width / 2 + 0.08)
        b.loft(
            name + f"Verge{tag}",
            [
                (*xy(ux - 0.11, d - overhang), eave - overhang * 0.85 + 0.04),
                (*xy(ux + 0.11, d - overhang), eave - overhang * 0.85 + 0.04),
                (*xy(ux + 0.11, d - overhang), eave - overhang * 0.85 + 0.26),
                (*xy(ux - 0.11, d - overhang), eave - overhang * 0.85 + 0.26),
            ],
            [
                (*xy(ux - 0.11, d + depth), eave + rise + 0.06),
                (*xy(ux + 0.11, d + depth), eave + rise + 0.06),
                (*xy(ux + 0.11, d + depth), eave + rise + 0.28),
                (*xy(ux - 0.11, d + depth), eave + rise + 0.28),
            ],
            MAT_TRIM,
            GROUP,
        )


def _wall(b):
    """F4 + F5 + F8: Articulated curtain wall, stepped raking fore-wall, outshot & projecting guard bay."""
    z_found = P5_DATUMS["enclosure_found_z"]

    # 1. F4: Articulated Curtain Wall (Drum -> Projection) breaking the uninterrupted even stripe.
    # Terminates into Projection's rear-left flank (s=-7.55, d=168.12) so Projection's front-left
    # arched return opening remains 100% open & unobstructed while preserving solid wall overlap!
    p0 = np.array(P5_DATUMS["front_wall_p0"], dtype=float)  # (-30.80, 170.50) embeds solidly in Drum
    p1 = np.array((-7.55, 168.12), dtype=float)  # Embeds solidly into Projection rear-left flank
    w0, w1 = xy(*p0), xy(*p1)
    vec = w1 - w0
    length = float(np.linalg.norm(vec))
    yaw = float(np.degrees(np.arctan2(vec[1], vec[0])))
    u_dir = vec / length
    n_dir = np.array([-u_dir[1], u_dir[0]])  # Points +D (inward/rear)
    thick = 1.72
    hw = thick / 2.0
    z_base_l, z_base_r = 63.10, 64.80

    # Continuous solid lower curtain body (keeps Drum & Projection overlaps and daylight gap behind!)
    c_fl, c_fr = w0 - n_dir * hw, w1 - n_dir * hw
    c_br, c_bl = w1 + n_dir * hw, w0 + n_dir * hw
    b.loft(
        "FrontWall_Body",
        [(*c_fl, z_found), (*c_fr, z_found), (*c_br, z_found), (*c_bl, z_found)],
        [(*c_fl, z_base_l - 0.35), (*c_fr, z_base_r - 0.35), (*c_br, z_base_r - 0.35), (*c_bl, z_base_l - 0.35)],
        mat=MAT_WALL,
        group=GROUP,
    )

    # Stepped parapet bays (6 horizontal level-stepped bays matching winter x=2390..2940!)
    # Each bay has its own level sill, subtle overhang lip, merlon, returned cap, and supported inner wall-walk.
    bay_edges = [0.00, 0.22, 0.36, 0.51, 0.66, 0.81, 1.00]
    bay_z = [63.26, 63.54, 63.84, 64.14, 64.46, 64.78]
    for i in range(6):
        ta, tb = bay_edges[i], bay_edges[i + 1]
        tm = 0.5 * (ta + tb)
        seg_l = (tb - ta) * length
        zb = bay_z[i]
        # Stepped upper wall tier + horizontal outer overhang lip (replaces continuous tilted stripe!)
        ctr = w0 + tm * vec
        b.box(f"FrontWall_Bay{i}", float(ctr[0]), float(ctr[1]), seg_l, thick - 0.02, zb - 0.65, zb, yaw, MAT_WALL, GROUP)
        lip_c = ctr - n_dir * (hw + 0.08)
        b.box(f"FrontWall_Lip{i}", float(lip_c[0]), float(lip_c[1]), seg_l, 0.34, zb - 0.30, zb + 0.03, yaw, MAT_TRIM, GROUP)
        # Level crenel sill coping along the bay
        sill_c = ctr - n_dir * (hw - 0.34)
        b.box(f"FrontWall_Sill{i}", float(sill_c[0]), float(sill_c[1]), seg_l, 0.80, zb - 0.01, zb + 0.10, yaw, MAT_TRIM, GROUP)

        # Supported inner parapet wall-walk deck behind the merlons (projects inward only 0.26 m, keeping >1.5 m gap!)
        walk_c = ctr + n_dir * (hw - 0.38)
        b.box(f"FrontWall_WallWalk{i}", float(walk_c[0]), float(walk_c[1]), seg_l, 1.24, zb - 0.92, zb - 0.64, yaw, MAT_PAVING, GROUP)
        curb_c = ctr + n_dir * (hw + 0.18)
        b.box(f"FrontWall_WalkCurb{i}", float(curb_c[0]), float(curb_c[1]), seg_l, 0.22, zb - 0.96, zb - 0.54, yaw, MAT_TRIM, GROUP)

        # Level merlon with finer bevelled cap and returned coping stones (keep ends clear of Drum/Projection)
        m_start = max(ta + 0.02, 0.115 if i == 0 else ta + 0.015)
        m_end = min(tb - 0.02, 0.945 if i == 5 else tb - 0.015)
        m_mid = 0.5 * (m_start + m_end)
        m_w = max(1.65, (m_end - m_start) * length - 0.55)
        mc = w0 + m_mid * vec - n_dir * (hw - 0.36)
        zt = zb + 0.86
        b.box(f"FrontWall_Merlon{i}", float(mc[0]), float(mc[1]), m_w, 0.72, zb + 0.10, zt - 0.12, yaw, MAT_WALL, GROUP)
        b.box(f"FrontWall_Cap{i}", float(mc[0]), float(mc[1]), m_w + 0.14, 0.86, zt - 0.13, zt - 0.04, yaw, MAT_TRIM, GROUP)
        b.box(f"FrontWall_CapTop{i}", float(mc[0]), float(mc[1]), m_w + 0.04, 0.76, zt - 0.05, zt + 0.03, yaw, MAT_TRIM, GROUP)
        for sgn, tg in ((-1, "L"), (1, "R")):
            rc = mc + sgn * (m_w * 0.50 + 0.02) * u_dir
            b.box(f"FrontWall_MerlonRet{tg}{i}", float(rc[0]), float(rc[1]), 0.09, 0.76, zb + 0.10, zt - 0.14, yaw, MAT_TRIM, GROUP)

    # Irregular vertical masonry offsets / stepped buttress pilasters (all strictly clear of Outshot!)
    for idx, (t_p, pw, pd_out, z_top_p) in enumerate(((0.46, 0.96, 0.28, 63.20), (0.67, 1.08, 0.30, 63.82), (0.86, 0.88, 0.25, 64.32))):
        pc = w0 + t_p * vec - n_dir * (hw + pd_out * 0.45)
        b.box(f"FrontWall_Pilaster{idx}", float(pc[0]), float(pc[1]), pw, pd_out + 0.20, z_found, z_top_p, yaw, MAT_WALL, GROUP)
        b.box(f"FrontWall_PilasterCap{idx}", float(pc[0]), float(pc[1]), pw + 0.10, pd_out + 0.28, z_top_p - 0.04, z_top_p + 0.16, yaw, MAT_TRIM, GROUP)

    # Projecting stone water-spouts / drains at verified winter stations (u≈2415, 2685, 2860)
    for idx, (t_d, proj_len) in enumerate(((0.17, 0.72), (0.52, 0.84), (0.79, 0.82))):
        zb_d = z_base_l + t_d * (z_base_r - z_base_l) - 0.88
        dc = w0 + t_d * vec - n_dir * (hw + proj_len * 0.45)
        b.box(f"FrontWall_DrainCorbel{idx}", float(dc[0]), float(dc[1]), 0.42, proj_len * 0.78, zb_d - 0.42, zb_d, yaw, MAT_TRIM, GROUP)
        b.box(f"FrontWall_DrainSpout{idx}", float(dc[0]), float(dc[1]), 0.34, proj_len, zb_d - 0.06, zb_d + 0.22, yaw, MAT_TRIM, GROUP)
        sc_d = w0 + t_d * vec - n_dir * (hw + proj_len * 0.82)
        b.box(f"FrontWall_Drain_Slit{idx}", float(sc_d[0]), float(sc_d[1]), 0.16, 0.20, zb_d + 0.02, zb_d + 0.16, yaw, MAT_DARK, GROUP)

    # Paved inner walk apron behind FrontWall (Z=50.02) with deliberate F8 stone curbs & paving stops!
    sd_box(b, "FrontWall_InnerApron", -29.80, -5.60, 169.35, 173.25, z_found, 50.02, MAT_PAVING, GROUP)
    sd_box(b, "FrontWall_ApronCurbBack", -29.90, -5.50, 173.15, 173.48, 49.75, 50.10, MAT_TRIM, GROUP)
    sd_box(b, "FrontWall_ApronStopL", -30.10, -29.65, 169.35, 173.48, 49.75, 50.14, MAT_TRIM, GROUP)
    sd_box(b, "FrontWall_ApronStopR", -5.85, -5.40, 169.35, 173.48, 49.75, 50.14, MAT_TRIM, GROUP)

    # 2. F4: Articulated raking retaining fore-wall (breaking the old solid diagonal edge with
    # offset raked weathered coping, level intermediate bench + piers, and rock-fitted lower steps;
    # classified as weathered retaining coping & bench — no invented stair!).
    # Right raked coping run in 2 offset weathered segments (winter (2945,1915)->(2865,1972))
    for k, (sa, za, sb, zb, d_fr) in enumerate(
        (
            (-11.00, 59.65, -9.15, 60.75, 165.48),
            (-9.20, 60.72, -7.25, 61.95, 165.36),
        )
    ):
        for suffix, bot, mat in (("", z_found, MAT_RETAINING), ("Cap", None, MAT_TRIM)):
            df = d_fr if bot else (d_fr - 0.14)
            quad = [(sa, df, za), (sb, df, zb), (sb, 168.90, zb), (sa, 168.90, za)]
            b.loft(
                f"FrontWall_TerraceHi{k}" + suffix,
                [(*xy(u, dv), bot if bot is not None else top - 0.04) for u, dv, top in quad],
                [(*xy(u, dv), top if bot is not None else top + 0.16) for u, dv, top in quad],
                mat,
                GROUP,
            )
    # Intermediate level shelf / offset landing (s=-15.4..-10.95, z=59.50) with projecting buttress piers
    _box(b, "FrontWall_TerraceMid", -15.40, -10.95, 165.25, 168.95, z_found, 59.48, MAT_RETAINING)
    _box(b, "FrontWall_TerraceMidCap", -15.50, -10.90, 165.10, 169.00, 59.42, 59.64, MAT_TRIM)
    _box(b, "FrontWall_TerracePier0", -11.55, -10.65, 164.72, 165.52, z_found, 59.54, MAT_RETAINING)
    _box(b, "FrontWall_TerracePierCap0", -11.62, -10.58, 164.64, 165.58, 59.46, 59.70, MAT_TRIM)
    # Left descending broken coping steps meeting the rock outcrop (s=-15.4..-20.2, z=59.1..56.7)
    for k in range(5):
        s_hi = -15.35 - k * 0.96
        s_lo = s_hi - 1.00
        z_top = 59.12 - k * 0.48
        d_fr = 165.36 - (0.10 if k % 2 else 0.0)
        _box(b, f"FrontWall_TerraceLo{k}", s_lo, s_hi, d_fr, 169.00, z_found, z_top, MAT_RETAINING)
        _box(b, f"FrontWall_TerraceLoCap{k}", s_lo - 0.05, s_hi + 0.05, d_fr - 0.14, 169.04, z_top - 0.04, z_top + 0.15, MAT_TRIM)
    _box(b, "FrontWall_TerracePier1", -16.10, -15.25, 164.78, 165.55, z_found, 58.96, MAT_RETAINING)
    _box(b, "FrontWall_TerracePierCap1", -16.18, -15.18, 164.70, 165.62, 58.90, 59.16, MAT_TRIM)

    # 3. F4: Lower pitched roof tucked against Drum & FrontWall (matched to winter u=2420..2580, v=1965..2065)
    _shed(b, "FrontWall_Outshot", -22.45, 164.55, 5.25, 4.75, 57.15, 2.70, overhang=0.24)
    _box(b, "FrontWall_Outshot_Slit", -22.65, -22.25, 164.48, 164.66, 55.45, 56.30, MAT_DARK)
    _box(b, "FrontWall_Outshot_SlitSill", -22.77, -22.13, 164.33, 164.60, 55.31, 55.47, MAT_TRIM)
    _box(b, "FrontWall_Outshot_SlitHead", -22.77, -22.13, 164.33, 164.60, 56.28, 56.44, MAT_TRIM)
    for sgn, tg in ((-1, "L"), (1, "R")):
        ox = -22.45 + sgn * 0.255
        _box(b, f"FrontWall_Outshot_SlitJamb{tg}", ox - 0.06, ox + 0.06, 164.34, 164.60, 55.45, 56.30, MAT_TRIM)

    # 4. F5: Projecting Guard Bay (rebuilt with real deep piers, turned sill, recessed left return,
    # articulated roof hips, drip line, and integrated lower skirt; tip held near winter (3015,1755))
    bay = ShellBuilder()
    ps0 = P5_DATUMS["projection_s0"]  # -7.80
    ps1 = P5_DATUMS["projection_s1"]  # -3.40
    pd0 = P5_DATUMS["projection_d0"]  # 166.80
    pd1 = P5_DATUMS["projection_d1"]  # 171.80
    peave = P5_DATUMS["projection_eave_z"]  # 65.50
    ppeak = P5_DATUMS["projection_peak_z"] + 0.08  # 67.56 -> within ~1.5 px of (3015,1755)
    pm = 0.5 * (ps0 + ps1)  # -5.60

    # Deep bedrock foundation & battered rock-seated plinth (seamless from 38 m up into shaft)
    _box(bay, "Projection_Foundation", ps0 - 0.25, ps1 + 0.25, pd0 - 0.25, pd1 + 0.25, z_found, 49.85, MAT_DARK)
    bay.loft(
        "Projection_Plinth",
        *[
            [
                (*xy(u, v), z)
                for u, v in (
                    (ps0 - r, pd0 - r),
                    (ps1 + r, pd0 - r),
                    (ps1 + r, pd1 + r * 0.5),
                    (ps0 - r, pd1 + r * 0.5),
                )
            ]
            for z, r in ((38.0, 0.58), (54.40, 0.08))
        ],
        MAT_RETAINING,
        GROUP,
    )

    # Solid core & lower shaft (up to sill z=62.35; inner solid core behind deep 0.52 m window reveals)
    _box(bay, "Projection_FrontLow", ps0, ps1, pd0, pd1, 49.85, 62.35, MAT_WALL)
    _box(bay, "Projection_Body", ps0 + 0.58, ps1, pd0 + 0.56, pd1, 62.30, peave - 0.03, MAT_WALL)

    # Continuous projecting sill & weathered drip course turning cleanly around front, left, right & rear!
    _box(bay, "Projection_FrontSill", ps0 - 0.20, ps1 + 0.20, pd0 - 0.20, pd1 + 0.16, 62.18, 62.46, MAT_TRIM)
    _box(bay, "Projection_DripBand", ps0 - 0.14, ps1 + 0.14, pd0 - 0.14, pd1 + 0.12, 59.64, 59.86, MAT_TRIM)

    # Paired front lights deeply recessed behind substantial stone piers (winter 3031,1870 & 3061,1870)
    # Pier widths: L=0.96 m, M=0.60 m, R=0.96 m -> two 0.94 m bays with 0.68 m clear recessed lights
    l_end = ps0 + 0.96
    m_lo, m_hi = pm - 0.30, pm + 0.30
    r_beg = ps1 - 0.96
    _box(bay, "Projection_FrontPierL", ps0, l_end, pd0, pd0 + 0.60, 62.40, peave, MAT_WALL)
    _box(bay, "Projection_FrontPierM", m_lo, m_hi, pd0, pd0 + 0.60, 62.40, peave, MAT_WALL)
    _box(bay, "Projection_FrontPierR", r_beg, ps1, pd0, pd0 + 0.60, 62.40, peave, MAT_WALL)

    # Stepped inner stone jambs, imposts & pointed arch spandrels (0.50 m reveal depth!)
    for idx, (a0, a1, tag) in enumerate(((l_end, m_lo, "L"), (m_hi, r_beg, "R"))):
        # Recessed glass pane strictly 0.46 m behind front pier plane (finish_lower -> GLASS)
        _box(bay, f"Projection_FrontBack{tag}", a0 + 0.08, a1 - 0.08, pd0 + 0.46, pd0 + 0.60, 62.42, 64.46, MAT_DARK)
        # Inner recessed stone jamb cheeks
        _box(bay, f"Projection_Jamb{tag}0", a0 - 0.04, a0 + 0.12, pd0 + 0.08, pd0 + 0.50, 62.42, 63.76, MAT_TRIM)
        _box(bay, f"Projection_Jamb{tag}1", a1 - 0.12, a1 + 0.04, pd0 + 0.08, pd0 + 0.50, 62.42, 63.76, MAT_TRIM)
        _box(bay, f"Projection_Impost{tag}0", a0 - 0.08, a0 + 0.16, pd0 - 0.04, pd0 + 0.50, 63.68, 63.84, MAT_TRIM)
        _box(bay, f"Projection_Impost{tag}1", a1 - 0.16, a1 + 0.08, pd0 - 0.04, pd0 + 0.50, 63.68, 63.84, MAT_TRIM)
        sd_pointed_arch_spandrel(
            bay,
            f"Projection_Arch{tag}",
            a0,
            a1,
            pd0,
            pd0 + 0.52,
            z_spring=63.72,
            z_head=64.52,
            z_top=peave,
            open_width=(a1 - a0) - 0.24,
            segs=4,
            mat=MAT_TRIM,
            group=GROUP,
        )

    # Real recessed arched opening on left return face (strictly forward of FrontWall, 100% visible
    # in Camera A at winter (2970,1850), Camera B, and low oblique!)
    d_op0, d_op1 = pd0 + 0.66, pd0 + 2.02
    _box(bay, "Projection_SidePierF", ps0, ps0 + 0.58, pd0 + 0.56, d_op0, 62.40, peave - 0.01, MAT_WALL)
    _box(bay, "Projection_SidePierB", ps0, ps0 + 0.58, d_op1, pd1, 62.40, peave - 0.01, MAT_WALL)
    _box(bay, "Projection_SideJambF", ps0 + 0.08, ps0 + 0.52, d_op0 - 0.04, d_op0 + 0.14, 62.42, 63.84, MAT_TRIM)
    _box(bay, "Projection_SideJambB", ps0 + 0.08, ps0 + 0.52, d_op1 - 0.14, d_op1 + 0.04, 62.42, 63.84, MAT_TRIM)
    sd_pointed_arch_spandrel(
        bay,
        "Projection_SideArch",
        ps0,
        ps0 + 0.52,
        d_op0,
        d_op1,
        z_spring=63.80,
        z_head=64.72,
        z_top=peave,
        open_width=(d_op1 - d_op0) - 0.28,
        segs=4,
        along_d=True,
        mat=MAT_TRIM,
        group=GROUP,
    )
    # Recessed glass panel strictly 0.48 m inside the left return reveal (finish_lower -> GLASS)
    _box(bay, "Projection_LeftNiche", ps0 + 0.48, ps0 + 0.62, d_op0 + 0.10, d_op1 - 0.10, 62.44, 64.68, MAT_DARK)

    # Articulated rear return slit (visible from enclosure_walk / plan.png)
    _box(bay, "Projection_Rear_Slit", pm - 0.14, pm + 0.14, pd1 - 0.10, pd1 + 0.06, 62.80, 64.20, MAT_DARK)
    _box(bay, "Projection_RearSill", pm - 0.28, pm + 0.28, pd1 - 0.06, pd1 + 0.22, 62.66, 62.82, MAT_TRIM)
    _box(bay, "Projection_RearHead", pm - 0.28, pm + 0.28, pd1 - 0.06, pd1 + 0.22, 64.18, 64.34, MAT_TRIM)
    for sgn, tg in ((-1, "L"), (1, "R")):
        rx = pm + sgn * 0.20
        _box(bay, f"Projection_RearJamb{tg}", rx - 0.065, rx + 0.065, pd1 - 0.06, pd1 + 0.20, 62.80, 64.20, MAT_TRIM)

    # Projecting stepped eave cornice, corner drip corbels & articulated hipped slate roof
    _box(bay, "Projection_Cornice", ps0 - 0.24, ps1 + 0.24, pd0 - 0.24, pd1 + 0.22, peave - 0.28, peave + 0.04, MAT_TRIM)
    _box(bay, "Projection_EaveDrip", ps0 - 0.30, ps1 + 0.30, pd0 - 0.30, pd1 + 0.26, peave - 0.06, peave + 0.08, MAT_TRIM)
    for sx in (ps0 - 0.18, ps1 + 0.18):
        for sy in (pd0 - 0.18, pd1 + 0.16):
            _box(bay, f"Projection_Corbel_{sx:.1f}_{sy:.1f}", sx - 0.14, sx + 0.14, sy - 0.14, sy + 0.14, peave - 0.48, peave - 0.06, MAT_TRIM)

    # Hipped slate roof + four articulated hip ridges stopping cleanly just below apex (3015,1755)
    e0, e1, ed0, ed1 = ps0 - 0.24, ps1 + 0.24, pd0 - 0.24, pd1 + 0.24
    bay.hip_roof(
        "ProjectionCap",
        *xy(0.5 * (e0 + e1), 0.5 * (ed0 + ed1)),
        e1 - e0,
        ed1 - ed0,
        peave + 0.06,
        ppeak,
        inset_u=2.05,
        inset_n=2.35,
        angle=VIEW_ANGLE,
        mat=MAT_SLATE,
        group=GROUP,
    )
    # Raised slate hip rolls descending from near peak to all four eaves (staggered top Z -> zero coplanar apex tie)
    for hi, (hx, hy) in enumerate(((e0, ed0), (e1, ed0), (e1, ed1), (e0, ed1))):
        z_hi = ppeak - 0.05 - 0.005 * hi
        bay.loft(
            f"ProjectionCap_Hip{hi}",
            [
                (*xy(hx - 0.09, hy - 0.09), peave + 0.04),
                (*xy(hx + 0.09, hy - 0.09), peave + 0.04),
                (*xy(hx + 0.09, hy + 0.09), peave + 0.04),
                (*xy(hx - 0.09, hy + 0.09), peave + 0.04),
            ],
            [
                (*xy(pm - 0.08, 0.5 * (ed0 + ed1) - 0.08), z_hi),
                (*xy(pm + 0.08, 0.5 * (ed0 + ed1) - 0.08), z_hi),
                (*xy(pm + 0.08, 0.5 * (ed0 + ed1) + 0.08), z_hi),
                (*xy(pm - 0.08, 0.5 * (ed0 + ed1) + 0.08), z_hi),
            ],
            MAT_TRIM,
            GROUP,
        )

    # Integrated lower weathered skirt / apron (replaces pasted-on lean-to & hard vertical seam!)
    _shed(bay, "Projection_Apron", pm, pd0 - 1.78, 4.44, 1.92, 58.32, 1.24, overhang=0.20)
    # 3 narrower, deeply recessed stone loops on the lower skirt (replaces 4 cartoon black blocks)
    for i, x_s in enumerate((pm - 1.22, pm - 0.06, pm + 1.18)):
        _box(bay, f"Projection_Apron_Slit{i}", x_s - 0.11, x_s + 0.11, pd0 - 1.82, pd0 - 1.66, 56.68, 57.58, MAT_DARK)
        _box(bay, f"Projection_ApronSill{i}", x_s - 0.22, x_s + 0.22, pd0 - 1.96, pd0 - 1.68, 56.56, 56.70, MAT_TRIM)
        _box(bay, f"Projection_ApronHead{i}", x_s - 0.22, x_s + 0.22, pd0 - 1.96, pd0 - 1.68, 57.56, 57.70, MAT_TRIM)
        for sgn, tg in ((-1, "L"), (1, "R")):
            sx = x_s + sgn * 0.165
            _box(bay, f"Projection_ApronJamb{tg}{i}", sx - 0.06, sx + 0.06, pd0 - 1.95, pd0 - 1.68, 56.68, 57.58, MAT_TRIM)

    _place(b, bay, (-5.60, 168.80), pivot=(-5.60, 169.30))


def _drum(b):
    """F1 + F2 + F8: Main corbelled drum (2231,1668) & distinct lower left satellite turret."""
    # Main Drum: crown centre (-33.6, 173, 70) -> A (2229.5, 1667.2), within 1.7 px of (2231,1668)!
    # Shortened stepped tapered cantilevers (z=66.22..67.90 vs old 65.52..67.91),
    # discrete dark recessed throat slots, continuous outer lip, recessed walk & returned coping.
    sc_d, dc_d = P5_DATUMS["drum_s"], P5_DATUMS["drum_d"]  # -33.60, 173.00
    crenellated_drum(
        b,
        "Drum",
        sc_d,
        dc_d,
        4.48,
        5.36,
        38.0,
        66.22,
        67.92,
        P5_DATUMS["drum_crown_z"],  # 70.00
        sides=36,
        n_merlons=12,
        n_corbels=36,
        slit_levels=[(59.35, 60.45)],
        corbel_style="stepped",
        recessed_walk=True,
        returned_coping=True,
        merlon_ratio=0.60,
        plinth_z=51.0,
        plinth_flare=0.42,
        parapet_h=0.98,
    )
    # Subtle weathered necking offset under the tapered corbel feet & lower shaft offset (no duplicate lip!)
    for i, (z, r) in enumerate(((56.90, 4.66), (65.96, 4.62))):
        b.profile_tower(
            f"Drum_String{i}",
            *xy(sc_d, dc_d),
            [
                (z, r - 0.16, r - 0.16),
                (z + 0.14, r, r),
                (z + 0.26, r, r),
                (z + 0.36, r - 0.14, r - 0.14),
            ],
            36,
            VIEW_ANGLE,
            mat=MAT_TRIM,
            group=GROUP,
        )

    # F2: Several small seated vertical accents rising from far-rim merlon copings (matching winter
    # u≈2218, 2255, 2305, 2158; keeping Drum_Finial1 for test_rear_finishes -> METAL!).
    # Merlon j centre azimuth in S,D plane is (j + 0.5) * 2*pi / 12 (0=+S right, pi/2=+D back).
    cx_d, cy_d = xy(sc_d, dc_d)
    cx_d, cy_d = float(cx_d), float(cy_d)
    for fid, merlon_idx, h_finial, rad_f in (
        (1, 2, 1.85, 0.24),  # Taller slender accent near winter (2305,1585)
        (2, 3, 1.05, 0.18),  # Mid-far slender accent near winter (2255,1612)
        (3, 4, 1.15, 0.19),  # Far-centre accent near winter (2218,1605)
        (4, 5, 0.85, 0.16),  # Subtle far-left accent near winter (2165,1618)
    ):
        ang_deg = VIEW_ANGLE + (merlon_idx + 0.5) * (360.0 / 12)
        fx, fy = local_xy(cx_d, cy_d, 5.00, 0.0, ang_deg)
        # Seated moulded stone plinth block on the merlon cap so finial never floats
        b.box(f"Drum_FinialBase{fid}", fx, fy, 0.38, 0.38, 69.88, 70.14, ang_deg, MAT_TRIM, GROUP)
        b.pyramid(
            f"Drum_Finial{fid}",
            fx,
            fy,
            rad_f,
            rad_f,
            70.10,
            70.10 + h_finial,
            6,
            ang_deg,
            0.0,
            MAT_SLATE,
            GROUP,
        )

    # F2 + F8: Distinct lower side turret (DrumLeftBastion) — repositioned to snap onto winter
    # u≈1995..2095, top v≈1715, collar v≈1778, with compact shallow_ring collar & rear tie wall!
    sc_l, dc_l = -39.20, 175.30
    crenellated_drum(
        b,
        "DrumLeftBastion",
        sc_l,
        dc_l,
        2.62,
        2.98,
        38.0,
        64.68,
        65.58,
        67.48,
        sides=20,
        n_merlons=8,
        n_corbels=16,
        slit_levels=[(60.40, 61.55)],
        corbel_style="shallow_ring",
        recessed_walk=True,
        returned_coping=True,
        merlon_ratio=0.58,
        plinth_z=51.5,
        plinth_flare=0.36,
        parapet_h=0.68,
    )
    # Crisp horizontal belt courses matching winter (v≈1835 & v≈1870)
    for z in (61.75, 63.65):
        b.profile_tower(
            f"DrumLeftBastion_Band{z}",
            *xy(sc_l, dc_l),
            [
                (z, 2.61, 2.61),
                (z + 0.08, 2.76, 2.76),
                (z + 0.22, 2.76, 2.76),
                (z + 0.28, 2.61, 2.61),
            ],
            20,
            VIEW_ANGLE,
            mat=MAT_TRIM,
            group=GROUP,
        )
    # Small seated vertical accent on satellite turret crown (winter u≈2045, v≈1700)
    cx_l, cy_l = xy(sc_l, dc_l)
    ax_l, ay_l = local_xy(float(cx_l), float(cy_l), 2.72, 0.0, VIEW_ANGLE + 90.0)
    b.box("DrumLeftBastion_AccentBase", ax_l, ay_l, 0.30, 0.30, 67.20, 67.42, VIEW_ANGLE, MAT_TRIM, GROUP)
    b.pyramid("DrumLeftBastion_Accent", ax_l, ay_l, 0.16, 0.16, 67.38, 68.30, 6, VIEW_ANGLE, 0.0, MAT_TRIM, GROUP)
    # Rear linking wall tying DrumLeftBastion solidly behind Drum (winter u≈2010..2095, v≈1695)
    _box(b, "DrumLeftBastion_RearLink", -40.20, -34.40, 176.50, 178.40, 38.0, 66.20, MAT_WALL)
    _box(b, "DrumLeftBastion_RearLinkCap", -40.25, -34.35, 176.38, 178.52, 66.15, 66.42, MAT_TRIM)


def build(b):
    _drum(b)
    _wall(b)
    _house(b)
    _bastion(b)
