"""Twin turrets, stepped front and low shoulder beside the rear approach.

Winter A targets in native pixels. West slit centres near (1156,1140),
(1162,1260), (1170,1380). Gable hood (1531,1177), spring jambs x1496
and 1566 at y1237. Shoulder projection x1720–1820 under the small return
roof at y1235. Road-facing lancets and the depth of the oriel are inferred.
"""

import math

from .common import (
    MAT_DARK,
    MAT_SLATE,
    MAT_TRIM,
    MAT_WALL,
    P4_DATUMS,
    VIEW_ANGLE,
    hit,
    sd_box,
    sd_gable,
    sd_hip_roof,
    xy,
)

GROUP = "LeftApproach"


def _arc(radius, spring, rise, side):
    """Half of a two-centred pointed arch, from springing to crown."""
    r = (radius**2 + rise**2) / (2 * radius)
    for i in range(9):
        y = rise * i / 8
        yield side * (math.sqrt(max(0, r * r - y * y)) - r + radius), spring + y


def _hood(b, name, at, radius, spring, rise, width, front, back):
    for side in (-1, 1):
        rings = []
        inner = _arc(radius, spring, rise, side)
        outer = _arc(radius + width, spring, rise + width * 1.35, side)
        for (x, z), (u, v) in zip(inner, outer):
            rings.append([at(x, front, z), at(u, front, v), at(u, back, v), at(x, back, z)])
        b.loft_chain(f"{name}_{side}", rings, MAT_TRIM, GROUP)


def _light(b, name, at, span, base, top, radius, sill, spring, head, depth, trim, *, pane="_Glass"):
    """Closed pier, sill and spandrel solids either side of a recessed light.

    Local X spans the bay, Y runs inward from the face, Z is world height.
    The opening continues back to actual glazing, even on the turret facets.
    """

    def block(suffix, x0, x1, y0, y1, z0, z1, mat=MAT_WALL):
        corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        b.loft(
            name + suffix,
            [at(x, y, z0) for x, y in corners],
            [at(x, y, z1) for x, y in corners],
            mat,
            GROUP,
        )

    block("_Below", -span, span, 0, depth, base, sill)
    block(
        pane,
        -radius - 0.02,
        radius + 0.02,
        depth - 0.05,
        depth + 0.02,
        sill - 0.02,
        head + 0.02,
        MAT_DARK,
    )
    block(
        "_Sill",
        -radius - trim * 1.3,
        radius + trim * 1.3,
        -trim * 1.25,
        depth,
        sill - trim,
        sill,
        MAT_TRIM,
    )
    for side in (-1, 1):
        # Horizontal sections keep even the tight inner curve in convex
        # quads when a host diagnostic triangulates the solids by fan.
        profile = [(side * radius, sill), *_arc(radius, spring, head - spring, side), (0, top)]
        b.loft_chain(
            f"{name}_Pier{side}",
            [
                [at(x, 0, z), at(side * span, 0, z), at(side * span, depth, z), at(x, depth, z)]
                for x, z in profile
            ],
            MAT_WALL,
            GROUP,
        )
        x0, x1 = sorted((side * radius, side * (radius + trim)))
        block(f"_Jamb{side}", x0, x1, -trim * 0.55, 0.06, sill, spring, MAT_TRIM)
    _hood(b, name + "_Hood", at, radius, spring, head - spring, trim, -trim * 0.55, 0.06)


def _turret(b, name, u, depth, shaft, eave, roof, belts, slits):
    s, _, tip = hit(u, 910, depth)
    cx, cy = xy(s, depth)

    def course(suffix, stages, material):
        b.profile_tower(
            name + suffix,
            cx,
            cy,
            [(z, r, r) for z, r in stages],
            sides=16,
            yaw_deg=VIEW_ANGLE,
            mat=material,
            group=GROUP,
        )

    # From the first belt to the corbel spring, the outer 260 mm is
    # built facet by facet so the slit reveals are cut into the shaft.
    base = 73.20
    top = roof - 1.35
    course(
        "_Shaft",
        [
            (P4_DATUMS["foundation_z"], shaft + 0.42),
            (64, shaft + 0.34),
            (71.50, shaft + 0.28),
            (base, shaft),
            (base + 0.02, shaft - 0.26),
            (top - 0.02, shaft - 0.26),
            (top, shaft),
            (roof - 0.65, shaft + 0.55 * (eave - shaft)),
            (roof, eave),
        ],
        MAT_WALL,
    )
    for k, z in enumerate(belts):
        course(
            f"_Band_{k}",
            [
                (z - 0.23, shaft - 0.01),
                (z - 0.10, shaft + 0.11),
                (z + 0.04, shaft + 0.11),
                (z + 0.1, shaft + 0.02),
            ],
            MAT_TRIM,
        )
    course(
        "_Cornice",
        [
            (roof - 0.38, eave - 0.06),
            (roof - 0.18, eave + 0.12),
            (roof + 0.06, eave + 0.12),
        ],
        MAT_TRIM,
    )
    span = shaft * math.sin(math.pi / 16)
    face = shaft * math.cos(math.pi / 16)
    first_face = min(i for _, _, _, faces in slits for i in faces)
    for i in range(16):
        angle = VIEW_ANGLE + (i + 0.5) * 22.5
        a = math.radians(angle)
        c, t = math.cos(a), math.sin(a)

        def at(x, y, z):
            return cx + (face - y) * c - x * t, cy + (face - y) * t + x * c, z

        x, y, _ = at(0, -0.20, top)
        b.box(
            f"{name}_Corbel_{i}",
            x,
            y,
            0.48,
            0.18,
            top + 0.20,
            roof - 0.18,
            angle,
            MAT_TRIM,
            GROUP,
        )
        bottom = base
        for j, (sill, height, width, faces) in enumerate(slits):
            if i not in faces:
                continue
            _light(
                b,
                f"{name}_Slit_{i - first_face}_{j}",
                at,
                span,
                bottom,
                sill + height + 0.16,
                width / 2,
                sill,
                sill + height - width * 0.62,
                sill + height,
                0.28,
                0.065,
                pane="",
            )
            bottom = sill + height + 0.16
        b.loft(
            f"{name}_Ashlar_{i}",
            *[
                [at(x, y, z) for x, y in [(-span, 0), (span, 0), (span, 0.28), (-span, 0.28)]]
                for z in [bottom, top]
            ],
            MAT_WALL,
            GROUP,
        )

    b.pyramid(
        f"{name}Cap",
        cx,
        cy,
        eave + 0.14,
        eave + 0.14,
        roof + 0.02,
        float(tip),
        sides=16,
        yaw_deg=VIEW_ANGLE,
        mat=MAT_SLATE,
        group=GROUP,
    )


def build_cones(b):
    # Sparser far slit pattern and offset landings. Facet 12 faces the bend.
    _turret(
        b,
        "WestCone",
        1150,
        P4_DATUMS["west_cone_d"],
        2.05,
        2.48,
        89.10,
        (73.2, 78.1, 83.95),
        [
            (74.45, 1.52, 0.36, (12,)),
            (79.45, 1.53, 0.43, (12, 15)),
            (81.60, 1.12, 0.32, (12,)),
            (85.00, 1.83, 0.54, (12, 15)),
        ],
    )
    _turret(
        b,
        "InnerCone",
        1239,
        P4_DATUMS["inner_cone_d"],
        1.92,
        2.35,
        89.40,
        (73.2, 77.55, 84.5),
        [
            (74.65, 1.55, 0.40, (11, 14)),
            (79.15, 1.42, 0.36, (13, 15)),
            (81.46, 1.35, 0.39, (11, 14)),
            (85.55, 1.60, 0.42, (13, 15)),
        ],
    )


def _great_light(b, centre, d, eave):
    def at(x, y, z):
        return (*xy(centre + x, d + y), z)

    _light(b, "LeftGable_Win", at, 2.10, 73.10, eave, 1.56, 73.56, 82.10, 84.60, 0.78, 0.19)

    def frame(name, x, half, y0, y1, z0, z1, mat=MAT_TRIM):
        sd_box(
            b,
            "LeftGable_Win" + name,
            centre + x - half,
            centre + x + half,
            d + y0,
            d + y1,
            z0,
            z1,
            mat,
            GROUP,
        )

    # Three lower lancets with a traceried head. The lit patch in the
    # painting is ambiguous. One warm central pane leaves the outer pair dark.
    for i in (-1, 1):
        frame(f"Mul{i}", i * 0.495, 0.088, 0.10, 0.74, 73.54, 81.90)
        frame(f"Reed{i}", i * 0.495, 0.039, 0.04, 0.14, 73.54, 81.90)
        frame(f"Respond{i}", i * 1.51, 0.10, 0.14, 0.74, 73.54, 82.10)
        frame(f"Stop{i}", i * 1.64, 0.16, -0.18, 0.10, 81.91, 82.13)
    frame("Transom", 0, 1.56, 0.12, 0.76, 78.26, 78.43)
    frame("Quarry", 0, 0.43, 0.70, 0.74, 81.08, 82.76, MAT_DARK)
    for i in (-1, 0, 1):

        def local(x, y, z):
            return at(i * 0.99 + x, y, z)

        _hood(b, f"LeftGable_Foil{i}", local, 0.42, 81.83, 0.88, 0.14, 0.12, 0.74)

    # Carve the eye as a split ring so it stays open at the centre.
    for side in (-1, 1):
        rings = []
        for i in range(15):
            a = math.pi * i / 14
            rings.append(
                [
                    at(side * r * math.sin(a), y, 83.48 + r * math.cos(a))
                    for r, y in [(0.44, 0.11), (0.60, 0.11), (0.60, 0.74), (0.44, 0.74)]
                ]
            )
        b.loft_chain(f"LeftGable_Oculus{side}", rings, MAT_TRIM, GROUP)
    _hood(b, "LeftGable_Order", at, 1.405, 82.10, 2.29, 0.16, 0.14, 0.74)


def _steps(b, mid, d, eave, ridge, width):
    # Each coping returns over just the exposed shoulder. A continuous
    # coping at every level would stripe the entire front.
    count = 9
    step = (ridge + 0.24 - eave) / count
    run = (width - 0.62) / count
    for k in range(count):
        h = width - run * k
        z = eave + k * step
        prefix = f"LeftGable_FrontStep_{k}"
        sd_box(
            b,
            prefix,
            mid - h,
            mid + h,
            d - 0.12,
            d + 0.82,
            z,
            z + step,
            MAT_WALL,
            GROUP,
        )
        intervals = [(-h, h)] if k == count - 1 else [(-h, -h + run), (h - run, h)]
        for i, (a, c) in enumerate(intervals):
            sd_box(
                b,
                f"{prefix}_Return{i}",
                mid + a - 0.10,
                mid + c + 0.10,
                d - 0.25,
                d + 0.95,
                z + step - 0.03,
                z + step + 0.15,
                MAT_TRIM,
                GROUP,
            )


def build_gable_and_shoulder(b):
    """Build crow-stepped LeftGable (apex 1505, 995) and projecting LeftShoulder into Middle."""
    z_found = P4_DATUMS["foundation_z"]
    # LeftGable spans S=-79.2..-65.8 (centred at S=-72.5 -> apex projects to (1505, 995) at D=215.5)
    s0, s1 = -79.20, -65.80
    d0, d1 = P4_DATUMS["left_gable_d0"], P4_DATUMS["left_gable_d1"]  # 215.5..235.5
    z_eave = P4_DATUMS["left_gable_eave"]  # 87.30
    z_ridge = P4_DATUMS["left_gable_ridge"]  # 92.65
    sm = (s0 + s1) / 2.0  # -72.50

    # 1. Foundation, battered plinth & stepped horizontal stringcourse (winter v=1450..1530)
    sd_box(
        b,
        "LeftGable_Foundation",
        s0 - 0.35,
        s1 + 0.35,
        d0 - 0.35,
        d1 + 0.35,
        z_found,
        64.5,
        MAT_DARK,
        GROUP,
    )
    sd_box(
        b,
        "LeftGable_Plinth",
        s0 - 0.25,
        s1 + 0.25,
        d0 - 0.25,
        d1 + 0.25,
        64.0,
        72.2,
        MAT_WALL,
        GROUP,
    )
    sd_box(
        b,
        "LeftGable_PlinthCornice",
        s0 - 0.42,
        s1 + 0.42,
        d0 - 0.42,
        d1 + 0.32,
        72.1,
        73.1,
        MAT_TRIM,
        GROUP,
    )

    # Return lancets set back into a separate road-facing wall. The
    # lowest sill stays above the ivy roots and clear of the cornice.
    sd_box(b, "LeftGable_Core", s0 + 0.45, s1, d0 + 0.75, d1, 73.1, z_eave, MAT_WALL, GROUP)
    pitch = (d1 - d0 - 0.75) / 5
    for i in range(5):

        def along(x, y, z):
            return (*xy(s0 + y, d0 + 0.75 + (i + 0.5) * pitch + x), z)

        for j, (base, top, sill, spring, head) in enumerate(
            [(73.1, 79.5, 74.18, 76.96, 77.98), (79.5, z_eave, 80.45, 83.60, 84.62)]
        ):
            _light(
                b,
                f"LeftGable_Return{i}_{j}",
                along,
                pitch / 2,
                base,
                top,
                0.54,
                sill,
                spring,
                head,
                0.47,
                0.125,
            )
            dc = d0 + 0.75 + (i + 0.5) * pitch
            sd_box(
                b,
                f"LeftGable_ReturnBar{i}_{j}",
                s0 + 0.15,
                s0 + 0.44,
                dc - 0.055,
                dc + 0.055,
                sill,
                spring + 0.98,
                MAT_TRIM,
                GROUP,
            )
    sd_box(
        b,
        "LeftGable_Drip",
        s0 - 0.17,
        s0 + 0.09,
        d0 - 0.13,
        d1 + 0.08,
        79.35,
        79.58,
        MAT_TRIM,
        GROUP,
    )

    centre = -71.57
    sd_box(
        b,
        "LeftGable_FrontPierL",
        s0,
        centre - 2.1,
        d0,
        d0 + 0.75,
        73.10,
        z_eave,
        MAT_WALL,
        GROUP,
    )
    sd_box(
        b,
        "LeftGable_FrontPierR",
        centre + 2.1,
        s1,
        d0,
        d0 + 0.75,
        73.10,
        z_eave,
        MAT_WALL,
        GROUP,
    )
    _great_light(b, centre, d0, z_eave)
    # 3. Corbelled eave cornice along the right flank (winter x=1630..1840, v=1100..1130)
    sd_box(
        b,
        "LeftGable_EaveCornice",
        s0 - 0.24,
        s1 + 0.34,
        d0 - 0.20,
        d1 + 0.20,
        z_eave - 0.45,
        z_eave + 0.05,
        MAT_TRIM,
        GROUP,
    )
    # Rhythmic eave corbel brackets along the exposed right eave (S=s1)
    for k in range(12):
        dk = d0 + 0.8 + k * ((d1 - d0 - 1.6) / 11.0)
        sd_box(
            b,
            f"LeftGable_EaveCorb_{k}",
            s1 - 0.05,
            s1 + 0.36,
            dk - 0.16,
            dk + 0.16,
            z_eave - 0.95,
            z_eave - 0.40,
            MAT_TRIM,
            GROUP,
        )

    _steps(b, sm, d0, z_eave, z_ridge, (s1 - s0) / 2 + 0.08)
    # Steep pitched slate roof seated cleanly behind the crow-stepped gable parapet
    sd_gable(
        b,
        "LeftGableRoof",
        s0 + 0.08,
        s1 - 0.08,
        d0 + 0.55,
        d1 + 0.60,
        z_eave,
        z_ridge,
        cross=True,
        mat=MAT_SLATE,
        group=GROUP,
    )

    # Secondary connecting rear roof linking LeftGable seamlessly into BackRoof (D=232..241)
    sd_box(
        b,
        "LeftGable_RearLink",
        -69.5,
        -62.5,
        226.0,
        237.0,
        z_found,
        87.6,
        MAT_WALL,
        GROUP,
    )
    sd_gable(
        b,
        "LeftGable_RearLinkRoof",
        -69.5,
        -62.5,
        226.0,
        237.5,
        87.6,
        91.8,
        cross=False,
        mat=MAT_SLATE,
        group=GROUP,
    )

    # 5. Projecting LeftShoulder wing linking LeftGable (S=-65.8) cleanly into Middle (S=-57.2)
    sh_s0, sh_s1 = -66.40, -56.60
    sh_d0, sh_d1 = (
        P4_DATUMS["left_shoulder_d0"],
        P4_DATUMS["left_shoulder_d1"],
    )  # 212.5..225.5
    sh_eave = P4_DATUMS["left_shoulder_eave"]  # 82.00
    sh_ridge = P4_DATUMS["left_shoulder_ridge"]  # 84.80

    sd_box(
        b,
        "LeftShoulder_Foundation",
        sh_s0 - 0.25,
        sh_s1 + 0.25,
        sh_d0 - 0.25,
        sh_d1 + 0.25,
        z_found,
        64.5,
        MAT_DARK,
        GROUP,
    )
    sd_box(
        b,
        "LeftShoulder_Plinth",
        sh_s0 - 0.15,
        sh_s1 + 0.15,
        sh_d0 - 0.15,
        sh_d1 + 0.15,
        64.0,
        72.0,
        MAT_WALL,
        GROUP,
    )
    sd_box(
        b,
        "LeftShoulder_CorniceLow",
        sh_s0 - 0.25,
        sh_s1 + 0.25,
        sh_d0 - 0.25,
        sh_d1 + 0.15,
        71.9,
        72.5,
        MAT_TRIM,
        GROUP,
    )
    sd_box(
        b,
        "LeftShoulder_Core",
        sh_s0,
        sh_s1,
        sh_d0 + 0.60,
        sh_d1,
        72.5,
        sh_eave,
        MAT_WALL,
        GROUP,
    )

    # One low arched bay and three narrow flank lights below an upper tier.
    # The centre bay steps out in front of both storeys.
    for i, (a, c) in enumerate([(-66.40, -62.8), (-62.8, -59.7), (-59.7, -56.60)]):
        front = sh_d0 - (1.34 if i == 1 else 0)
        if i == 1:
            sd_box(
                b,
                "LeftShoulder_OrielBase",
                a,
                c,
                front,
                sh_d0 + 0.62,
                z_found,
                72.5,
                MAT_WALL,
                GROUP,
            )
            sd_box(
                b,
                "LeftShoulder_OrielCore",
                a,
                c,
                front + 0.60,
                sh_d0 + 0.62,
                72.5,
                81.30,
                MAT_WALL,
                GROUP,
            )
            sd_box(b, "LeftShoulder_OrielReturn", a, c, sh_d0, sh_d0 + 0.62, 81.30, sh_eave, MAT_WALL, GROUP)
            sd_hip_roof(
                b,
                "LeftShoulderRoof_Oriel",
                a - 0.24,
                c + 0.24,
                front - 0.25,
                sh_d0 + 0.16,
                81.30,
                81.89,
                mat=MAT_SLATE,
                group=GROUP,
            )
        ceiling = 81.30 if i == 1 else sh_eave
        for j, (base, top, sill, spring, head, count, r) in enumerate(
            [
                (
                    72.5,
                    78.94,
                    73.32 if i == 0 else 75.36,
                    76.76,
                    78.10 if i == 0 else 77.5,
                    (1, 2, 3)[i],
                    (1.06, 0.37, 0.29)[i],
                ),
                (78.94, ceiling, 79.48, 80.42, 80.94, 2, 0.325),
            ]
        ):
            pitch = (c - a) / count
            for k in range(count):

                def at(x, y, z):
                    return (*xy(a + (k + 0.5) * pitch + x, front + y), z)

                _light(
                    b,
                    f"LeftShoulder_Bay{i}_{j}_{k}",
                    at,
                    pitch / 2,
                    base,
                    top,
                    r,
                    sill,
                    spring,
                    head,
                    0.62,
                    0.14 if i == j == 0 else 0.078,
                )
        for label, z, over in [
            ("Sill", 72.5, 0.12),
            ("Belt", 78.94, 0.15),
            ("Bed", ceiling - 0.28, 0.12),
            ("Drip", ceiling - 0.08, 0.22),
        ]:
            if label in ("Bed", "Drip") and i != 1:
                continue
            sd_box(
                b,
                f"LeftShoulder_{label}{i}",
                a - (over if i != 2 else -over),
                c + (over if i != 0 else -over),
                front - over,
                sh_d0 + 0.1,
                z - 0.08,
                z + 0.08,
                MAT_TRIM,
                GROUP,
            )
    sd_box(
        b,
        "LeftShoulder_Bed",
        sh_s0 - 0.13,
        sh_s1 + 0.13,
        sh_d0 - 0.12,
        sh_d1 + 0.1,
        sh_eave - 0.48,
        sh_eave - 0.27,
        MAT_TRIM,
        GROUP,
    )
    sd_box(
        b,
        "LeftShoulder_EaveCornice",
        sh_s0 - 0.2,
        sh_s1 + 0.2,
        sh_d0 - 0.22,
        sh_d1 + 0.15,
        sh_eave - 0.28,
        sh_eave + 0.06,
        MAT_TRIM,
        GROUP,
    )
    sd_gable(
        b,
        "LeftShoulderRoof",
        sh_s0 - 0.18,
        sh_s1 + 0.18,
        sh_d0 - 0.29,
        sh_d1 + 0.20,
        sh_eave,
        sh_ridge,
        cross=False,
        mat=MAT_SLATE,
        group=GROUP,
    )
