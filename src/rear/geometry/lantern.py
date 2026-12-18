"""Lantern chamber and crown, based on the local picks in specs/rear/lantern.json."""

from math import cos, sin, pi, sqrt

from ..upper.common import (
    DATUMS,
    MAT_DARK,
    MAT_SLATE,
    MAT_TRIM,
    MAT_WALL,
    point,
    rect_ring,
)

GROUP = "Towers"


def build(b):
    cx, cy = point(DATUMS["lantern_u"], DATUMS["lantern_n"])
    name = "HighLantern_"

    # x along a facade, y outward. The front and right are visible in A.
    def pos(x, y, side=0):
        return ((cx + y, cy - x), (cx + x, cy + y), (cx - y, cy + x), (cx - x, cy - y))[
            side
        ]

    def box(key, x, y, w, d, z, h, mat=MAT_WALL, side=0):
        b.box(name + key, *pos(x, y, side), w, d, z, h, side * 90 - 90, mat, GROUP)

    def taper(key, rows, mat=MAT_WALL, side=0):
        b.loft_chain(
            name + key,
            [
                [(*p, z) for p in rect_ring(*pos(x, y, side), w, d, side * 90 - 90)]
                for z, x, y, w, d in rows
            ],
            mat,
            GROUP,
        )

    def shaft(key, profile, mat=MAT_WALL):
        taper(key, [(z, 0, 0, w, d) for z, w, d in profile], mat)

    def pier(key, x, y, profile, mat=MAT_WALL):
        b.profile_tower(
            name + key,
            *pos(x, y),
            [(z, r, r) for z, r in profile],
            8,
            22.5,
            mat=mat,
            group=GROUP,
        )

    def light(key, x, y, r, sill, spring, rise, side=0, bars=0, trim=0.12):
        # Recessed glazing with a projecting moulded archivolt. Keep each
        # half of the surround planar so the apex is sharp in the close view.
        def arc(rad, height):
            return [
                (x + rad * t, spring + height * sqrt(max(0, 1 - abs(t) ** 1.48)))
                for t in (i / 10 for i in range(-10, 11))
            ]

        def extrude(label, outline, lo, hi, mat):
            b.loft_chain(
                name + key + label,
                [[(*pos(u, v, side), z) for u, z in outline] for v in (lo, hi)],
                mat,
                GROUP,
            )

        inner = arc(r, rise)
        extrude(
            "Glass",
            [(x - r, sill), *inner, (x + r, sill)],
            y - 0.1,
            y + 0.045,
            MAT_DARK,
        )
        outer = arc(r + trim, rise + trim)
        for j, k in enumerate((0, 10)):
            extrude(
                f"Order{j}",
                inner[k : k + 11] + outer[k : k + 11][::-1],
                y - 0.08,
                y + 0.19,
                MAT_TRIM,
            )
        for j, sign in enumerate((-1, 1)):
            box(
                key + f"Post{j}",
                x + sign * (r + trim / 2),
                y + 0.05,
                trim,
                0.28,
                sill,
                spring,
                MAT_TRIM,
                side,
            )
        box(
            key + "Sill",
            x,
            y + 0.08,
            2 * (r + trim + 0.07),
            0.38,
            sill - 0.13,
            sill + 0.04,
            MAT_TRIM,
            side,
        )
        for j in range(bars):
            f = 2 * (j + 1) / (bars + 1) - 1
            box(
                key + f"Bar{j}",
                x + r * f,
                y + 0.09,
                trim * 0.65,
                0.17,
                sill,
                spring + rise * sqrt(1 - abs(f) ** 1.48),
                MAT_TRIM,
                side,
            )

    shaft(
        "Shaft", [(56, 8.9, 8.5), (64, 8.6, 8.2), (68.2, 8.2, 7.8), (111.1, 8.2, 7.8)]
    )
    for i, (x, y) in enumerate(((4, 3.8), (-4, 3.8), (-4, -3.8), (4, -3.8))):
        box(f"Quoin{i}", x, y, 0.43, 0.43, 64, 111.2)
    # Vertical uninterrupted masonry below the chamber, with narrow lights
    # staggered from one face to the next, as in the enhanced image.
    for side in range(4):
        face = 3.9 if side % 2 == 0 else 4.1
        for j, z in enumerate(
            ([100.5, 104.7, 108.4] if side % 2 == 0 else [96, 102.4, 106.9])
        ):
            light(
                f"Loop{side}_{j}",
                -1.83 if side % 2 == 0 else -2,
                face,
                0.32 if side % 2 == 0 else 0.5,
                z,
                z + 1.28,
                z * 0.006,
                side,
            )
    shaft(
        "Shoulder", [(109.75, 8.25, 7.85), (112.18, 10.85, 10.5), (112.6, 10.85, 10.5)]
    )
    shaft("Chamber", [(112.47, 10.9, 10.55), (121.18, 10.9, 10.55)])
    for i, z in enumerate((112.58, 114.57, 116.94, 120.89)):
        shaft(
            f"Cord{i}",
            [(z - 0.13, 10.94, 10.61), (z, 11.18, 10.84), (z + 0.16, 11.18, 10.84)],
            MAT_TRIM,
        )
    for side in range(4):
        face = 5.275 if side % 2 == 0 else 5.45
        for j in range(9):
            x = (j - 4) * 1.14
            taper(
                f"Knee{side}_{j}",
                [
                    (109.7, x * 0.84, face - 1.37, 0.33, 0.51),
                    (111.35, x * 0.97, face - 0.57, 0.55, 1.32),
                    (112.48, x, face - 0.54, 0.68, 1.57),
                ],
                MAT_TRIM,
                side,
            )
        if side:
            for j, x in enumerate((-3.41, -1.86, -0.31, 1.24, 2.79)):
                light(
                    f"Chamber{side}_{j}", x, face, 0.51, 117.18, 118.81, 0.92, side, 1
                )
        for j in range(13):
            box(
                f"Dentil{side}_{j}",
                (j - 6) * 0.82,
                face + 0.17,
                0.37,
                0.47,
                120.91,
                121.47,
                MAT_TRIM,
                side,
            )
    # The front bay is offset towards the visible corner. A pierced
    # balustrade and seven stepped consoles carry the deep balcony.
    light("Great", -1.12, 5.28, 2.94, 115.32, 117.47, 1.75, bars=6, trim=0.26)
    box("Transom", -1.12, 5.4, 5.92, 0.22, 117.07, 117.24, MAT_TRIM)
    for x in (-3.82, 1.58):
        box(f"GreatStop{x}", x, 5.55, 0.44, 0.48, 116.63, 117.04, MAT_TRIM)
    box("Balcony", -1.45, 6.06, 7.62, 2.1, 114.3, 114.62, MAT_TRIM)
    for j in range(7):
        x = -4.64 + j * 1.07
        taper(
            f"Console{j}",
            [
                (111.18, x, 4.57, 0.35, 0.64),
                (113.44, x, 5.59, 0.43, 1.65),
                (114.38, x, 6.05, 0.6, 2.04),
            ],
            MAT_TRIM,
        )
    for i in range(13):
        x = -4.95 + i * 7 / 12
        box(f"Rail{i}", x, 6.91, 0.23, 0.3, 114.56, 115.76)
    box("Coping", -1.45, 6.91, 7.59, 0.47, 115.68, 115.87, MAT_TRIM)
    for i, x in enumerate((-4.94, 2.04)):
        box(f"Return{i}", x, 6.05, 0.32, 1.94, 114.59, 115.8)
        box(f"ReturnLip{i}", x, 6.05, 0.48, 2.01, 115.68, 115.87, MAT_TRIM)
    shaft(
        "Eave",
        [(121.18, 10.98, 10.64), (121.63, 11.87, 11.47), (121.8, 11.87, 11.47)],
        MAT_TRIM,
    )
    shaft("Roof", [(121.75, 11.86, 11.46), (127.95, 2.12, 2.12)], MAT_SLATE)
    # One tall gabled light flanked by two narrower projecting bays.
    box("Gable", -1.12, 4.14, 3.55, 3.68, 120.45, 124.04)
    for i, x in enumerate((-1.78, -0.46)):
        light(f"GableLight{i}", x, 5.98, 0.49, 121.17, 123.01, 0.73, bars=1)
    b.gable(
        name + "GableCap",
        *pos(-1.12, 4.15),
        4.46,
        4.06,
        123.95,
        125.96,
        0,
        MAT_SLATE,
        GROUP,
    )
    for i, x in enumerate((-4.56, 2.36)):
        box(f"Oriel{i}", x, 5.3, 1.66, 1.95, 119.56, 122.84)
        box(f"OrielLip{i}", x, 5.37, 1.86, 2.06, 122.65, 122.94, MAT_TRIM)
        light(f"OrielLight{i}", x, 6.28, 0.54, 119.95, 122.13, 0.44, bars=1)
        b.gable(
            name + f"OrielCap{i}",
            *pos(x, 5.02),
            2.94,
            2.14,
            122.93,
            124.57,
            0,
            MAT_SLATE,
            GROUP,
        )
    for i, x in enumerate((-3.71, 3.71)):
        b.pyramid(
            name + f"Spike{i}",
            *pos(x, 0),
            1.36,
            1.36,
            121.74,
            129.27,
            8,
            22.5,
            0,
            MAT_SLATE,
            GROUP,
        )
        pier(
            f"Finial{i}", x, 0, [(128.98, 0.1), (129.4, 0.13), (130.1, 0.026)], MAT_TRIM
        )
    # The narrow capped stair turret is visible on the far corner.
    pier(
        "Stair",
        -4.65,
        -2.83,
        [(111, 0.64), (112.4, 0.97), (123.9, 0.97), (124.18, 1.07), (124.39, 1.07)],
    )
    for i, z in enumerate((114.62, 117.1, 121.42, 123.95)):
        pier(f"StairBand{i}", -4.65, -2.83, [(z, 1.1), (z + 0.17, 1.1)], MAT_TRIM)
    pier(
        "StairFinial",
        -4.65,
        -2.83,
        [(124.33, 0.52), (124.99, 0.36), (126.87, 0.028)],
        MAT_SLATE,
    )
    pier("Cupola", 0, 0, [(127.81, 0.97), (128.91, 0.97), (129.02, 1.09)], MAT_TRIM)
    for j in range(8):
        a = pi / 8 + j * pi / 4
        box(
            f"CupolaPier{j}",
            0.87 * cos(a),
            0.87 * sin(a),
            0.12,
            0.12,
            128.96,
            130.83,
            MAT_TRIM,
        )
    pier("CupolaEave", 0, 0, [(130.77, 1), (130.99, 1.09)], MAT_TRIM)
    b.pyramid(
        "HighLanternCap",
        cx,
        cy,
        1.09,
        1.09,
        130.98,
        134.10,
        8,
        22.5,
        0,
        MAT_SLATE,
        GROUP,
    )
    for i in range(3):
        z = 131.11 + i * 0.75
        r = (134.1 - z) / 3.12 * 1.09
        pier(f"SpireBand{i}", 0, 0, [(z, r + 0.04), (z + 0.09, r + 0.02)], MAT_TRIM)

    # Open pointed heads spring between the balcony shafts. Each half
    # overlaps its post at the foot and meets the coping at the crown.
    for j in range(12):
        centre = -4.95 + (j + 0.5) * 7 / 12
        for k, sign in enumerate((-1, 1)):
            taper(
                f"Arcade{j}_{k}",
                [
                    (z, centre + sign * offset, 6.91, width, 0.22)
                    for z, offset, width in (
                        (115.20, 0.205, 0.10),
                        (115.44, 0.154, 0.115),
                        (115.59, 0.093, 0.13),
                        (115.72, 0.04, 0.10),
                    )
                ],
                MAT_TRIM,
            )
    box("IronRail", -1.45, 6.91, 7.13, 0.09, 116.14, 116.23, MAT_TRIM)
    for j in range(5):
        pier(
            f"IronNewel{j}",
            -4.95 + 1.75 * j,
            6.91,
            [(115.82, 0.075), (116.19, 0.065), (116.26, 0.105), (116.38, 0.024)],
            MAT_TRIM,
        )
    for j in range(7):
        x = -4.64 + j * 1.07
        box(f"Abacus{j}", x, 6.14, 0.79, 2.08, 114.08, 114.34, MAT_TRIM)
        pier(
            f"Drop{j}",
            x,
            5.65,
            [(111.94, 0.05), (112.40, 0.26), (113.23, 0.23)],
            MAT_TRIM,
        )
    # Cap the three short gable ridges, below the measured cupola tip.
    for j, (x, y, length, z) in enumerate(
        (
            (-1.12, 6.38, 4.46, 125.96),
            (-4.56, 6.49, 2.94, 124.57),
            (2.36, 6.49, 2.94, 124.57),
        )
    ):
        box(
            f"IronRidge{j}",
            x,
            y - length / 2,
            0.20,
            length,
            z - 0.12,
            z + 0.09,
            MAT_TRIM,
        )
        pier(
            f"FinialGable{j}",
            x,
            y - 0.12,
            [(z, 0.12), (z + 0.32, 0.085), (z + 0.45, 0.15), (z + 0.92, 0.018)],
            MAT_TRIM,
        )
