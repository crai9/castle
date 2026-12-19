"""Independent, level crossing on the rear study copy of the lawn tower pair."""

from math import atan2, cos, degrees, hypot, pi, sin

import bpy

try:
    from greybox import promoted_layout as pl
except ImportError:
    from src.greybox import promoted_layout as pl
from study.masonry import Block, Face, LEAD, SLATE, TRIM, WALL, corbels, radial
from study.skyline import lead_spire, tabernacle
from study.surfaces import project

# World metres shared with the promoted greybox. Local u starts at the reserved stair, v points to the curtain.
DRUM = pl.UPPER_DRUM
SHAFT = pl.UPPER_SHAFT
LENGTH = pl.UPPER_LENGTH
ANGLE = pl.UPPER_ANGLE
AXIS = pl.UPPER_AXIS
DECK = pl.UPPER_DECK_Z
WALK = pl.UPPER_WALK
FLAGS = "MAT_Greybox_Paving"
# The measured interval controls the visible drip, not a stretch of the walls.
COURSES = pl.UPPER_COURSES
LEFT, RIGHT = pl.UPPER_LEFT, pl.UPPER_RIGHT
SPRING, CROWN = pl.UPPER_SPRING_Z, pl.UPPER_CROWN_Z


def point(u, v, z):
    c, s = AXIS
    return DRUM[0] + c * u - s * v, DRUM[1] + s * u + c * v, z


def _portal(b, station, sign, depth):
    # Jamb backs are bonded into the squared tower throat. At the tall end
    # the band above is supported across this arch rather than crossing the walk.
    f = Face(b, station, 0, sign * pi / 2)
    for side in (-1, 1):
        f.box(side * 2.18, 1.06, DECK - 0.23, DECK + 4.18, -depth, 0.0, WALL)
        f.box(side * 1.79, 0.32, DECK - 0.05, DECK + 2.67, -0.25, 0.26)
        f.box(side * 1.86, 0.53, DECK + 2.50, DECK + 2.74, -0.23, 0.32)
        f.box(side * 1.87, 0.51, DECK - 0.06, DECK + 0.4, -0.23, 0.34)
    rings = []
    for i in range(25):
        a = pi * i / 24
        x = 1.66 * cos(a)
        z = DECK + 2.65 + 1.28 * sin(a)
        rings.append(
            [
                f.point(x, d, h)
                for d, h in (
                    (-depth, z),
                    (0.0, z),
                    (0.0, DECK + 4.17),
                    (-depth, DECK + 4.17),
                )
            ]
        )
    b.loft_chain(rings, WALL)
    for radius, thick, out in ((1.63, 0.28, 0.29), (1.91, 0.105, 0.39)):
        b.loft_chain(
            [
                [
                    f.point(
                        (radius + t) * cos(a),
                        d,
                        DECK + 2.65 + (radius - 0.38 + t) * sin(a),
                    )
                    for t, d in ((0, -0.17), (thick, -0.17), (thick, out), (0, out))
                ]
                for a in [i * pi / 24 for i in range(25)]
            ],
            TRIM,
        )


def _door(b, station, side):
    """Boarded paired doors close the reserved rooms behind the landings."""
    f = Face(b, station, 0, side * pi / 2)
    oak = "STUDY_Hall_Oak"
    z = DECK
    f.box(0, 2.41, z, z + 2.82, -0.12, 0.0, oak)
    for j in range(12):
        f.box((j - 5.5) * 0.19, 0.184, z + 0.025, z + 2.76, -0.02, 0.052, oak)
    for hand in (-1, 1):
        f.box(1.29 * hand, 0.29, z, z + 2.79, -0.25, 0.17)
        f.box(1.29 * hand, 0.38, z, z + 0.32, -0.25, 0.23)
        f.box(1.29 * hand, 0.38, z + 2.55, z + 2.79, -0.25, 0.23)
        for height in (0.39, 1.53, 2.39):
            f.box(
                0.665 * hand, 0.99, z + height, z + height + 0.093, 0.038, 0.076, LEAD
            )
            for x in (0.23, 0.62, 1.05):
                f.box(
                    x * hand,
                    0.043,
                    z + height + 0.021,
                    z + height + 0.072,
                    0.068,
                    0.092,
                    LEAD,
                )
        f.box(0.142 * hand, 0.08, z + 1.09, z + 1.32, 0.039, 0.125, LEAD)
    f.box(0, 3.01, z + 2.77, z + 3.08, -0.23, 0.25)
    f.box(0, 3.18, z + 3.07, z + 3.22, -0.23, 0.36)


def _loop(f, outer, inner, depth):
    """Splay a real daylight opening back through a 2 m wall."""
    lo, hi = DECK + 0.91, DECK + 3.28
    for side in (-1, 1):
        # The inner and outer returns are mitred against the adjacent arcs.
        f.b.loft(
            *[
                [
                    f.point(side * u, d, z)
                    for u, z in ((half, lo), (extent, lo), (extent, hi), (half, hi))
                ]
                for half, extent, d in (
                    (0.34, outer + 0.008, 0),
                    (0.60 * inner, inner + 0.008, -depth),
                )
            ],
            WALL,
        )
        f.box(0.43 * side, 0.18, lo, hi, -0.09, 0.12)
    f.box(0, 1.29, lo - 0.15, lo, -0.12, 0.23)
    f.box(0, 1.29, hi, hi + 0.16, -0.12, 0.23)
    f.box(0, 0.04, lo - 0.04, hi + 0.04, -0.09, -0.03, LEAD)


def _drum(b, detail):
    # Rebuild the original spiral wall and base opening in place. Only the
    # landing register is interrupted. Cap the stair reserve above 109.
    x, y = DRUM
    wall = b.add_hollow_cylinder_arc
    wall(x, y, 3.05, 5.05, 64, 68.2, 296, 604, segments=56)
    b.add_cylinder(x, y, 63.2, 64, 3.11, segments=48, mat=FLAGS)
    wall(x, y, 3.05, 5.05, 68.2, DECK - 0.04, 0, 360, segments=64)
    a = degrees(ANGLE)
    for lo, hi in ((DECK - 0.04, DECK + 0.91), (DECK + 3.28, DECK + 4.13)):
        wall(x, y, 3.05, 5.05, lo, hi, a + 34, a + 326, segments=56)
    for lo, hi in ((34, 94), (122, 238), (266, 326)):
        wall(
            x,
            y,
            3.05,
            5.05,
            DECK + 0.91,
            DECK + 3.28,
            a + lo,
            a + hi,
            segments=round((hi - lo) / 5),
        )
    # Two high side lights in the landing register beside the reserved stair.
    half = 14 * pi / 180
    for direction in (-1, 1):
        t = ANGLE + direction * 108 * pi / 180
        f = Face(
            detail,
            x + 5.05 * cos(half) * cos(t),
            y + 5.05 * cos(half) * sin(t),
            t + pi / 2,
        )
        _loop(f, 5.05 * sin(half), 3.05 * sin(half), 2 * cos(half))
    wall(x, y, 3.05, 5.05, DECK + 4.13, 115.6, 0, 360, segments=64)
    b.add_cylinder(x, y, 115.4, 115.6, 5.16, segments=48)
    for level in (77, 87, 98):
        wall(x, y, 4.93, 5.30, level, level + 0.45, 0, 360, segments=48)
    wall(x, y, 4.85, 5.55, 114.33, 115.6, 0, 360, segments=48)
    b.add_crenellations_circle(x, y, 5.55, 115.6, merlon_h=0.75, count=24)
    b.add_cylinder(x, y, 115.6, 141, 5.2, 0, 40, mat=SLATE)
    lead_spire(detail, x, y, 141, 115.6, 5.2, 10)
    for f in radial(detail, x, y, 4.49, 8, 0.16):
        xx, yy, _ = f.point(0, 0, 115.6)
        tabernacle(detail, xx, yy, 115.55, 0.684, 7.32)
    for z, r in (
        (77.45, 5.33),
        (87.45, 5.33),
        (98.45, 5.33),
        (108.36, 5.68),
        (114.34, 5.59),
        (115.45, 5.7),
    ):
        detail.add_hollow_cylinder_arc(
            x, y, 4.98, r, z, z + 0.172, 0, 360, segments=64, mat=TRIM
        )
    # Lower machicolations are cantilevered from the hollow wall, not
    # continuous solid discs through the spiral.
    for f in radial(detail, x, y, 5.05, 27, 0.5):
        detail.loft_chain(
            [
                [
                    f.point(u, d, z)
                    for u, d in ((-w, -0.14), (w, -0.14), (w, s), (-w, s))
                ]
                for z, w, s in (
                    (106.91, 0.135, 0.125),
                    (107.7, 0.165, 0.48),
                    (108.4, 0.214, 0.61),
                )
            ],
            TRIM,
        )
    for f in radial(detail, x, y, 5.05, 27):
        f.hood(0, 0.851, 107.68, 0.51, 0.127, -0.10, 0.503)
    for i, z in enumerate((72, 79, 84, 88.5, 92.1, 95.5, 99.2, 102.8, 105.18, 110.1)):
        for j, f in enumerate(radial(detail, x, y, 5.04, 13, 0.48 * (i % 2))):
            if j in (2, 3, 4) or i == 9 and j in (0, 7, 10, 12):
                continue
            if 8 <= j <= 10 and i in (1, 3, 6):
                f.light(0, 1.09, z, z + 3.5, lights=2, trim=0.111)
                for s in (-1, 1):
                    f.hood(0.266 * s, 0.468, z + 2.41, 0.555, 0.067, 0.017, 0.14)
            elif not (8 <= j <= 10 and i in (4, 7)):
                f.light(0, 0.361, z, z + 1.55, trim=0.085)

    # Flank the abutment with two distinct stair turrets. Their eaves
    # and lead hips must remain outboard of both parapets.
    for x, y, r, eave, peak in (
        (13.50, 22.74, 1.49, 116, 120.74),
        (17.96, 36, 3.60, 106, 112),
    ):
        b.add_cylinder(x, y, 64, eave, r, segments=24)
        b.add_cylinder(x, y, eave - 0.7, eave + 0.2, r, r + 0.2, 24)
        b.add_cylinder(x, y, eave + 0.2, peak, r + 0.18, 0, 24, mat=SLATE)
        lead_spire(detail, x, y, peak, eave + 0.2, r + 0.18, 8)
        for f in radial(detail, x, y, r - 0.018, int(r * 3.2)):
            for z in range(73, int(eave) - 3, 8):
                f.light(0, 0.39, z, z + 1.67, trim=0.081)
        for z in (80, 92, 101, eave - 2):
            detail.add_cylinder(x, y, z, z + 0.24, r + 0.15, segments=32, mat=TRIM)
        corbels(detail, x, y, r, eave - 0.67, int(r * 5.6), 0.53)


def _shaft(b, detail):
    # Octagonal sections with narrow ribs. Above the gallery, the western
    # panel opens into a vaulted landing. The room beyond stays reserved.
    x = LENGTH
    r = 7.77
    face = r * cos(pi / 8)
    b.add_cylinder(x, 0, 64, DECK - 0.03, r, segments=8, phase_rad=pi / 8)
    b.add_cylinder(x, 0, DECK + 4.08, 145, r, segments=8, phase_rad=pi / 8)

    b.add_box(x - 1.66, x + 2.11, -5.31, 5.31, DECK - 0.05, DECK + 4.11, WALL)
    for lo, hi in ((DECK - 0.05, DECK + 0.91), (DECK + 3.28, DECK + 4.1)):
        b.add_hollow_cylinder_arc(x, 0, 5.61, r, lo, hi, 202.5, 517.5, segments=7)
    b.add_hollow_cylinder_arc(
        x, 0, 5.61, r, DECK + 0.91, DECK + 3.28, 247.5, 472.5, segments=5
    )
    # The two diagonal panels flanking the bridge admit lateral daylight.
    for sign in (-1, 1):
        t = pi + sign * pi / 4
        side = Face(detail, x + face * cos(t), face * sin(t), t + pi / 2)
        _loop(side, r * sin(pi / 8), 5.61 * sin(pi / 8), (r - 5.61) * cos(pi / 8))
    b.add_cylinder(
        x, 0, DECK - 0.07, DECK - 0.004, 5.73, segments=8, phase_rad=pi / 8, mat=FLAGS
    )
    _door(detail, x - 1.66, -1)
    _portal(detail, x - face, -1, 1.97)
    b.add_cylinder(x, 0, 144.3, 145.8, r + 0.33, segments=8, phase_rad=pi / 8, mat=TRIM)
    b.add_crenellations_circle(
        x, 0, 7.61, 145.8, merlon_h=2.3, count=16, parapet_t=0.85, mat=TRIM
    )
    for j in range(8):
        a = pi / 8 + j * pi / 4
        u, v = x + r * cos(a), r * sin(a)
        b.add_cylinder(u, v, 64, 145, 0.68, 0.55, 6, mat=TRIM)
        for z in COURSES:
            detail.add_cylinder(u, v, z - 0.43, z - 0.12, 0.58, 0.79, 6, mat=TRIM)
            detail.add_cylinder(u, v, z - 0.12, z + 0.08, 0.80, segments=6, mat=TRIM)
            detail.add_cylinder(u, v, z + 0.08, z + 0.33, 0.80, 0.55, 6, mat=TRIM)
    bottom = 64
    for i, z in enumerate(COURSES):
        for j, f in enumerate(radial(detail, x, 0, face, 8)):
            if (j == 6 and i in (3, 4)) or (j == 0 and i < 2):
                continue
            # Interrupt the diagonal mullions at the landing lights, leave
            # a full voussoir depth over the western portal.
            if i == 4 and j in (5, 7):
                for offset in (-0.68, 0.68):
                    f.light(offset, 0.60, bottom + 1.13, bottom + 3.79, trim=0.104)
                continue
            if i == 5 and j in (5, 6, 7):
                for offset in (-0.66, 0.66):
                    f.light(offset, 0.74, bottom + 2.23, bottom + 4.59, trim=0.12)
                f.box(0, 2.6, bottom + 1.90, bottom + 2.13, -0.14, 0.23)
                f.light(0, 0.56, z - 3.03, z - 0.77, trim=0.104)
                continue
            # Alternating recessed pairs, staggered singles and narrow jamb ribs.
            for side in (-1, 1):
                f.box(1.66 * side, 0.152, bottom + 0.04, z - 0.14, -0.16, 0.12)
                f.box(1.66 * side, 0.24, z - 0.49, z - 0.03, -0.18, 0.19)
            sill = bottom + 0.86
            for offset in (-0.675, 0.675):
                f.light(offset, 0.72, sill, sill + 2.78, trim=0.11)
            f.box(0, 2.62, sill - 0.24, sill - 0.1, -0.15, 0.24)
            f.hood(0, 2.41, sill + 2.45, 0.95, 0.114, -0.13, 0.17)
            if (j + i) % 2:
                for offset in (-0.49, 0.49):
                    f.light(offset, 0.59, z - 3.57, z - 0.96, trim=0.092)
            else:
                f.light(0, 0.64, z - 3.37, z - 1.02, trim=0.102)
        # Rings at the western door head stop on its piers.
        if i == 4:
            detail.add_hollow_cylinder_arc(
                x,
                0,
                r - 0.21,
                r + 0.27,
                z - 0.32,
                z,
                247.5,
                472.5,
                segments=5,
                mat=TRIM,
            )
        else:
            detail.add_cylinder(
                x, 0, z - 0.34, z - 0.14, r - 0.1, r + 0.26, 8, pi / 8, TRIM
            )
            detail.add_cylinder(
                x,
                0,
                z - 0.14,
                z + 0.03,
                r + 0.30,
                segments=8,
                phase_rad=pi / 8,
                mat=TRIM,
            )
            detail.add_cylinder(
                x, 0, z + 0.03, z + 0.16, r + 0.29, r - 0.05, 8, pi / 8, TRIM
            )
        bottom = z


def _bridge(b, detail):
    # Piers down to the plateau and into the receiving towers.
    end = LENGTH - 7.1
    for start, stop in ((3.06, LEFT), (RIGHT, end + 0.4)):
        b.add_box(start, stop, -2.26, 2.26, 64, DECK - 0.14, WALL)
        detail.add_box(
            start - 0.11, stop + 0.11, -2.55, 2.55, SPRING - 0.24, SPRING + 0.05, TRIM
        )
    b.add_box(3.35, 6.85, -4.15, -1.96, 64, DECK - 0.05, WALL)
    for u, sign in ((LEFT, -1), (RIGHT, 1)):
        for side in (-1, 1):
            edge = Face(detail)
            for z in (77, 87, 98, SPRING - 0.56):
                edge.box(u + 0.39 * sign, 0.86, z, z + 0.19, side * 2.09, side * 2.72)
            edge.box(
                u + 0.39 * sign, 0.67, 64, SPRING - 0.22, side * 2.16, side * 2.56, WALL
            )
    # Blank west pier is the support for both the spring and the landing.
    # Its lower register carries narrow windows clear of the stair turret.
    for side in (-1, 1):
        f = Face(detail, 7.98, 2.26 * side, pi if side > 0 else 0)
        for z in (77, 87, 98):
            f.box(0, 2.31, z, z + 0.17, -0.08, 0.18)
        for z in (71, 80, 90, 99):
            f.light(0, 0.48, z, z + 2.04, trim=0.085)
        head = Face(detail, LEFT, 0, pi / 2)
        head.box(side * 1.66, 0.31, 64, SPRING - 0.22, -0.17, 0.08)
    _portal(detail, 5.06, 1, 2.62)
    b.add_box(-3.14, -2.18, -2.03, 2.03, DECK - 0.02, DECK + 4.14, WALL)
    _door(detail, -2.18, 1)
    # A single flag bed carries through the arches and onto both landings.
    # Truncate the landing slab at the very same joint as the span paving.
    cut = 2.31
    radius = 3.25
    profile = []
    for i in range(49):
        a = pi / 4 + i * 1.5 * pi / 48
        profile.append((min(cut, radius * cos(a)), radius * sin(a)))
    profile[0] = (cut, profile[0][1])
    profile[-1] = (cut, profile[-1][1])
    b.loft(*[[(u, v, z) for u, v in profile] for z in (109.02, DECK)], FLAGS)
    b.add_box(cut, LENGTH - 1.42, -2.20, 2.20, DECK - 0.16, DECK, FLAGS)
    b.add_box(end, LENGTH - 1.42, -2.2, 2.2, DECK - 0.28, DECK - 0.12, WALL)
    mid = (LEFT + RIGHT) / 2
    half = (RIGHT - LEFT) / 2

    def section(t, offset=0):
        return mid + (half + offset) * cos(t), SPRING + (CROWN - SPRING + offset) * sin(
            t
        )

    angles = [i * pi / 66 for i in range(67)]
    profile = [section(t) for t in angles]
    b.loft_chain(
        [
            [
                (x, y, h)
                for y, h in (
                    (-2.2, z),
                    (2.2, z),
                    (2.2, DECK - 0.145),
                    (-2.2, DECK - 0.145),
                )
            ]
            for x, z in profile
        ],
        WALL,
    )
    for side in (-1, 1):
        for lo, hi, out in ((0, 0.50, 2.37), (0.49, 0.66, 2.48)):
            detail.loft_chain(
                [
                    [
                        (x, y * side, z)
                        for off, y in ((lo, 2.09), (lo, out), (hi, out), (hi, 2.09))
                        for x, z in [section(t, off)]
                    ]
                    for t in angles
                ],
                TRIM,
            )
        for i in range(33):
            key = i == 16
            detail.loft_chain(
                [
                    [
                        (x, y * side, z)
                        for off, y in (
                            (-0.054 if key else 0.04, 2.29),
                            (-0.054 if key else 0.04, 2.59 if key else 2.434),
                            (0.795 if key else 0.47, 2.59 if key else 2.434),
                            (0.795 if key else 0.47, 2.29),
                        )
                        for x, z in [section(t, off)]
                    ]
                    for t in ((i + 0.017) * pi / 33, (i + 0.983) * pi / 33)
                ],
                TRIM,
            )
        f = Face(detail)
        for z, depth in ((DECK - 0.53, 2.36), (DECK - 0.23, 2.49)):
            f.box((end + 5) / 2, end - 5, z, z + 0.22, side * 2.07, side * depth)
        for j in range(35):
            f.box(
                5.47 + j * 0.623,
                0.23,
                DECK - 0.76,
                DECK - 0.46,
                side * 2.06,
                side * 2.39,
            )
        f.box(
            (end + 5) / 2,
            end - 5,
            DECK - 0.14,
            DECK + 0.81,
            side * 1.70,
            side * 2.24,
            WALL,
        )
        pitch = (end - 5) / 11
        for i in range(11):
            x = 5 + (i + 0.5) * pitch
            f.box(x, pitch - 0.012, DECK + 0.79, DECK + 0.87, side * 1.625, side * 2.36)
            f.box(x, 1.02, DECK + 0.86, DECK + 1.17, side * 1.70, side * 2.24, WALL)
            f.box(x, 1.15, DECK + 1.16, DECK + 1.28, side * 1.625, side * 2.33)


def _curtain(b):
    # Stepped parapet carried into the northern turret and the tall octagon.
    for j in range(5):
        x = 18 + j * 3.4
        z = 83.5 + j * 0.46
        b.add_box(x, x + 3.4, 33.6, 35.6, 63, z, WALL)
        for y in (33.6, 35.6):
            b.add_box(x, x + 3.4, y - 0.14, y + 0.14, z - 0.41, z - 0.18, TRIM)
            b.add_box(x, x + 3.4, y - 0.22, y + 0.22, z - 0.18, z + 0.06, TRIM)
            for k in range(3):
                u = x + (k + 0.5) * 3.4 / 3
                b.add_box(
                    u - 0.28, u + 0.28, y - 0.09, y + 0.09, z + 0.05, z + 0.59, WALL
                )
                b.add_box(
                    u - 0.33, u + 0.33, y - 0.14, y + 0.14, z + 0.58, z + 0.73, TRIM
                )
        Face(b, 0, 33.6).light(x + 1.7, 0.32, z - 5.5, z - 3.68, trim=0.11)
    for x, eave, peak, radius in [
        (22.61, 87.72, 93.48, 0.99),
        (25.34, 87.36, 91.35, 0.61),
    ]:
        b.add_cylinder(
            x, 34.6, 83.35, eave, radius, segments=8, phase_rad=pi / 8, mat=WALL
        )
        b.add_cylinder(
            x,
            34.6,
            eave - 0.144,
            eave + 0.058,
            radius * 1.06,
            radius * 1.24,
            8,
            pi / 8,
            TRIM,
        )
        b.add_cylinder(
            x, 34.6, eave, peak - 0.46, radius * 1.24, 0.05, 8, pi / 8, SLATE
        )
        b.add_cylinder(x, 34.6, peak - 0.61, peak, 0.068, 0, 8, pi / 8, LEAD)
        for f in radial(b, x, 34.6, radius * 0.92, 8):
            f.light(0, radius * 0.31, 85.11, eave - 0.22, trim=0.061)


def apply(scene):
    """Retire only the isolated study span, curtain, tower pair and their roofs."""
    from src.rear.roofing import build_tiles

    names = (
        "STR_RoundGrandTower",
        "STUDY_Skyline_RoundTower",
        "STR_TallGrandTower",
        "STUDY_Skyline_ButtressedTower",
        "STR_SkybridgeArch",
        "STUDY_Skyline_Bridge",
        "STUDY_Skyline_Curtain",
    )
    collections = [scene.objects[name].users_collection[0] for name in names]
    for obj in list(scene.objects):
        if obj.name in names or obj.name.startswith(
            tuple("STUDY_Slate_" + n for n in names)
        ):
            bpy.data.objects.remove(obj, do_unlink=True)
    blocks = [Block(n) for n in names]
    _drum(*blocks[:2])
    _shaft(*blocks[2:4])
    _bridge(*blocks[4:6])
    _curtain(blocks[-1])
    objects = [
        b.place(col, *DRUM, ANGLE) if i in range(2, 6) else b.place(col)
        for i, (b, col) in enumerate(zip(blocks, collections))
    ]
    bpy.context.view_layer.update()
    for obj in objects:
        project(obj)
    arch = objects[4]
    mesh = arch.data
    uv = mesh.uv_layers["Study_Metres"].data
    for face in mesh.polygons:
        if mesh.materials[face.material_index].name == FLAGS and face.normal.z > 0.99:
            for loop in face.loop_indices:
                v = mesh.vertices[mesh.loops[loop].vertex_index].co
                uv[loop].uv = (v.y / 7.8, v.x / 7.8)
    build_tiles(objects)
