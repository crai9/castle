"""Rear winter foreground in metres. The gables and corner towers share a skewed plan.

D is distance away from camera A on the horizontal. Winter constrains the roof
laps and the order of the four turrets. The actual depths are an inference.
"""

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
from ..foreground.common import P5_DATUMS, crenellated_drum, sd_box, sd_chimney

GROUP = previous.GROUP
GABLE = (-17.874, 176.0, 72.01)  # winter (2680,1599)
CAP = (*GABLE[:2], 74.51)  # winter (2680,1530)
YAW = 24.0
GATE = (-0.68, 167.0)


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


def _stepped_end(b, name, u, halfspan, base, rise, steps, side=False):
    """Continuous stone gable with individual caps solely on the exposed steps."""

    def block(label, a, c, depth, z0, z1, mat):
        bounds = (-depth, depth, a, c) if side else (a, c, -depth, depth)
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
        w = halfspan * (1 - i / steps)
        block(f"_Step{i}", -w, w, 0.32, z0, z1, MAT_WALL)
        a = max(0, w - halfspan / steps)
        for sign in (-1, 1):
            lo, hi = sorted([sign * a, sign * (w + 0.05)])
            block(f"_Coping{i}_{sign}", lo, hi, 0.40, z1 - 0.02, z1 + 0.115, MAT_TRIM)


def _house(b):
    p = ShellBuilder()
    # Winter (2500,1770) and (2850,1740) are the near gable shoulders.
    # Its ridge falls to the right from behind the more distant chimney.
    eave = 66.4
    _box(p, "ChimneyGable_Body", -6.35, 6.35, -0.23, 10.1, 38, eave)
    _stepped_end(p, "ChimneyGable", (0, 0), 6.55, eave, 5.61, 15)
    _box(p, "ChimneyGable_Chimney", -1.14, 1.14, -0.59, 0.80, 70.1, CAP[2] - 0.34)
    _box(
        p,
        "ChimneyGable_ChimneyCollar",
        -1.21,
        1.21,
        -0.66,
        0.85,
        73.65,
        73.83,
        MAT_TRIM,
    )
    _box(
        p,
        "ChimneyGable_ChimneyCap",
        -1.28,
        1.28,
        -0.89,
        0.89,
        CAP[2] - 0.34,
        CAP[2],
        MAT_TRIM,
    )
    for i in (-1, 1):
        _box(
            p,
            f"ChimneyGable_Pot{i}",
            i * 0.57 - 0.17,
            i * 0.57 + 0.17,
            -0.12,
            0.35,
            CAP[2],
            CAP[2] + 0.19,
            MAT_DARK,
        )
    # Joined transverse roof rising back into the longer range. Its left
    # slope and intermediate stack are visible in the winter image.
    near = [(-6.6, 0.19, eave), (6.6, 0.19, eave), (0, 0.19, 71.8)]
    # Carry the pitch into the main roof, past both valleys. At v=14.4
    # the host reaches 75.41, just above the end of this ridge.
    far = [(-6.6, 14.4, 69.85), (6.6, 14.4, 69.85), (0, 14.4, 75.2)]
    p.loft(
        "ChimneyGableRoof",
        *[[(*xy(a, c), z) for a, c, z in ring] for ring in (near, far)],
        MAT_SLATE,
        GROUP,
    )
    # Close the wedge under the raking transverse eaves.
    slope = [(0.19, eave - 0.1), (10.1, eave - 0.1), (10.1, 68.87), (0.19, eave)]
    p.loft(
        "ChimneyGable_Rake",
        *[[(*xy(a, c), z) for c, z in slope] for a in (-6.35, 6.35)],
        MAT_WALL,
        GROUP,
    )
    sd_chimney(p, "ChimneyGable_Flank", -4.8, 5, 1.35, 2.0, 67.4, 71.4, GROUP)
    sd_chimney(p, "ChimneyGable_Ridge", -0.6, 9.2, 3.7, 1.35, 70.4, 74.92, GROUP)
    for side in (-1, 1):
        _box(
            p,
            f"ChimneyGable_Corner{side}",
            side * 6.12 - 0.34,
            side * 6.12 + 0.34,
            -0.42,
            0.34,
            50,
            67.0,
            MAT_TRIM,
        )
        p.pyramid(
            f"ChimneyGable_Pinnacle{side}",
            *xy(side * 6.12, -0.04),
            0.52,
            0.52,
            67,
            68.45,
            4,
            VIEW_ANGLE,
            45,
            MAT_SLATE,
            GROUP,
        )

    # Paired hooded lights in the triangular face beneath the stack.
    for i, x in enumerate((-1.98, 1.98)):
        name = f"ChimneyGable_Lancet{i}"
        _box(p, name, x - 0.43, x + 0.43, -0.55, -0.1, 65.25, 68.19, MAT_DARK)
        _box(p, name + "_Sill", x - 0.67, x + 0.67, -0.8, -0.12, 65.07, 65.3, MAT_TRIM)
        _box(
            p,
            name + "_Mullion",
            x - 0.055,
            x + 0.055,
            -0.64,
            -0.48,
            65.26,
            68.12,
            MAT_TRIM,
        )
        _box(
            p,
            name + "_Transom",
            x - 0.44,
            x + 0.44,
            -0.62,
            -0.49,
            67.22,
            67.35,
            MAT_TRIM,
        )
        sd_pointed_arch_spandrel(
            p,
            name + "_Hood",
            x - 0.67,
            x + 0.67,
            -0.7,
            -0.05,
            67.38,
            68.09,
            68.29,
            0.86,
            mat=MAT_TRIM,
            group=GROUP,
        )
        for sign in (-1, 1):
            u = x + sign * 0.55
            _box(
                p,
                name + f"_Jamb{sign}",
                u - 0.12,
                u + 0.12,
                -0.7,
                -0.1,
                65.25,
                67.39,
                MAT_TRIM,
            )
    # The long eave is obscured by the drum on the left and ends at (3235,1590).
    # A hip on the left and stepped verge on the right replace the old flat span.
    _box(p, "LowRoof_Body", -13, 26, 9.5, 20, 38, 69.5)
    _box(p, "LowRoof_Cornice", -13.23, 26.2, 9.23, 20.23, 69.2, 69.59, MAT_TRIM)
    verts = [
        (*xy(a, c), 69.55)
        for a, c in ((-13.32, 9.1), (25.98, 9.1), (25.98, 20.4), (-13.32, 20.4))
    ]
    verts.extend([(*xy(a, 14.75), 75.8) for a in (-7.5, 25.98)])
    p.solid(
        "LowRoofRoof",
        verts,
        [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)],
        MAT_SLATE,
        GROUP,
    )
    _stepped_end(p, "LowRoof_Gable", (26, 14.75), 5.72, 69.55, 6.48, 15, side=True)
    for i, (u, v, h) in enumerate(
        [
            (-4.5, 13.5, 75.97),
            (3.8, 13.3, 76.42),
            (11.9, 14.1, 76.92),
            (18.2, 12.8, 76.9),
        ]
    ):
        sd_chimney(p, f"LowRoof_Chimney{i}", u, v, 1.7, 1.38, 71, h, GROUP)
    for i in range(5):
        x = 8.6 + 3.8 * i
        _box(
            p, f"LowRoof_Light{i}", x - 0.52, x + 0.52, 9.44, 9.6, 64.5, 66.65, MAT_DARK
        )
        _box(
            p, f"LowRoof_Sill{i}", x - 0.65, x + 0.65, 9.29, 9.6, 64.36, 64.6, MAT_TRIM
        )
    _place(b, p, GABLE[:2])


def _bastion(b):
    """Four turrets at corners of a square, not two pairs flanking a wall.

    Winter centres near x=3050,3158,3285,3400. The visible deck between
    the two rows and the offset in their crowns set the angle and depth.
    """
    p = ShellBuilder()
    w, d = 9.2, 9.6
    _box(p, "ShortReturn_Core", 0, w, 0.4, d, 38, 66.52)
    _box(
        p,
        "ShortReturn_Deck",
        -0.32,
        w + 0.32,
        -0.33,
        d + 0.32,
        66.45,
        66.68,
        MAT_PAVING,
    )
    # Recess below the front corbels. No claim of a passage behind it.
    _box(p, "ShortReturn_Shadow", 3.35, 5.85, 0.27, 0.5, 49, 54.9, MAT_DARK)
    _box(p, "ShortReturn_Lintel", 0, w, -0.18, 0.46, 54.9, 65.9)
    for i, (lo, hi) in enumerate(((0, 3.35), (5.85, w))):
        _box(p, f"ShortReturn_Pier{i}", lo, hi, -0.18, 0.45, 38, 54.9)
        c = 2.55 if not i else 6.65
        _box(
            p,
            f"ShortReturn_Slit{i}",
            c - 0.39,
            c + 0.39,
            -0.26,
            -0.08,
            60.1,
            61.35,
            MAT_DARK,
        )
        _box(
            p,
            f"ShortReturn_Sill{i}",
            c - 0.54,
            c + 0.54,
            -0.37,
            -0.08,
            60,
            60.16,
            MAT_TRIM,
        )
    # Front and flank parapets with deep projecting brackets and broken crest.
    for i in range(4):
        a = ShellBuilder()
        length = d if i % 2 else w
        _box(
            a, "ShortReturn_Lip" + str(i), 0, length, -0.74, 0.58, 65.92, 66.6, MAT_TRIM
        )
        _box(a, "ShortReturn_Wall" + str(i), 0, length, -0.63, 0.14, 66.57, 67.1)
        for j, u in enumerate(np.linspace(1.8, length - 1.8, 10)):
            _box(
                a,
                f"ShortReturn_Corbel{i}_{j}",
                u - 0.135,
                u + 0.135,
                -0.84,
                0.47,
                64.11,
                66,
                MAT_TRIM,
            )
            _box(
                a,
                f"ShortReturn_Bearing{i}_{j}",
                u - 0.2,
                u + 0.2,
                -0.91,
                0.34,
                65.53,
                65.98,
                MAT_TRIM,
            )
        for j, u in enumerate((2.1, length / 2, length - 2.1)):
            top = 68.34 if j == 1 else 67.72
            _box(
                a,
                f"ShortReturn_Merlon{i}_{j}",
                u - 0.67,
                u + 0.67,
                -0.63,
                0.14,
                67.1,
                top,
            )
            _box(
                a,
                f"ShortReturn_Cap{i}_{j}",
                u - 0.75,
                u + 0.75,
                -0.72,
                0.21,
                top - 0.03,
                top + 0.13,
                MAT_TRIM,
            )
        _place(p, a, [(0, 0), (w, 0), (w, d), (0, d)][i], 90 * i)

    for i, (u, v) in enumerate(((0, d), (0, 0), (w, d), (w, 0))):
        crenellated_drum(
            p,
            f"Cluster{i}",
            u,
            v,
            1.38,
            1.76,
            38,
            68.48,
            69.75,
            71.46 if v else 70.95,
            sides=16,
            n_merlons=8,
            n_corbels=16,
            slit_levels=[(63.75, 65.33)],
        )
        for j, z in enumerate((57.15, 62.85, 66.31)):
            p.profile_tower(
                f"Cluster{i}_Course{j}",
                *xy(u, v),
                [
                    (z, 1.37, 1.37),
                    (z + 0.13, 1.5, 1.5),
                    (z + 0.29, 1.5, 1.5),
                    (z + 0.36, 1.37, 1.37),
                ],
                16,
                VIEW_ANGLE,
                mat=MAT_TRIM,
                group=GROUP,
            )
        p.profile_tower(
            f"Cluster{i}_Collar",
            *xy(u, v),
            [
                (68.59, 1.51, 1.51),
                (68.77, 1.84, 1.84),
                (69.0, 1.84, 1.84),
                (69.08, 1.68, 1.68),
            ],
            16,
            VIEW_ANGLE,
            mat=MAT_TRIM,
            group=GROUP,
        )
        # The two pale shield silhouettes hang only beneath the near pair.
        # Leave their devices unresolved in this untextured version.
        if v == 0:
            shield = [
                (-0.58, 68.6),
                (0.58, 68.6),
                (0.53, 67.63),
                (0, 66.82),
                (-0.53, 67.63),
            ]
            rings = [
                [
                    (*xy(u + x * scale, depth), 67.8 + (z - 67.8) * scale)
                    for x, z in shield
                ]
                for depth, scale in ((-1.30, 1), (-1.63, 1), (-1.72, 0.86))
            ]
            p.loft_chain(f"Cluster{i}_Shield", rings, MAT_TRIM, GROUP)
    _place(b, p, GATE)
    # Short link to the hipped bay and two visibly lower outworks on the right.
    _box(b, "ShortReturn_Link", -4.6, -0.8, 169.5, 171.6, 38, 64.9)
    _box(b, "ShortReturn_LinkCap", -4.6, -0.8, 169.35, 171.75, 64.8, 65.2, MAT_TRIM)
    wing = ShellBuilder()
    _box(wing, "RightBastion_Return", -4.6, 0.5, -1.1, 1.1, 38, 64.4)
    _box(wing, "RightBastion_ReturnCap", -4.6, 0.5, -1.21, 1.21, 64.3, 64.59, MAT_TRIM)
    _box(wing, "RightBastion_LowerWall", 0, 6.4, -0.95, 0.95, 38, 58.05)
    _box(wing, "RightBastion_LowerCap", 0, 6.4, -1.06, 1.06, 57.98, 58.24, MAT_TRIM)
    for i, u in enumerate((2.3, 4.4)):
        _box(
            wing,
            f"RightBastion_Buttress{i}",
            u - 0.31,
            u + 0.31,
            -1.38,
            -0.8,
            36,
            57.75,
        )
        _box(
            wing,
            f"RightBastion_Offset{i}",
            u - 0.38,
            u + 0.38,
            -1.45,
            -0.88,
            57.65,
            58.02,
            MAT_TRIM,
        )
    _place(b, wing, (10.1, 174.2), 46)
    crenellated_drum(
        b,
        "RightBastion",
        10.1,
        174.2,
        2.32,
        2.55,
        38,
        63.45,
        64.1,
        65.65,
        sides=14,
        n_merlons=8,
        n_corbels=14,
    )
    crenellated_drum(
        b,
        "RightLowDrum",
        14.75,
        179.0,
        2.06,
        2.3,
        36,
        57.35,
        57.91,
        59.2,
        sides=12,
        n_merlons=7,
        n_corbels=12,
    )


def _shed(b, name, x, d, width, depth, eave, rise):
    """Lean-to against the curtain, ridge set into the wall."""
    _box(b, name, x - width / 2, x + width / 2, d, d + depth, 38, eave)
    for label, profile, material in (
        (
            "Rake",
            [(d, eave - 0.03), (d + depth, eave - 0.03), (d + depth, eave + rise)],
            MAT_WALL,
        ),
        (
            "Roof",
            [
                (d - 0.22, eave - 0.21),
                (d + depth, eave + rise - 0.05),
                (d + depth, eave + rise + 0.14),
                (d - 0.22, eave - 0.02),
            ],
            MAT_SLATE,
        ),
    ):
        w = width / 2 + (0.16 if label == "Roof" else 0)
        b.loft(
            name + label,
            *[[(*xy(u, v), z) for v, z in profile] for u in (x - w, x + w)],
            material,
            GROUP,
        )


def _wall(b):
    # Salvage the rake, paved inner walk and twin arches. Turn the hipped
    # projection to show its left return and the pair of lights on its front.
    source, bay = ShellBuilder(), ShellBuilder()
    previous._build_front_wall_and_projection(source)
    for name, (v, f) in source.parts.items():
        if name.startswith("Projection"):
            bay.solid(name, v, f, source.materials[name], GROUP)
        elif name in ("FrontWall_Body", "FrontWall_Cornice", "FrontWall_InnerApron"):
            b.solid(name, v, f, source.materials[name], GROUP)
    # Bridge the 15 cm joint above the footing. The battered skirt continues
    # into rock below the apron, on the outside of the inner walk.
    left, right, front = (P5_DATUMS["projection_" + key] for key in ("s0", "s1", "d0"))
    back = P5_DATUMS["projection_d1"]
    bay.loft(
        "Projection_Plinth",
        *[
            [
                (*xy(u, v), z)
                for u, v in (
                    (left - r, front - r),
                    (right + r, front - r),
                    (right + r, back),
                    (left - r, back),
                )
            ]
            for z, r in ((46, 0.52), (54.4, 0.06))
        ],
        MAT_RETAINING,
        GROUP,
    )
    # Winter lights at (3032,1870) and (3064,1870). Keep the glazing
    # recessed behind dressed jambs and the projecting sill.
    for i, u in enumerate((left + 0.18, (left + right) / 2, right - 0.18)):
        _box(
            bay,
            f"Projection_Jamb{i}",
            u - 0.17,
            u + 0.17,
            front - 0.12,
            front + 0.14,
            62.1,
            65.28,
            MAT_TRIM,
        )
        _box(
            bay,
            f"Projection_Impost{i}",
            u - 0.24,
            u + 0.24,
            front - 0.2,
            front + 0.15,
            63.63,
            63.83,
            MAT_TRIM,
        )
    for i, u in enumerate((left, right)):
        for j in range(6):
            inset = 0.26 if j % 2 else 0.41
            z = 58.24 + j * 0.6
            _box(
                bay,
                f"Projection_Quoin{i}_{j}",
                u - inset,
                u + inset,
                front - 0.15,
                front + 0.32,
                z,
                z + 0.56,
                MAT_TRIM,
            )
    _shed(bay, "Projection_Apron", -5.6, 165.05, 4.37, 1.93, 58.3, 1.2)
    for i in range(4):
        x = -7.1 + i
        _box(
            bay,
            f"Projection_Slit{i}",
            x - 0.16,
            x + 0.16,
            164.96,
            165.2,
            56.74,
            57.62,
            MAT_DARK,
        )
    _place(b, bay, (-5.6, 168.8), pivot=(-5.6, 169.3))

    # The broad capped upstands in winter have small corbels between them.
    a, c = map(np.array, (P5_DATUMS["front_wall_p0"], P5_DATUMS["front_wall_p1"]))
    yaw = VIEW_ANGLE + np.degrees(np.arctan2(*(c - a)[::-1]))
    for i, t in enumerate(np.linspace(0.175, 0.854, 6)):
        x, d = a + t * (c - a)
        z = 63.35 + t * 1.6
        b.box(
            f"FrontWall_Merlon{i}",
            *xy(x, d - 0.46),
            2.35,
            0.78,
            z - 0.1,
            z + 0.66,
            yaw,
            MAT_WALL,
            GROUP,
        )
        b.box(
            f"FrontWall_Cap{i}",
            *xy(x, d - 0.46),
            2.6,
            0.99,
            z + 0.62,
            z + 0.84,
            yaw,
            MAT_TRIM,
            GROUP,
        )
        b.box(
            f"FrontWall_Corbel{i}",
            *xy(x - 1.56, d - 0.98),
            0.46,
            0.57,
            z - 1.24,
            z - 0.18,
            yaw,
            MAT_TRIM,
            GROUP,
        )

    # (2650,2030)–(2940,1915), with a shallower intermediate shelf.
    profile = [(-20, 57.45), (-16, 59.05), (-11.1, 59.63), (-7.2, 61.85)]
    for i, ((x, z), (y, h)) in enumerate(zip(profile, profile[1:])):
        for suffix, bot, mat in (("", 38, MAT_RETAINING), ("Cap", None, MAT_TRIM)):
            front = 165.5 if bot else 165.4
            lower = [(x, front, z), (y, front, h), (y, 168.9, h), (x, 168.9, z)]
            b.loft(
                f"FrontWall_Terrace{i}" + suffix,
                [(*xy(u, d), bot or top - 0.04) for u, d, top in lower],
                [(*xy(u, d), top if bot else top + 0.19) for u, d, top in lower],
                mat,
                GROUP,
            )
    _shed(b, "FrontWall_Outshot", -23.45, 164.6, 5.92, 4.59, 58.2, 2.67)


def _drum(b):
    # Winter outer lip spans x=2080..2395 at v≈1750, with tightly spaced
    # brackets and broad merlons rather than a second register of tall lights.
    crenellated_drum(
        b,
        "Drum",
        -33.6,
        173,
        4.48,
        5.36,
        38,
        65.52,
        67.91,
        70,
        sides=36,
        n_merlons=13,
        n_corbels=48,
        slit_levels=[(59.3, 60.25)],
    )
    b.profile_tower(
        "Drum_CrownBand",
        *xy(-33.6, 173),
        [(68.33, 5.31, 5.31), (68.49, 5.39, 5.39), (68.83, 5.31, 5.31)],
        36,
        VIEW_ANGLE,
        mat=MAT_WALL,
        group=GROUP,
    )
    # Two heavy offsets capture the shadow lines below the corbels.
    for i, (z, r) in enumerate(((56.9, 4.75), (64.83, 4.7), (67.48, 5.55))):
        b.profile_tower(
            f"Drum_String{i}",
            *xy(-33.6, 173),
            [
                (z, r - 0.31, r - 0.31),
                (z + 0.19, r, r),
                (z + 0.37, r, r),
                (z + 0.47, r - 0.16, r - 0.16),
            ],
            36,
            VIEW_ANGLE,
            mat=MAT_TRIM,
            group=GROUP,
        )
    # Small pointed finials rise just above two of the turret's cap stones.
    for i in (1, 4):
        angle = (i + 0.5) * 2 * np.pi / 13
        x, d = -33.6 + 5 * np.cos(angle), 173 + 5 * np.sin(angle)
        b.pyramid(
            f"Drum_Finial{i}",
            *xy(x, d),
            0.27,
            0.27,
            69.94,
            71.48,
            6,
            VIEW_ANGLE,
            0,
            MAT_SLATE,
            GROUP,
        )
    crenellated_drum(
        b,
        "DrumLeftBastion",
        -39.9,
        175,
        2.98,
        3.35,
        38,
        63.95,
        65.1,
        66.9,
        sides=20,
        n_merlons=8,
        n_corbels=20,
    )
    for z in (59.8, 62.3):
        b.profile_tower(
            f"DrumLeftBastion_Band{z}",
            *xy(-39.9, 175),
            [(z, 3.08, 3.08), (z + 0.18, 3.08, 3.08)],
            20,
            VIEW_ANGLE,
            mat=MAT_TRIM,
            group=GROUP,
        )


def build(b):
    _drum(b)
    _wall(b)
    _house(b)
    _bastion(b)
