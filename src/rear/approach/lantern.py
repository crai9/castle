"""The left approach lantern. Native winter A, x 1260–1510, y 590–1570.

Keep the reviewed octagonal axis and neck. Read the luminous patches as
occupied bays. The open head, depth of the reveals and far sides are inferred.
"""

from math import cos, pi, radians, sin, sqrt, tan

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
    xy,
)

GROUP = "LeftApproach"
PREFIX = "LeftLantern_"
HALF_FACE = tan(pi / 8)


class _Bay:
    """One octagon face. Distances out from the axis are apothems."""

    def __init__(self, builder, centre, i):
        self.b = builder
        self.i = i
        self.centre = centre
        angle = radians(VIEW_ANGLE + i * 45)
        self.c, self.s = cos(angle), sin(angle)

    def point(self, x, d, z):
        cx, cy = self.centre
        return cx + d * self.c - x * self.s, cy + d * self.s + x * self.c, z

    def name(self, key):
        return f"{PREFIX}{key}_{self.i}"

    def box(self, key, x, w, d0, d1, low, high, mat=MAT_TRIM):
        self.b.box(
            self.name(key),
            *self.point(x, (d0 + d1) / 2, 0)[:2],
            d1 - d0,
            w,
            low,
            high,
            VIEW_ANGLE + self.i * 45,
            mat,
            GROUP,
        )

    def sweep(self, key, lower, upper, d0, d1, mat=MAT_TRIM):
        self.b.loft_chain(
            self.name(key),
            [
                [
                    self.point(x, d, z)
                    for (x, z), d in ((a, d0), (a, d1), (b, d1), (b, d0))
                ]
                for a, b in zip(lower, upper)
            ],
            mat,
            GROUP,
        )

    def light(
        self, key, x, r, sill, spring, rise, glass, front, trim, lit=False, top=None
    ):
        # Use the High Lantern's pointed profile, swept as a continuous order.
        def arc(radius, height):
            return [
                (x + radius * t, spring + height * sqrt(1 - abs(t) ** 1.48))
                for t in (i / 10 for i in range(-10, 11))
            ]

        inner = arc(r, rise)
        pane = [(x - r, sill), *inner, (x + r, sill)]
        self.b.loft(
            self.name(("Lit" if lit else "Pane") + key),
            *[[self.point(u, d, z) for u, z in pane] for d in (glass - 0.08, glass)],
            MAT_DARK,
            GROUP,
        )
        self.sweep(
            key + "Order", inner, arc(r + trim, rise + trim), glass - 0.03, front
        )
        if top is not None:
            self.sweep(
                key + "Head",
                inner,
                [(u, top) for u, _ in inner],
                glass - 0.055,
                front - 0.13,
                MAT_WALL,
            )
        for j, sign in enumerate((-1, 1)):
            # The paired arches share one central mullion.
            if x > 0 and sign == -1:
                continue
            self.box(
                f"{key}Jamb{j}",
                x + sign * (r + trim / 2),
                trim,
                glass - 0.03,
                front,
                sill,
                spring,
            )
        # A saddle bar breaks the reflection without filling the reveal.
        if spring - sill > 1.8:
            z = (spring + sill) / 2
            self.box(
                "LeadBar" + key,
                x,
                r * 2 + 0.04,
                glass - 0.01,
                glass + 0.05,
                z - 0.027,
                z + 0.027,
            )

    def stage(self, k, base, top, face, radius, rise, head):
        tag = f"Stage{k}"
        spring = head - rise
        sill = base + 0.27
        glass = face - 0.30
        # Mitre the two cheeks on the octagon arrises. The solid core stops
        # behind the glass and the masonry spandrel returns over the pane.
        for j, sign in enumerate((-1, 1)):
            plan = [
                (sign * x, d)
                for x, d in (
                    (radius, glass - 0.07),
                    ((glass - 0.07) * HALF_FACE, glass - 0.07),
                    (face * HALF_FACE, face),
                    (radius, face),
                )
            ]
            self.b.loft(
                self.name(f"{tag}Cheek{j}"),
                *[[self.point(x, d, z) for x, d in plan] for z in (base, top)],
                MAT_WALL,
                GROUP,
            )
            self.box(
                f"{tag}Impost{j}",
                sign * (radius + 0.06),
                0.24,
                face - 0.1,
                face + 0.18,
                spring - 0.09,
                spring + 0.03,
            )
        self.box(
            tag + "Sill",
            0,
            2 * radius + 0.46,
            glass - 0.08,
            face + 0.20,
            base + 0.08,
            sill + 0.02,
        )
        self.light(
            tag,
            0,
            radius,
            sill,
            spring,
            rise,
            glass,
            face + 0.13,
            0.12,
            lit=(k, self.i) in {(0, 6), (2, 6), (3, 7)},
            top=top,
        )
        if k >= 2:
            self.box(
                tag + "Mullion",
                0,
                0.085,
                glass - 0.025,
                face + 0.025,
                sill,
                head + 0.02,
            )

    def chamber(self):
        # Twin lancets below an unglazed, pierced quatrefoil.
        for j, sign in enumerate((-1, 1)):
            self.light(
                f"Twin{j}",
                sign * 0.375,
                0.325,
                94.18,
                96.91,
                1.01,
                2.01,
                2.37,
                0.10,
                lit=self.i == 7 and j == 0,
            )
            self.box(f"LeadRespond{j}", sign * 0.83, 0.19, 1.96, 2.55, 94.14, 97.12)
            self.box(f"Capital{j}", sign * 0.83, 0.29, 2.03, 2.60, 96.87, 97.09)

        # Two recessed orders under a metal-clad hood.
        def arc(r, h):
            return [
                (r * t, 97.08 + h * sqrt(1 - abs(t) ** 1.48))
                for t in (i / 12 for i in range(-12, 13))
            ]

        self.sweep(
            "LeadSpandrel",
            arc(0.84, 2.43),
            [(u, 99.98) for u, _ in arc(0.84, 2.43)],
            2.0,
            2.36,
        )
        self.sweep("Arch", arc(0.73, 2.27), arc(0.84, 2.43), 2.01, 2.44)
        self.sweep("LeadHood", arc(0.82, 2.40), arc(0.95, 2.57), 2.28, 2.58)
        for j in range(2):
            angles = [pi * (j + i / 24) for i in range(25)]
            hole, rim = [], []
            for a in angles:
                r = 0.42 + 0.082 * cos(4 * a)
                hole.append((r * cos(a), 98.38 + r * sin(a)))
                rim.append((0.63 * cos(a), 98.38 + 0.63 * sin(a)))
            self.sweep(f"Foil{j}", hole, rim, 2.06, 2.31)


def build(b):
    depth = P4_DATUMS["left_lantern_d"]
    s, _, tip = hit(1346, 595, depth)
    centre = xy(s, depth)

    def octagon(key, rows, mat=MAT_TRIM):
        b.profile_tower(
            PREFIX + key,
            *centre,
            [(z, r, r) for z, r in rows],
            8,
            VIEW_ANGLE,
            22.5,
            mat,
            GROUP,
        )

    octagon("Shaft", [(50, 3.55), (64, 3.35), (71.6, 3.0), (75.4, 2.98)], MAT_WALL)
    octagon("Foot", [(71.2, 2.99), (71.52, 3.26), (71.72, 3.26), (71.86, 2.98)])
    # Front sills in winter at rows 1430, 1366, 1290, 1145. The secondary
    # drip over the second tall stage corresponds to row 1170.
    levels = [
        (75.36, 78.0, 2.74, 0.39, 0.58, 77.49),
        (78.0, 81.1, 2.72, 0.43, 0.68, 80.41),
        (81.1, 86.97, 2.70, 0.58, 1.08, 85.37),
        (86.97, 91.91, 2.66, 0.55, 0.96, 90.48),
    ]
    for k, (z, top, face, *_) in enumerate(levels):
        core = (face - 0.345) / cos(pi / 8)
        octagon(f"Core{k}", [(z, core), (top, core)], MAT_WALL)
        r = face / cos(pi / 8)
        octagon(
            f"Ledge_{k}",
            [
                (z - 0.37, r - 0.02),
                (z - 0.13, r + 0.22),
                (z - 0.08, r + 0.35),
                (z + 0.10, r + 0.35),
                (z + 0.19, r + 0.04),
            ],
        )
    octagon("String", [(85.77, 2.91), (85.89, 3.11), (86.02, 3.11), (86.05, 2.91)])
    octagon(
        "Gallery",
        [
            (91.69, 2.87),
            (91.9, 3.21),
            (92.06, 3.21),
            (92.68, 3.48),
            (92.76, 3.63),
            (93.06, 3.63),
            (93.13, 3.31),
        ],
    )
    octagon("Dais", [(93.10, 2.83), (94.08, 2.79), (94.22, 2.88)], MAT_WALL)
    # Keep the dark recess below the springing only. The pierced heads
    # above are open all the way across the chamber.
    octagon("BelfryCore", [(94.18, 2.12), (96.91, 2.12)], MAT_DARK)
    # The cap is inset behind the corner pins. At winter rows 700 and
    # 760 its visible slopes are about 49 and 80 pixels across.
    eave, radius = 100.10, 2.08
    octagon("LeadCurb", [(99.83, 2.65), (99.97, 2.73), (eave + 0.01, radius - 0.02)])
    b.pyramid(
        "LeftLanternCap",
        *centre,
        radius,
        radius,
        eave,
        tip,
        8,
        VIEW_ANGLE,
        22.5,
        MAT_SLATE,
        GROUP,
    )

    for i in range(8):
        bay = _Bay(b, centre, i)
        for k, row in enumerate(levels):
            bay.stage(k, *row)
        bay.chamber()
        # A thin open parapet shadows the broad drip below the twin lights.
        bay.box("Rail", 0, 2.68, 3.04, 3.30, 93.63, 93.77)
        for j, x in enumerate((-1.30, -0.43, 0.43)):
            bay.box(f"Baluster{j}", x, 0.16, 3.07, 3.26, 93.05, 93.65)
        corner = _Bay(b, centre, i + 0.5)
        b.profile_tower(
            bay.name("LeadPier"),
            *corner.point(0, 2.61, 0)[:2],
            [
                (z, r, r)
                for z, r in [
                    (94.16, 0.31),
                    (94.51, 0.27),
                    (99.86, 0.17),
                    (100.14, 0.19),
                    (100.73, 0.025),
                ]
            ],
            8,
            VIEW_ANGLE,
            22.5,
            MAT_TRIM,
            GROUP,
        )
        b.loft_chain(
            bay.name("LeadHip"),
            [
                [
                    corner.point(x, r + delta, z)
                    for x, delta in (
                        (-0.047, -0.08),
                        (0.047, -0.08),
                        (0.047, 0.06),
                        (-0.047, 0.06),
                    )
                ]
                for r, z in ((radius, eave), (radius * 0.1, eave + 0.9 * (tip - eave)))
            ],
            MAT_TRIM,
            GROUP,
        )

    sd_box(
        b, "LeftLantern_Neck", -76.5, -73.2, 206.0, 216.2, 50.0, 87.2, MAT_WALL, GROUP
    )
    sd_gable(
        b,
        "LeftLantern_NeckRoof",
        -76.3,
        -73.4,
        206.5,
        216.5,
        87.2,
        89.6,
        cross=True,
        mat=MAT_SLATE,
        group=GROUP,
    )
