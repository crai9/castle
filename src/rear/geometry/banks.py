"""Raking walls and stepped hillside below the lantern, in A's S,D plane.

The wall tips and toes were picked separately in lantern_steps.json. The two
walks above the stair overlap in A, but are separated by a broad stone bank.
"""

import numpy as np
from ..mass import xy
from ..upper.common import MAT_PAVING, MAT_RETAINING, MAT_TRIM
from ..approach.common import sd_box

# Stations follow the exposed face, with wall thickness running uphill.
WEST = [
    (14, 206, 85.7),
    (19.7, 203, 84.6),
    (22, 201, 82.6),
    (24.3, 200, 80.15),
    (26.15, 198.5, 78.1),
    (27.16, 200.7, 77.85),
    (28.4, 205.1, 76.3),
    (31.34, 208.47, 75.26),
    (33, 209.7, 73.59),
    (35.4, 211.52, 72.52),
    (35.48, 213.6, 72.36),
]
WEST_LOW = [
    (14, 202, 82.6),
    (19.1, 200, 81.2),
    (21.2, 198.6, 77.9),
    (23.5, 198.1, 76.58),
    (26.02, 197, 73.88),
    (26.52, 199.4, 71.75),
]
CROWN = [
    (17.9, 212, 85.3),
    (24.5, 210.1, 84.21),
    (26.8, 208.2, 81.48),
    (28.9, 207.98, 79.12),
    (31.6, 213.6, 78.47),
    (38.6, 213.55, 77.85),
    (41.7, 212.98, 77.65),
    (45.6, 207.6, 78.1),
    (47.7, 203.1, 78.75),
]
CORNER = [
    (40.85, 209.65, 75.72),
    (41.13, 204.4, 77.32),
    (41.48, 200, 77.35),
    (42.4, 195.45, 78.03),
    (43.8, 193.08, 79.94),
    (44.02, 188.49, 79.17),
    (49.17, 184.26, 78.6),
    (53.25, 184.09, 79.76),
    (55.36, 188.7, 80.79),
    (59.39, 195.6, 80.46),
    (59.44, 204.22, 81.03),
]


def wall(b, label, stations, width, base=46, bands=(), group="Terrain"):
    """Mitre adjoining strips. Tilt each cap to follow the actual parapet."""
    points = np.array(stations, float)
    axis = np.diff(points[:, :2], axis=0)
    runs = np.linalg.norm(axis, axis=1)
    normals = axis[:, ::-1] * [-1, 1] / runs[:, None]
    bisector = normals[1:] + normals[:-1]
    mitres = np.vstack(
        (
            normals[0],
            bisector / np.sum(normals[1:] * bisector, axis=1)[:, None],
            normals[-1],
        )
    )
    for i, length in enumerate(runs):

        def ring(start, end, back, front, dz, flat=False):
            result = []
            for t, off in ((start, front), (end, front), (end, back), (start, back)):
                s, d, h = points[i] * (1 - t) + points[i + 1] * t
                p = (1 - t) * mitres[i] + t * mitres[i + 1]
                result.append(
                    (*xy(s + off * p[0], d + off * p[1]), dz if flat else h + dz)
                )
            return result

        # Reject a folded inside edge at an acute plan corner.
        inside = axis[i] + (width + 0.055) * (mitres[i + 1] - mitres[i])
        assert inside @ axis[i] > 0, (label, i)
        name = f"{label}{i}_"
        b.loft(
            name + "Wall",
            ring(0, 1, width, 0, base, True),
            ring(0, 1, width, 0, 0),
            MAT_RETAINING,
            group,
        )
        for j, dz in enumerate(bands):
            b.loft(
                name + f"Course{j}",
                ring(0, 1, 0.12, -0.16, dz - 0.145),
                ring(0, 1, 0.12, -0.16, dz + 0.09),
                MAT_TRIM,
                group,
            )
        count = max(2, round(length / 0.80))
        for j in range(count):
            a, c = (j + 0.024) / count, (j + 0.976) / count
            h = (
                0.24
                + 0.055 * np.sin(i * 6 + 3.7 * j)
                + (0.14 if (i + j) % 6 == 0 else 0)
            )
            b.loft(
                name + f"Cap{j}",
                ring(a, c, width + 0.055, -0.08, -0.08),
                ring(a, c, width + 0.055, -0.08, h),
                MAT_TRIM,
                group,
            )


def pier(b, key, x, y, h, depth, yaw=0):
    """Stepped battered buttress with inclined weathering at each offset."""
    r = np.radians(yaw)

    def course(z, w, d):
        return [
            (
                *xy(
                    x + u * np.cos(r) - v * np.sin(r), y + v * np.cos(r) + u * np.sin(r)
                ),
                z,
            )
            for u, v in ((-w, -d), (w, -d), (w, 0.8), (-w, 0.8))
        ]

    rows = [
        (46, 1.19, depth + 1),
        (h - 7.1, 1, depth),
        (h - 4.8, 0.79, depth - 0.42),
        (h - 4.35, 0.72, depth - 1.07),
        (h - 1.4, 0.58, 0.94),
        (h - 0.28, 0.53, 0.54),
        (h, 0.52, 0.12),
    ]
    b.loft_chain(
        "Retaining_" + key, [course(*s) for s in rows], MAT_RETAINING, "Terrain"
    )
    for i, (z, w, d) in enumerate((rows[1], rows[2], rows[-2])):
        b.loft(
            f"Retaining_{key}Cap{i}",
            course(z - 0.13, w + 0.07, d + 0.14),
            course(z + 0.12, w + 0.07, d + 0.08),
            MAT_TRIM,
            "Terrain",
        )


def _recess(x, d, *rest):
    # Set the two west walls behind the projecting shelf. Taper to zero
    # at the head of the stair where they return into the lantern base.
    k = np.clip((34.9 - x) / 8.5, 0, 1)
    return (x - 2.25 * k, d + 3.1 * k, *rest)


def build(b):
    _shelf_details(b)
    for name, path, width, bands in (
        ("West", WEST, 1.03, (-3.1,)),
        ("WestFoot", WEST_LOW, 0.89, (-2.18,)),
        ("Inner", CROWN, 0.88, (-4.18,)),
        ("Bend", CORNER, 1.18, (-3.2, -3.93, -7.51)),
    ):
        if name in ("West", "WestFoot"):
            path = [_recess(*p) for p in path]
        wall(b, "Retaining_" + name, path, width, bands=bands)
    # Deep, offset ribs on either side of the principal change of direction.
    for i, p in enumerate(
        (
            (19, 200, 81.2, 1.94, -10),
            (23.45, 198.1, 76.51, 1.74, 12),
            (25.35, 197.32, 74.22, 1.79, 7),
            (25.32, 199.43, 79.76, 1.65, 16),
            (42.66, 195.51, 74.63, 2.14, -45),
            (44.31, 189.12, 75.05, 3.61, -36),
            (47.77, 185.66, 75.66, 3.18, -28),
            (50.98, 184.24, 75.98, 3.11, -5),
        )
    ):
        pier(b, f"Rib{i}", *_recess(*p))
    # Projecting offsets on the upper court return to the front parapet.
    wall(
        b,
        "Retaining_WestTruss",
        [
            _recess(*p)
            for p in (
                (24.8, 198.25, 76.3),
                (26.1, 202.5, 75.27),
                (27.2, 205, 74.61),
                (32, 210.69, 72.39),
            )
        ],
        0.94,
        bands=(-2.5,),
    )
    # A low shelf advances from the west wall towards the stair head.
    verge = [
        (16, 195, 67.5),
        (22.65, 195.62, 67.2),
        (25.54, 197.72, 66.95),
        (26.75, 201.32, 66.74),
        (28.94, 204.42, 66.82),
        (31.36, 206.62, 66.67),
        (33.62, 209.02, 66.19),
        (34.83, 210.8, 66.04),
    ]
    wall(b, "Retaining_Verge", verge, 0.63)
    for i, (a, c) in enumerate(zip(verge, verge[1:])):
        # The back edge follows the foot of the west wall.
        lip = [
            (x - shift, d + shift * 0.68, h - 0.16)
            for (x, d, h), shift in ((a, 0.28), (c, 0.28), (c, 5.8), (a, 5.8))
        ]
        b.loft(
            f"Retaining_WestShelf{i}",
            [(*xy(x, d), 52) for x, d, h in lip],
            [(*xy(x, d), h) for x, d, h in lip],
            MAT_PAVING,
            "Terrain",
        )
    # A shallow landing and exposed wall ends flank the upper flight.
    sd_box(
        b,
        "Retaining_HeadYard",
        30.75,
        40.22,
        210.42,
        213.67,
        52,
        64,
        MAT_PAVING,
        "Terrain",
    )
    for j, (x, y, h) in enumerate(
        (
            (28.07, 205.87, 76.51),
            (32.24, 209.66, 74.9),
            (34.86, 211.31, 72.72),
            (40.72, 206.24, 76.72),
        )
    ):
        x, y, h = _recess(x, y, h)
        sd_box(
            b,
            f"Retaining_BankStop{j}",
            x - 0.52,
            x + 0.52,
            y - 0.62,
            y + 1.05,
            48,
            h,
            MAT_RETAINING,
            "Terrain",
        )
        for i, z in enumerate((h - 3.12, h - 0.1)):
            sd_box(
                b,
                f"Retaining_BankStop{j}_Cap{i}",
                x - 0.66,
                x + 0.66,
                y - 0.76,
                y + 1.14,
                z - 0.13,
                z + 0.12,
                MAT_TRIM,
                "Terrain",
            )
    # The inner yard has a distinct floor, recessed below the coping stones.
    # Tie its paving into the back of the wall without capping the stair.
    pavement = [
        (41.49, 206.2),
        (42.1, 200),
        (43.06, 195.6),
        (44.47, 193.46),
        (44.83, 189.02),
        (49.68, 185.06),
        (52.91, 184.89),
        (54.92, 189.14),
        (58.46, 195.53),
        (58.5, 206.55),
    ]
    b.loft(
        "Retaining_BendYard",
        *[[(*xy(x, d), z) for x, d in pavement] for z in (49, 75.5)],
        MAT_PAVING,
        "Terrain",
    )
    # Break the steep fall below the corner with low, receding returns.
    for i, path in enumerate(
        (
            [
                (42, 180, 61.45),
                (46.1, 177.45, 62.56),
                (51.2, 177.15, 62.35),
                (54.6, 178.2, 62.58),
                (55.3, 181.8, 62.75),
            ],
            [
                (38, 177.5, 58.65),
                (42, 176.1, 58.52),
                (47.7, 173.9, 58.32),
                (53.4, 174.2, 58.16),
                (57.6, 177.37, 58.18),
            ],
            [
                (35.84, 193.1, 64.1),
                (37.84, 190.7, 64.42),
                (42.49, 188.6, 64.65),
                (43.9, 185.7, 64.84),
            ],
        )
    ):
        wall(b, f"Retaining_Ledge{i}_", path, 0.72, base=43)


def apron(b):
    """Short offsets at the stair foot replace the old exposed blind arcade."""
    path = [
        (34.55, 184.7, 61.52),
        (37.92, 184.21, 61.46),
        (39.3, 184.5, 61.25),
        (42.07, 183.48, 61.1),
        (43.22, 185.81, 62.12),
    ]
    wall(b, "RetainingArcade_Foot", path, 0.97, base=46, group="LowerDescent")
    for i, (x, y, z) in enumerate(path[1:4]):
        sd_box(
            b,
            f"RetainingArcade_Break{i}",
            x - 0.38,
            x + 0.38,
            y - 0.53,
            y + 0.43,
            46,
            z + 0.11,
            MAT_RETAINING,
            "LowerDescent",
        )
    wall(
        b,
        "RetainingArcade_Heel",
        [(33.93, 182.51, 58.7), (38.3, 181.86, 58.7), (40.12, 183.96, 58.7)],
        0.62,
        base=46,
        group="LowerDescent",
    )


def _shelf_details(b):
    """Blind lights and short returns on the stepped forebank.

    Small dark openings at lantern crop (278,955), (658,958) and (929,999)
    inform the scale. The reveals, sill depths and hidden backs are inferred.
    """
    from ..approach.common import sd_pointed_arch_spandrel
    from ..upper.common import MAT_DARK

    for i, (x, y, h, w) in enumerate(
        (
            (20.1, 194.58, 67.12, 0.85),
            (23.1, 195.18, 67.06, 0.71),
            (38.8, 183.45, 61.29, 0.73),
            (48.37, 176.35, 62.36, 0.63),
            (52.24, 183.25, 75.22, 0.58),
            (56.28, 181.62, 73.73, 0.45),
            (75.51, 185.66, 69.81, 0.51),
            (78.12, 185.64, 69.28, 0.48),
        )
    ):
        name = f"Retaining_Reveal{i}"

        def stone(key, a, c, p, q, lo, hi, mat=MAT_RETAINING):
            sd_box(
                b,
                name + key,
                x + a,
                x + c,
                y + p,
                y + q,
                h + lo,
                h + hi,
                mat,
                "Terrain",
            )

        stone("Base", -w - 0.5, w + 0.5, 0, 1.52, 45 - h, -3.37)
        stone("Inset", -w, w, 0.42, 0.56, -3.4, -0.48, MAT_DARK)
        stone("Back", -w, w, 0.55, 1.54, -3.4, -0.37)
        for j, sign in enumerate((-1, 1)):
            p = sign * (w + 0.25)
            stone(f"Jamb{j}", p - 0.25, p + 0.25, 0, 1.52, -3.41, -1.72)
        sd_pointed_arch_spandrel(
            b,
            name + "Arch",
            x - w - 0.5,
            x + w + 0.5,
            y,
            y + 1.52,
            h - 1.72,
            h - 0.55,
            h - 0.25,
            2 * w,
            group="Terrain",
        )
        for j, z in enumerate((-3.48, -0.27)):
            stone(f"Cap{j}", -w - 0.59, w + 0.59, -0.13, 1.55, z, z + 0.23, MAT_TRIM)

    for i, path in enumerate(
        (
            [
                (58, 180, 64.4),
                (62, 178.2, 64.41),
                (65, 178.2, 64.68),
                (66.1, 181.3, 65.08),
            ],
            [
                (68.7, 184.86, 63.42),
                (71.65, 182.4, 63.18),
                (76, 182.86, 63.21),
                (78.65, 185.7, 63.52),
            ],
            [
                (80, 188.5, 64.36),
                (82, 186.2, 64.04),
                (85.7, 186.2, 63.9),
                (87.58, 189.8, 63.42),
            ],
            [
                (59.95, 177.2, 57.8),
                (62.58, 175.86, 57.8),
                (67.1, 175.86, 57.1),
                (68.6, 178.25, 57.1),
            ],
        )
    ):
        wall(b, f"Retaining_Spur{i}_", path, 0.82, base=40, bands=(-1.38,))
    for i, p in enumerate(
        (
            (41, 185, 61.4, 1.6, -17),
            (61.97, 178.3, 64.31, 1.63, -16),
            (72, 182.45, 62.98, 1.92, -23),
            (85.4, 186.35, 63.78, 1.75, 12),
        )
    ):
        pier(b, f"ShelfFin{i}", *p)
