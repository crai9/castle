"""Broken parapets and projecting masonry below the high gallery.

Winter steps across multiple planes between x=3550 and 5500. Crop coordinates
refer to enhanced-winter-lantern-high.png. The stepped front of the watch
towers and ledges is fitted in camera A. Rear depths are inferred.
"""

import numpy as np
from ..mass import xy
from ..upper.common import (
    MAT_DARK,
    MAT_RETAINING,
    MAT_TRIM,
    MAT_WALL,
    VIEW_ANGLE,
    MAT_SLATE,
)
from ..approach.common import sd_box, sd_pointed_arch_spandrel


def build(b):
    def box(name, a, c, p, q, z, h, mat=MAT_WALL):
        sd_box(b, "Retaining_" + name, a, c, p, q, z, h, mat, "Terrain")

    def buttress(name, x, face, crest, foot, half=0.45, levels=(6.3, 3.4, 0)):
        """Lean the fronts back into the face, with steep weathering at each offset."""

        def rect(width, y, z):
            return [
                (*xy(a, c), z)
                for a, c in (
                    (x - width, y),
                    (x + width, y),
                    (x + width, face + 0.55),
                    (x - width, face + 0.55),
                )
            ]

        start = foot
        for i, drop in enumerate(levels):
            z = crest - drop
            depth = 1.96 - i * 0.54
            r = half * (1.19 - 0.14 * i)
            tag = f"Retaining_{name}_{i}"
            b.loft(
                tag,
                rect(r + 0.06, face - depth - 0.28, start),
                rect(r, face - depth, z - 0.48),
                MAT_RETAINING,
                "Terrain",
            )
            b.loft_chain(
                tag + "Cap",
                [
                    rect(r + 0.07, face - depth - 0.10, z - 0.52),
                    rect(r + 0.07, face - depth - 0.10, z - 0.39),
                    rect(r, face - depth + 0.50, z + 0.08),
                ],
                MAT_TRIM,
                "Terrain",
            )
            start = z - 0.14

    def arc(name, x, y, sill, spring, head, width):
        # Deep-set masonry reveals. The dark backing denotes an unresolved interior.
        r = width / 2
        box(name + "Back", x - r, x + r, y - 0.08, y + 0.1, sill, head, MAT_DARK)
        for sign in (-1, 1):
            a = x + sign * (r + 0.09)
            box(
                name + "Jamb" + str(sign),
                a - 0.09,
                a + 0.09,
                y - 0.29,
                y + 0.04,
                sill,
                spring,
                MAT_WALL,
            )
        sd_pointed_arch_spandrel(
            b,
            "Retaining_" + name + "Head",
            x - r - 0.18,
            x + r + 0.18,
            y - 0.29,
            y + 0.04,
            spring,
            head,
            head + 0.19,
            width,
            group="Terrain",
        )
        box(
            name + "Sill",
            x - r - 0.24,
            x + r + 0.24,
            y - 0.38,
            y + 0.08,
            sill - 0.14,
            sill + 0.05,
            MAT_TRIM,
        )

    def rampart(name, path, width=1.3):
        for i, ((x, y, h), (u, v, k)) in enumerate(zip(path, path[1:])):
            a, c = xy(x, y), xy(u, v)
            vec = c - a
            length = np.linalg.norm(vec)
            axis = vec / length
            side = np.array([-axis[1], axis[0]])
            key = f"Retaining_{name}{i}"

            def rim(r, lift, level=False):
                return [
                    (
                        *(p + off * side * r + e * axis * 0.21),
                        lift if level else z + lift,
                    )
                    for p, off, e, z in (
                        (a, -1, -1, h),
                        (c, -1, 1, k),
                        (c, 1, 1, k),
                        (a, 1, -1, h),
                    )
                ]

            b.loft(
                key,
                rim(width / 2, 48, True),
                rim(width / 2, 0),
                MAT_RETAINING,
                "Terrain",
            )
            b.loft(
                key + "_Lip",
                rim(width / 2 + 0.15, -0.28),
                rim(width / 2 + 0.15, 0.12),
                MAT_TRIM,
                "Terrain",
            )
            yaw = np.degrees(np.arctan2(*axis[::-1]))
            if name in {
                "RockToe",
                "OuterToe",
                "Elbow",
                "ElbowEnd",
                "Stair",
                "UpperReturn",
                "Flank",
            }:
                # Individual coping blocks follow the broken silhouette, including
                # the dip at crop (478,817) and the low return by (780,902).
                count = max(1, round(length / 0.82))
                for j in range(count):
                    t = (j + 0.5) / count
                    p = a + t * vec
                    z = h + t * (k - h)
                    top = (
                        z
                        + 0.22
                        + 0.12 * np.sin(5 * i + 8 * j)
                        + (0.21 if j % 6 == 1 else 0)
                    )
                    b.box(
                        f"{key}_Coping{j}",
                        *p,
                        length / count - 0.022,
                        width + 0.35,
                        z - 0.25,
                        top,
                        yaw,
                        MAT_TRIM,
                        "Terrain",
                    )
                continue
            count = max(1, round(length / 2.4))
            for j in range(count):
                t = (j + 0.5) / count
                z = h + (k - h) * t
                p = a + t * vec
                b.box(
                    f"{key}_Merlon{j}",
                    *p,
                    1.25,
                    width,
                    z - 0.36,
                    z + 0.71,
                    yaw,
                    MAT_WALL,
                    "Terrain",
                )
                b.box(
                    f"{key}_Cap{j}",
                    *p,
                    1.38,
                    width + 0.15,
                    z + 0.66,
                    z + 0.86,
                    yaw,
                    MAT_TRIM,
                    "Terrain",
                )

    rampart("Turn", [(38, 216, 87), (42, 212, 85.1), (49, 213, 85.1), (51, 215, 87)])
    # Distinct terrace behind the raking walls, with three battered piers
    # at the projecting bend. Open the view of the gallery's last two arches.
    box("Upper", 53.0, 64.2, 211.5, 220.5, 52, 94.95, MAT_RETAINING)
    box("UpperCoping", 52.8, 64.4, 211.31, 220.65, 94.92, 95.4, MAT_TRIM)
    # Crop (430..605,548). Retain the exposed arcade next to the upper wall.
    # Low weathering and a broken cap mark its edge behind the trees.
    box("UpperShoe", 52.67, 61.84, 211.13, 212.11, 52, 91.54, MAT_RETAINING)
    box("UpperShoeCourse", 52.51, 61.96, 210.98, 212.18, 91.45, 91.72, MAT_TRIM)
    for i, x in enumerate(np.linspace(53.28, 61.01, 11)):
        box(
            f"UpperCopingBlock{i}",
            x - 0.376,
            x + 0.376,
            211.21,
            211.98,
            95.31,
            95.63 + 0.056 * np.cos(4 * i),
            MAT_TRIM,
        )
    for i, x in enumerate((53.33, 56.81, 60.67)):
        # The corner return is visible. The two shallower seams farther
        # right are inferred behind foliage and stop below the coping.
        r = 0.42 if not i else 0.26
        front = 210.68 if not i else 211.03
        box(f"UpperJoint{i}", x - r, x + r, front, 211.94, 68, 94.97, MAT_RETAINING)
        for j, z in enumerate((88.61, 91.65, 94.86)):
            box(
                f"UpperJointCap{i}_{j}",
                x - r - 0.075,
                x + r + 0.075,
                front - 0.11,
                211.97,
                z - 0.15,
                z + 0.06,
                MAT_TRIM,
            )
    box("Flank", 63, 72, 209.5, 216, 52, 90.4)
    box("FlankString", 62.8, 72.2, 209.3, 216.2, 90.3, 90.8, MAT_TRIM)
    rampart(
        "Flank", [(62, 211, 89.4), (66, 208, 89.4), (72, 209, 89.4), (75, 214, 89.4)]
    )
    # The small pitched house between the needle and the tall arches.
    # Crop eave (800..865,584), three recessed lights and four narrow ribs.
    box("Outshot", 72.7, 81.35, 208.9, 216.3, 50, 93.2)
    box("OutshotString", 72.55, 81.51, 208.68, 216.48, 92.91, 93.24, MAT_TRIM)
    verts = [
        (*xy(x, d), 93.21)
        for x, d in ((72.4, 208.53), (81.65, 208.53), (81.65, 216.6), (72.4, 216.6))
    ]
    verts += [(*xy(x, 212.6), 96.49) for x in (72.4, 78.0)]
    b.solid(
        "Retaining_OutshotRoof",
        verts,
        [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)],
        MAT_SLATE,
        "Terrain",
    )
    for i, x in enumerate((77.63, 78.96, 80.29)):
        arc(f"OutshotLight{i}", x, 208.9, 90.03, 91.50, 91.96, 0.66)
        box(
            f"OutshotHood{i}", x - 0.51, x + 0.51, 208.48, 208.95, 92.1, 92.21, MAT_TRIM
        )
        box(
            f"OutshotTransom{i}",
            x - 0.34,
            x + 0.34,
            208.72,
            208.94,
            91.44,
            91.52,
            MAT_TRIM,
        )
    for i, x in enumerate((76.96, 78.30, 79.62, 80.98)):
        buttress(f"OutshotPier{i}", x, 208.9, 89.88, 49, 0.21, (8.4, 3.8, 0))
        # Individual drip edges leave daylight between adjacent weatherings.
        for j, (z, depth) in enumerate(((81.48, 1.96), (86.08, 1.42), (89.88, 0.88))):
            box(
                f"OutshotDrip{i}_{j}",
                x - 0.32,
                x + 0.32,
                208.73 - depth,
                208.99,
                z - 0.61,
                z - 0.48,
                MAT_TRIM,
            )

    # Thin projecting parapet above the second tier. In the crop a corbelled
    # lookout at (665,496) stands directly above the two narrow lights.
    box("Headwall", 61.4, 76.4, 207.45, 212.15, 50, 96.25, MAT_RETAINING)
    box("HeadwallCap", 61.28, 76.52, 207.12, 212.3, 96.22, 96.51, MAT_TRIM)
    for i, x in enumerate(np.arange(61.85, 76.2, 0.84)):
        box(
            f"HeadCorbel{i}", x - 0.11, x + 0.11, 207.18, 207.53, 95.78, 96.28, MAT_TRIM
        )
    for i, x in enumerate((67.5, 68.36)):
        arc(f"HeadLight{i}", x, 207.45, 92.25, 93.54, 93.93, 0.40)
    b.profile_tower(
        "Retaining_UpperWatch",
        *xy(66.8, 207.37),
        [
            (94.25, 1.35, 1.35),
            (95.94, 2.09, 2.09),
            (96.38, 2.09, 2.09),
            (96.59, 1.81, 1.81),
            (98.14, 1.81, 1.81),
            (98.36, 2.07, 2.07),
            (98.66, 2.07, 2.07),
        ],
        16,
        VIEW_ANGLE,
        mat=MAT_RETAINING,
        group="Terrain",
    )
    for j, t in enumerate(np.arange(10) * np.pi / 5):
        b.box(
            f"Retaining_UpperWatchCrown{j}",
            *xy(66.8 + 1.77 * np.cos(t), 207.37 + 1.77 * np.sin(t)),
            0.59,
            0.70,
            98.62,
            99.34,
            VIEW_ANGLE + 36 * j,
            MAT_TRIM,
            "Terrain",
        )
    b.profile_tower(
        "Retaining_UpperWatchFinial",
        *xy(66.8, 207.37),
        [
            (98.65, 0.39, 0.39),
            (99.8, 0.39, 0.39),
            (100.09, 0.53, 0.53),
            (100.74, 0.14, 0.14),
        ],
        8,
        VIEW_ANGLE,
        mat=MAT_TRIM,
        group="Terrain",
    )

    box("WatchSlit", 66.58, 67.02, 205.47, 205.75, 96.8, 97.91, MAT_DARK)
    box("WatchSill", 66.46, 67.14, 205.32, 205.80, 96.65, 96.81, MAT_TRIM)
    box("WatchLintel", 66.46, 67.14, 205.32, 205.8, 97.87, 98.05, MAT_TRIM)
    for sgn, tg in ((-1, "L"), (1, "R")):
        wx = 66.80 + sgn * 0.27
        box(f"WatchJamb{tg}", wx - 0.06, wx + 0.06, 205.33, 205.78, 96.80, 97.88, MAT_TRIM)
    # Covered lookout. A short, recessed front and two side lights
    # over a continuous corbel table, as visible near E (780, 610).
    box("Oriel", 73.12, 74.84, 205.02, 207.66, 89.28, 91.9)
    box("OrielSill", 72.98, 74.99, 204.58, 207.66, 89.17, 89.42, MAT_TRIM)
    box("OrielBed", 73.04, 74.93, 204.72, 207.56, 88.98, 89.19)
    box("OrielEave", 72.96, 75.0, 204.57, 207.58, 91.56, 91.83, MAT_TRIM)
    box("OrielApron", 73.12, 74.84, 204.76, 205.08, 89.38, 89.96)
    arc("OrielLight", 73.98, 205.02, 89.96, 90.89, 91.34, 0.58)
    for i, x in enumerate((73.24, 74.67)):
        box(f"OrielCorner{i}", x - 0.15, x + 0.15, 204.74, 205.12, 89.38, 91.64)
        side = 73.12 if not i else 74.84
        for j, d in enumerate((205.68, 206.68)):
            box(
                f"OrielSideGlass{i}_{j}",
                side - 0.04,
                side + 0.04,
                d - 0.25,
                d + 0.25,
                90,
                91.39,
                MAT_DARK,
            )
            for k in (-1, 1):
                y = d + k * 0.32
                box(
                    f"OrielPost{i}_{j}_{k}",
                    side - 0.11,
                    side + 0.11,
                    y - 0.07,
                    y + 0.07,
                    89.92,
                    91.58,
                    MAT_TRIM,
                )
        profile = [(207.67, 87.03), (207.67, 89.09), (204.92, 89.09), (204.92, 88.64)]
        b.loft(
            f"Retaining_OrielBrace{i}",
            *[[(*xy(u, d), z) for d, z in profile] for u in (x - 0.17, x + 0.17)],
            MAT_RETAINING,
            "Terrain",
        )
    for key, profile, mat in (
        ("Gable", [(204.78, 91.82), (207.54, 91.82), (207.54, 93.65)], MAT_WALL),
        (
            "Roof",
            [(204.56, 91.71), (207.62, 93.56), (207.62, 93.79), (204.56, 91.94)],
            MAT_SLATE,
        ),
    ):
        extra = 0.23 if key == "Roof" else 0
        b.loft(
            "Retaining_Oriel" + key,
            *[
                [(*xy(u, d), z) for d, z in profile]
                for u in (73.12 - extra, 74.84 + extra)
            ],
            mat,
            "Terrain",
        )

    # Lower row of three ribs and a deep ledge, crop (680..725,645..732).
    box("LowerBalcony", 62.25, 71.74, 205.51, 209.7, 48, 91.58, MAT_RETAINING)
    box("LowerBalconyCap", 62.14, 71.84, 205.21, 209.8, 91.53, 91.89, MAT_TRIM)
    box("LowerPlinth", 64.0, 72.25, 202.6, 206, 48, 82.85, MAT_RETAINING)
    box("LowerPlinthCap", 63.88, 72.37, 202.42, 206, 82.75, 83.09, MAT_TRIM)
    for i, x in enumerate((67.45, 68.97, 70.49)):
        buttress(f"UpperSpur{i}", x, 205.51, 89.21, 82.76, 0.265, (4.3, 2.6, 0))
    for i, x in enumerate(np.arange(62.7, 71.5, 1.13)):
        box(
            f"BalconyBracket{i}",
            x - 0.17,
            x + 0.17,
            205.25,
            205.56,
            91.03,
            91.62,
            MAT_TRIM,
        )
    # Narrow lookout, in front of the balcony at (630,624).
    b.profile_tower(
        "Retaining_BalconyWatch",
        *xy(63.9, 204.8),
        [(49, 1.68, 1.68), (88.4, 1.23, 1.23), (89.1, 1.53, 1.53), (89.7, 1.53, 1.53)],
        12,
        VIEW_ANGLE,
        mat=MAT_RETAINING,
        group="Terrain",
    )
    for j, t in enumerate(np.arange(8) * np.pi / 4):
        b.box(
            f"Retaining_BalconyWatchHead{j}",
            *xy(63.9 + 1.31 * np.cos(t), 204.8 + 1.31 * np.sin(t)),
            0.53,
            0.68,
            89.65,
            90.36,
            VIEW_ANGLE + 45 * j,
            MAT_TRIM,
            "Terrain",
        )

    for i, (x, y, h) in enumerate(
        ((16.6, 202.9, 82.6), (42.5, 212.4, 85.3), (61.4, 206.5, 80.7))
    ):
        key = f"Retaining_Watch{i}"
        b.profile_tower(
            key,
            *xy(x, y),
            [(47, 2.1, 2.1), (h - 3, 1.6, 1.6), (h - 2.2, 2, 2), (h, 2, 2)],
            12,
            VIEW_ANGLE,
            mat=MAT_RETAINING,
            group="Terrain",
        )
        for j, t in enumerate(np.arange(8) * np.pi / 4):
            b.box(
                f"{key}_Head{j}",
                *xy(x + 1.65 * np.cos(t), y + 1.65 * np.sin(t)),
                0.72,
                0.81,
                h - 0.05,
                h + 0.67,
                VIEW_ANGLE + 45 * j,
                MAT_TRIM,
                "Terrain",
            )

    # Watchtower lip and slit over the bend (crop centre 560,697).
    # The upper parapet is partly buried in the stepped masonry behind it.
    b.profile_tower(
        "Retaining_MiddleWatch",
        *xy(59.45, 204.64),
        [
            (48, 2.14, 2.14),
            (79, 1.65, 1.65),
            (83.03, 1.65, 1.65),
            (83.58, 1.97, 1.97),
            (84.71, 1.97, 1.97),
        ],
        16,
        VIEW_ANGLE,
        mat=MAT_RETAINING,
        group="Terrain",
    )
    b.profile_tower(
        "Retaining_MiddleWatchLip",
        *xy(59.45, 204.64),
        [(83.49, 2.08, 2.08), (83.72, 2.08, 2.08)],
        16,
        VIEW_ANGLE,
        mat=MAT_TRIM,
        group="Terrain",
    )
    for j, t in enumerate(np.arange(10) * np.pi / 5):
        b.box(
            f"Retaining_MiddleWatchHead{j}",
            *xy(59.45 + 1.69 * np.cos(t), 204.64 + 1.69 * np.sin(t)),
            0.55,
            0.68,
            84.67,
            85.3,
            VIEW_ANGLE + 36 * j,
            MAT_TRIM,
            "Terrain",
        )
    box("MiddleWatchHood", 58.71, 60.15, 202.42, 203.44, 81.24, 81.55, MAT_TRIM)
    box("MiddleWatchSlot", 59.23, 59.67, 202.84, 203.30, 80.04, 81.32, MAT_DARK)
    box("MiddleWatchSill", 59.09, 59.81, 202.66, 203.30, 79.88, 80.05, MAT_TRIM)
    for sgn, tg in ((-1, "L"), (1, "R")):
        mx = 59.45 + sgn * 0.28
        box(f"MiddleWatchJamb{tg}", mx - 0.065, mx + 0.065, 202.68, 203.30, 80.04, 81.25, MAT_TRIM)

    # The broken upper edge echoes the parallel fall on the opposite side.
    rampart(
        "UpperReturn",
        [
            (44, 211.8, 84.5),
            (48.9, 208.7, 84.5),
            (53, 208, 87.4),
            (59, 209, 87.4),
            (64, 211, 89.4),
        ],
    )
