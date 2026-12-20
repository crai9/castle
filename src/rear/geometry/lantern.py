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

    def light(key, x, y, r, sill, spring, rise, side=0, bars=0, trim=0.12, recess=0):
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
        if recess:
            extrude(
                "Head",
                [(x - r, 121.18), *inner, (x + r, 121.18)],
                y - depth,
                y,
                MAT_WALL,
            )
        extrude(
            "Glass",
            [(x - r, sill), *inner, (x + r, sill)],
            y - recess - 0.1,
            y - recess + 0.045,
            MAT_DARK,
        )
        outer = arc(r + trim, rise + trim)
        for j, k in enumerate((0, 10)):
            extrude(
                f"Order{j}",
                inner[k : k + 11] + outer[k : k + 11][::-1],
                y - recess - 0.08,
                y + 0.19,
                MAT_TRIM,
            )
        for j, sign in enumerate((-1, 1)):
            box(
                key + f"Post{j}",
                x + sign * (r + trim / 2),
                y + 0.05 - recess / 2,
                trim,
                0.28 + recess,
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

    # Preserve the buried batter. The last 21 m have a separate outer
    # wythe so the narrow lights sink behind the faces on all four sides.
    shaft("Shaft", [(56, 8.9, 8.5), (64, 8.6, 8.2), (68.2, 8.2, 7.8), (90, 8.2, 7.8)])
    skin = 0.48
    shaft("ShaftCore", [(z, 8.2 - 2 * skin, 7.8 - 2 * skin) for z in (90, 111.1)])

    # Enhanced crop centres (179,406), (183,351), (261,369).
    # Concealed returns repeat the stagger, with unlit glazing.
    front = [(-2.60, 105.42, 0.31, 1.03), (-3.00, 108.84, 0.29, 1.13)]
    flank = [(-2.72, 107.19, 0.47, 2.30)]
    for side in range(4):
        face = 4.1 if side % 2 else 3.9
        half = 3.9 - skin if side % 2 else 4.1
        slots = flank if side % 2 else front

        def panel(label, left, right, bottom, top):
            box(
                f"Skin{side}_{label}",
                (left + right) / 2,
                face - skin / 2,
                right - left,
                skin,
                bottom,
                top,
                MAT_WALL,
                side,
            )

        bottom = 90
        for j, (x, sill, r, h) in enumerate(slots):
            key = f"Loop{side}_{j}"
            head = sill + h
            spring = head - 1.24 * r
            panel(f"Bed{j}", -half, half, bottom, sill)
            panel(f"West{j}", -half, x - r, sill, head + 0.19)
            panel(f"East{j}", x + r, half, sill, head + 0.19)
            bottom = head + 0.19

            def arch_piece(label, path, start, end, mat):
                b.loft_chain(
                    name + key + label,
                    [
                        [(*pos(u, depth, side), z) for u, z in path]
                        for depth in (start, end)
                    ],
                    mat,
                    GROUP,
                )

            arc = [
                (x + r * t, spring + (head - spring) * sqrt(1 - abs(t) ** 1.45))
                for t in (k / 8 for k in range(-8, 9))
            ]
            arch_piece(
                "Glass",
                [(x - r, sill), *arc, (x + r, sill)],
                face - skin,
                face - 0.27,
                MAT_DARK,
            )
            arch_piece(
                "Head",
                [(x - r, bottom), *arc, (x + r, bottom)],
                face - skin,
                face,
                MAT_WALL,
            )
            for k, sign in enumerate((-1, 1)):
                box(
                    key + f"Jamb{k}",
                    x + sign * (r + 0.075),
                    face - 0.10,
                    0.15,
                    0.39,
                    sill,
                    spring,
                    MAT_TRIM,
                    side,
                )
                inner = arc[k * 8 : k * 8 + 9]
                outer = [
                    (u + 0.15 * (u - x) / r, z + 0.15 * (z - spring) / (head - spring))
                    for u, z in inner
                ]
                arch_piece(
                    f"Order{k}",
                    inner + outer[::-1],
                    face - 0.29,
                    face + 0.095,
                    MAT_TRIM,
                )
            box(
                key + "Sill",
                x,
                face,
                2 * r + 0.48,
                0.64,
                sill - 0.14,
                sill,
                MAT_TRIM,
                side,
            )
        panel("Top", -half, half, bottom, 111.1)

        # Sparse rough-faced headers break up the flat coursing. Set the
        # short ends back from the dressed jambs and alternate the bond.
        for row in range(41):
            z = 90.5 + 0.49 * row
            for col in range(8):
                seed = (row * 17 + col * 7 + side * 13 + row * col) % 31
                if seed > 10:
                    continue
                x = -3.62 + col + (row % 2) * 0.46
                w = 0.62 + seed * 0.032
                if abs(x) + w / 2 > half - 0.27 or any(
                    sill - 0.67 < z < sill + h + 0.22 and abs(x - u) < w / 2 + r + 0.26
                    for u, sill, r, h in slots
                ):
                    continue
                taper(
                    f"Boss{side}_{row}_{col}",
                    [
                        (z, x, face - 0.03, w - 0.08, 0.08),
                        (z + 0.06, x, face, w, 0.09 + 0.008 * seed),
                        (z + 0.37, x, face, w, 0.09 + 0.008 * seed),
                        (z + 0.43, x, face - 0.03, w - 0.09, 0.08),
                    ],
                    MAT_WALL,
                    side,
                )

    # Fine line below the visible corner corbel, terminating above the
    # forehouse. The short clips turn back into the wall.
    pier("IronDrain", -3.94, 3.99, [(99.26, 0.068), (111.3, 0.068)], MAT_TRIM)
    for j in range(6):
        z = 99.3 + 2.3 * j
        box(f"IronClip{j}", -3.94, 3.96, 0.18, 0.24, z, z + 0.095, MAT_TRIM)
    shaft(
        "Shoulder", [(111.00, 8.25, 7.85), (112.18, 10.85, 10.5), (112.6, 10.85, 10.5)]
    )
    # Keep a solid backing behind the recessed lights. Each face has a
    # separate outer leaf so the belt course can stop at the great arch.
    depth = 0.65
    shaft(
        "Chamber", [(z, 10.9 - 2 * depth, 10.55 - 2 * depth) for z in (112.47, 121.18)]
    )
    for i, z in enumerate((112.58, 114.57, 120.89)):
        shaft(
            f"Cord{i}",
            [(z - 0.13, 10.94, 10.61), (z, 11.18, 10.84), (z + 0.16, 11.18, 10.84)],
            MAT_TRIM,
        )

    for side in range(4):
        face = 5.45 if side % 2 else 5.275
        half = 5.275 - depth if side % 2 else 5.45

        def wall(key, a, c, low, high):
            box(
                f"Leaf{side}_{key}",
                (a + c) / 2,
                face - depth / 2,
                c - a,
                depth,
                low,
                high,
                MAT_WALL,
                side,
            )

        # Three lights between the visible corner and the stair turret.
        if side:
            centres = (1.0, 2.43, 3.86) if side == 1 else (-1.43, 0, 1.43)
            r, sill, spring, rise = 0.53, 117.18, 118.68, 0.94
            box(
                f"Belt{side}",
                0,
                face,
                10.55 if side % 2 else 11.19,
                0.29,
                116.85,
                117.10,
                MAT_TRIM,
                side,
            )
        else:
            centres = (-1.12,)
            r, sill, spring, rise = 2.94, 115.32, 117.38, 1.93
            for j, (a, c) in enumerate(((-5.59, -4.3), (2.06, 5.59))):
                box(
                    f"Belt0_{j}",
                    (a + c) / 2,
                    face,
                    c - a,
                    0.29,
                    116.85,
                    117.1,
                    MAT_TRIM,
                )
        wall("Foot", -half, half, 112.47, sill)
        left = -half
        for j, x in enumerate(centres):
            key = f"Chamber{side}_{j}" if side else "Great"
            wall(j, left, x - r, sill, 121.18)
            left = x + r
            light(
                key,
                x,
                face,
                r,
                sill,
                spring,
                rise,
                side,
                trim=0.13 if side else 0.27,
                recess=0.43 if side else 0.5,
            )
        wall("End", left, half, sill, 121.18)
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

    # Seven lower lights. The central three rise higher into the fan.
    # Warm inserts are individual panes set behind the inner stone order.
    pitch = 0.84
    for j in range(-3, 4):
        x = -1.12 + j * pitch
        spring = (118.46, 118.12, 117.74, 117.29)[abs(j)]
        if j in (0, 1):
            box(
                f"GreatWarm{j}",
                x,
                4.83 + j * 0.04,
                0.76,
                0.12,
                117.16,
                spring,
                MAT_DARK,
            )
        for sign in (-1, 1):
            taper(
                f"GreatCusp{j}_{sign}",
                [
                    (spring + dz, x + sign * offset, 5.04, width, 0.28)
                    for dz, offset, width in (
                        (-0.04, 0.42, 0.1),
                        (0.20, 0.35, 0.105),
                        (0.41, 0.19, 0.11),
                        (0.56, 0.02, 0.085),
                    )
                ],
                MAT_TRIM,
            )
        if j < 3:
            t = (j + 0.5) / 3.5
            box(
                f"GreatBar{j}",
                x + pitch / 2,
                5.12,
                0.15 if abs(j + 0.5) == 1.5 else 0.105,
                0.38,
                115.31,
                117.38 + 1.93 * sqrt(1 - abs(t) ** 1.48),
                MAT_TRIM,
            )
    box("Transom", -1.12, 5.15, 5.95, 0.4, 117.04, 117.19, MAT_TRIM)

    # Short corbel table, with paired stones at the ends. Leave the
    # front clear where the seven deeper balcony consoles take the load.
    for side in range(4):
        face = 5.45 if side % 2 else 5.275
        stations = (-4.46, -3.70, -2.25, -0.82, 0.48, 2.18, 3.70, 4.46)
        for j, x in enumerate(stations):
            if side == 0 and x < 2:
                continue
            end = j in (0, 7)
            foot = 110.45 if end else (110.89 if j % 3 else 110.68)
            taper(
                f"Knee{side}_{j}",
                [
                    (foot, x * 0.82, face - 1.36, 0.19, 0.34),
                    (111.14, x * 0.86, face - 1.18, 0.27, 0.58),
                    (111.89, x, face - 0.39, 0.34, 0.78),
                    (112.34, x, face - 0.31, 0.42, 0.84),
                ],
                MAT_TRIM,
                side,
            )
            box(
                f"KneeCap{side}_{j}",
                x,
                face - 0.12,
                0.51,
                0.53,
                112.29,
                112.51,
                MAT_TRIM,
                side,
            )

    # Spring from the shaft into the projecting chamber, then sweep
    # out from its face to the underside of the slab.
    mid, span, edge = -1.68, 7.04, 6.67
    box("Balcony", mid, 5.97, span + 0.31, 1.78, 114.32, 114.62, MAT_TRIM)
    box("BalconyDrip", mid, 6.72, span + 0.39, 0.39, 114.40, 114.52, MAT_TRIM)
    for j in range(7):
        x = mid + (j - 3) * 1.09
        taper(
            f"Console{j}",
            [
                (110.18, x * 0.78, 3.89, 0.21, 0.38),
                (110.97, x * 0.78, 3.97, 0.30, 0.59),
                (112.02, x, 4.97, 0.36, 1.10),
                (112.91, x, 5.36, 0.38, 0.78),
                (113.47, x, 5.67, 0.40, 1.09),
                (113.88, x, 5.94, 0.47, 1.60),
                (114.19, x, 5.95, 0.55, 1.65),
            ],
            MAT_TRIM,
        )
        box(f"Abacus{j}", x, 5.97, 0.70, 1.85, 114.13, 114.36, MAT_TRIM)
        pier(
            f"Drop{j}",
            x,
            5.51,
            [(111.76, 0.04), (112.11, 0.18), (112.19, 0.16), (112.43, 0.18)],
            MAT_TRIM,
        )

    # The same pierced stone arcade turns back to the wall at each end.
    def rail(key, start, y, length, count, side):
        pitch = length / count
        # Bury the ends of the return mouldings inside the front rail.
        inset = 0.006 if side else 0.0
        box(
            key + "Plinth",
            start + length / 2,
            y,
            length + 0.16,
            0.22,
            114.59,
            114.73 - inset,
            MAT_TRIM,
            side,
        )
        box(
            key + "Lip",
            start + length / 2,
            y,
            length + 0.27,
            0.29,
            115.69 + inset,
            115.84 - inset,
            MAT_TRIM,
            side,
        )
        for i in range(count + 1):
            x = start + pitch * i
            if side and i == count:
                break  # shared corner post
            width = 0.20 if i % 4 == 0 else 0.095
            box(key + f"Post{i}", x, y, width, 0.16, 114.68, 115.72, MAT_TRIM, side)
            if i == count:
                break
            for sign in (-1, 1):
                taper(
                    key + f"Head{i}_{sign}",
                    [
                        (z, x + pitch * (0.5 + sign * t), y, w, 0.13)
                        for z, t, w in (
                            (115.32, 0.47, 0.07),
                            (115.51, 0.35, 0.08),
                            (115.66, 0.14, 0.09),
                            (115.72, 0.04, 0.08),
                        )
                    ],
                    MAT_TRIM,
                    side,
                )

    rail("Rail", mid - span / 2, edge, span, 16, 0)
    for i, x in enumerate((mid - span / 2, mid + span / 2)):
        rail(f"Return{i}", 5.26, -x, edge - 5.26, 3, 1)
    for j, x in enumerate((mid - span / 2, mid + span / 4)):
        pier(
            f"IronFoot{j}",
            x,
            edge,
            [(115.81, 0.14), (115.95, 0.10), (116.04, 0.16)],
            MAT_TRIM,
        )
        pier(f"BalconyLamp{j}", x, edge, [(116.02, 0.13), (116.36, 0.17)], MAT_DARK)
        pier(
            f"IronHood{j}",
            x,
            edge,
            [(116.34, 0.21), (116.51, 0.06), (116.61, 0.02)],
            MAT_TRIM,
        )

    shaft(
        "Eave",
        [(121.18, 10.98, 10.64), (121.63, 11.87, 11.47), (121.8, 11.87, 11.47)],
        MAT_TRIM,
    )
    # Slightly flared skirt. The upper pitches die into the octagonal drum.
    shaft(
        "Roof",
        [(121.75, 11.86, 11.46), (122.46, 10.38, 10.04), (128.06, 1.32, 1.32)],
        MAT_SLATE,
    )

    # Winter dormer heads, left to right at E x 115, 155 and 196. Run
    # the centre ridge into the hip. The outer bays have short blind backs.
    box("Gable", -1.76, 4.27, 3.26, 3.56, 120.45, 122.83)
    box("GableSill", -1.76, 5.64, 3.53, 0.79, 120.92, 121.15, MAT_TRIM)
    for i, (key, x, width, front, back, eave, peak) in enumerate(
        (
            ("Gable", -1.76, 3.84, 6.01, 2.40, 122.8, 125.38),
            ("Oriel0", -5.35, 2.26, 6.03, 4.08, 122.63, 124.05),
            ("Oriel1", 1.96, 2.26, 6.03, 4.08, 122.63, 124.05),
        )
    ):
        if i:
            taper(
                key,
                [
                    (119.51, x * 0.94, 4.85, 1.35, 0.95),
                    (119.87, x, 4.99, 1.76, 1.90),
                    (eave + 0.02, x, 4.99, 1.76, 1.90),
                ],
            )
            box(key + "SillLip", x, 5, 1.93, 2.08, 119.81, 119.97, MAT_TRIM)
            box(key + "Lip", x, 5, 1.96, 2.11, 122.42, 122.67, MAT_TRIM)
            light(f"OrielLight{i - 1}", x, 5.94, 0.6, 120, 121.91, 0.46, bars=1)
        b.gable(
            name + key + "Cap",
            *pos(x, (front + back) / 2),
            front - back,
            width,
            eave,
            peak,
            0,
            MAT_SLATE,
            GROUP,
        )
        if not i:
            b.gable(
                name + "GableFace",
                *pos(x, front - 0.08),
                0.24,
                3.28,
                eave - 0.02,
                peak - 0.37,
                0,
                MAT_WALL,
                GROUP,
            )
            for j, offset in enumerate((-0.62, 0.62)):
                light(
                    f"GableLight{j}",
                    x + offset,
                    front + 0.04,
                    0.49,
                    121.15,
                    123.02,
                    0.73,
                    bars=1,
                )
        box(
            f"IronRidge{i}",
            x,
            (front + back) / 2,
            0.13,
            front - back,
            peak - 0.13,
            peak + 0.06,
            MAT_TRIM,
        )
        pier(
            f"FinialGable{i}",
            x,
            front - 0.07,
            [(peak - 0.08, 0.074), (peak + 0.12, 0.057), (peak + 0.46, 0.012)],
            MAT_TRIM,
        )

    for i, x in enumerate((-3.97, 3.83)):
        pier(
            f"Spike{i}",
            x,
            0,
            [(121.74, 1.40), (124.37, 1.11), (128.67, 0.083)],
            MAT_SLATE,
        )
        pier(
            f"Finial{i}",
            x,
            0,
            [(128.59, 0.09), (128.82, 0.09), (128.90, 0.125), (129.45, 0.017)],
            MAT_TRIM,
        )

    # Capped stair turret with a narrow recessed neck below its iron crest.
    pier(
        "Stair",
        -4.65,
        -2.83,
        [
            (111, 0.64),
            (112.4, 0.97),
            (123.9, 0.97),
            (124.18, 1.07),
            (124.39, 1.07),
            (124.48, 0.73),
            (124.97, 0.73),
        ],
    )
    for i, z in enumerate((114.62, 117.1, 121.42, 123.95)):
        pier(f"StairBand{i}", -4.65, -2.83, [(z, 1.1), (z + 0.17, 1.1)], MAT_TRIM)
    pier(
        "StairFinial",
        -4.65,
        -2.83,
        [(124.92, 0.85), (125.14, 0.39), (125.44, 0.24)],
        MAT_SLATE,
    )
    pier(
        "FinialStair",
        -4.65,
        -2.83,
        [(125.36, 0.17), (125.62, 0.19), (126.70, 0.016)],
        MAT_TRIM,
    )

    pier("Cupola", 0, 0, [(127.81, 0.97), (128.91, 0.97), (129.02, 1.09)], MAT_TRIM)
    for j in range(8):
        a = pi / 8 + j * pi / 4
        pier(
            f"IronCage{j}",
            0.93 * cos(a),
            0.93 * sin(a),
            [(128.96, 0.085), (129.13, 0.057), (130.71, 0.057), (130.83, 0.085)],
            MAT_TRIM,
        )
        # Eight short rails leave the centre open in the elevated view.
        angle = j * pi / 4
        b.box(
            name + f"IronCageRail{j}",
            *pos(0.86 * cos(angle), 0.86 * sin(angle)),
            0.74,
            0.078,
            129.68,
            129.75,
            j * 45,
            MAT_TRIM,
            GROUP,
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
        pier(f"IronSpireBand{i}", 0, 0, [(z, r + 0.04), (z + 0.09, r + 0.02)], MAT_TRIM)
    pier(
        "FinialCrown",
        0,
        0,
        [(133.88, 0.094), (134.09, 0.085), (134.19, 0.114), (134.62, 0.016)],
        MAT_TRIM,
    )
