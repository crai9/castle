"""Pierced garden elevation and end drums from the upper left of above.png.

Native pixels. The two visible upper arch heads are (279,455), (509,470),
their balcony is around y=625 and the lower pair are (318,685), (536,708).
The first glazed windows above them centre on x=259/394/566/754/950.
Only the elevation is known. Gallery depth and the returns are inferred.
"""

import math

import bpy

from rear import high

from greybox.terrain_and_ascent import _add_arched_wall_y, _arch_profile_pts
from study.masonry import Block, Face, TRIM, WALL, DARK, SLATE, LEAD, radial, corbels

# Local stations obtained by intersecting the painted arch crowns with the
# existing front plane. Preserve the two outer limits and the NW wing gap.
PIERS = (-2.65, 4.45, 11.97, 19.62, 27.28, 34.94, 42.60)
END = 44.0
REAR = 5.25
GARDEN_PROXY = "STR_GardenArcade"
FOUNDATION_Z = 56.0
# The original campus uses a deep buried support. Rear assembly raises these
# same foundation vertices by 65 m when it cuts the valley clearance.
STUDY_FOUNDATION_Z = FOUNDATION_Z - 65.0


def _order(face, u, width, spring, rise, depth):
    """Two archivolts and a cut voussoir course around a structural opening."""
    r = width / 2
    face.hood(u, width, spring, rise, 0.095, -depth, 0.12, segs=12)
    face.hood(u, width + 0.79, spring, rise + 0.395, 0.088, -0.05, 0.164, segs=12)
    rings = [
        _arch_profile_pts(u - r - t, u + r + t, spring, spring + rise + t, 11) for t in (0.092, 0.404)
    ]
    for j in range(22):

        def section(edge, t):
            a, b = edge[j], edge[j + 1]
            return tuple(x + (y - x) * t for x, y in zip(a, b))

        first, last = rings
        face.panel(
            [
                section(first, 0.019),
                section(first, 0.981),
                section(last, 0.981),
                section(last, 0.019),
            ],
            -0.042,
            0.094 + 0.013 * (j % 3),
            WALL,
        )
    crown = spring + rise
    face.panel(
        [
            (u - 0.105, crown - 0.10),
            (u + 0.105, crown - 0.10),
            (u + 0.18, crown + 0.57),
            (u - 0.18, crown + 0.57),
        ],
        -0.05,
        0.316,
    )
    face.box(u, 0.43, crown + 0.47, crown + 0.59, -0.05, 0.35)


def _arcades(b, front, *, detail=True, foundation=STUDY_FOUNDATION_Z):
    start = PIERS[0]
    # The roof of each gallery carries the level above. A recess behind
    # the doorway returns the daylight onto a second pair of arched lights.
    b.add_box(start, END, 0, REAR + 1.1, foundation, 64.0)
    b.add_box(start, END, REAR, REAR + 1.1, 64.0, 79.2, DARK)
    b.add_box(PIERS[-1], END, 0.0, REAR, 64.0, 79.2)
    back = Face(b, 0, REAR)
    for j, (a, c) in enumerate(zip(PIERS, PIERS[1:])):
        u = (a + c) / 2
        for floor, spring, head, top, width in (
            (64.0, 67.70, 70.65, 71.9, c - a - 2.13),
            (71.9, 74.97, 77.96, 79.2, c - a - 1.27),
        ):
            _add_arched_wall_y(b.bm, a, c, 0.0, 1.46, floor, top, u, width, spring, head, 12)
            if detail:
                _order(front, u, width, spring, head - spring, 1.52)
            b.add_box(a, c, 1.46, REAR, top - 0.58, top)
            if detail:
                back.light(u, 2.13, floor + 0.84, head - 1.21, rise=1.34, lights=3, trim=0.158)
                for sign in (-1, 1):
                    x = u + sign * (width / 2 + 0.19)
                    front.box(x, 0.32, floor, spring, -0.07, 0.121, WALL)
                    front.box(x, 0.42, floor, floor + 0.41, -1.59, 0.169)
                    front.box(x, 0.54, spring - 0.21, spring - 0.02, -1.58, 0.235)
                    front.box(x, 0.60, spring - 0.08, spring + 0.04, -1.63, 0.298)
                    # The rear jambs carry a second rib against the gallery ceiling.
                    back.box(x, 0.51, floor, top, -0.055, 0.38, WALL)
                    back.box(x, 0.64, spring - 0.2, spring, -0.055, 0.48)
                back.hood(u, width, spring, head - spring, 0.29, -0.06, 0.378, segs=10)

        if not detail:
            # Keep the continuous guard envelope across the upper gallery.
            b.add_box(a, c, -0.155, 0.42, 71.87, 72.92)
            continue
        # Balustrade turns at the piers. Stepped plinths and cut stone heads
        # match the repeating groups in the enhanced garden detail.
        for k in range(3):
            mid = a + (k + 0.5) * (c - a) / 3
            front.box(mid, 0.29, 71.87, 72.85, -0.37, 0.105, WALL)
            front.box(mid, 0.37, 72.78, 72.92, -0.42, 0.155)
        pitch = (c - a) / 18
        for k in range(18):
            x = a + k * pitch
            front.box(x, 0.126, 71.94, 72.53, -0.27, 0.025)
            front.hood(x + pitch / 2, pitch - 0.126, 72.34, 0.155, 0.079, -0.27, 0.025, segs=4)
        front.box(u, c - a, 72.48, 72.59, -0.37, 0.091)
        front.box(u, c - a, 71.87, 72.04, -0.42, 0.12)
        if j:
            front.box(a, 0.61, 63.9, 71.83, -0.25, 0.217, WALL)
            front.box(a, 0.44, 71.71, 77.98, -0.24, 0.313, WALL)
            front.box(a, 0.75, 67.52, 67.71, -0.21, 0.33)
            front.box(a, 0.71, 76.59, 76.83, -0.29, 0.444)
            for delta in (-0.17, 0.17):
                front.light(a + delta, 0.157, 76.86, 77.47, depth=0.328, trim=0.065)
            front.box(a, 0.60, 77.59, 77.73, -0.21, 0.41)
            front.light(a, 0.19, 72.44, 73.79, depth=0.31, trim=0.095)


def _upper_range(b, front, *, detail=True):
    left = PIERS[0]
    mid, length = (left + END) / 2, END - left
    b.add_box(left, END, 0.30, REAR + 1.1, 79.20, 89.68)
    # Keep the face and the vine stations fixed. Build the upper masonry
    # around each window to recess the actual glazing 0.258 m.
    centres = [
        -0.43,
        1.42,
        3.43,
        5.55,
        7.99,
        10.70,
        13.46,
        16.32,
        19.27,
        22.23,
        25.17,
        28.12,
        31.07,
        34.02,
        36.97,
        39.92,
        42.87,
    ]
    boundaries = [left, *((a + c) / 2 for a, c in zip(centres, centres[1:])), END]
    recessed = Face(b, 0, 0.30)
    for j, x in enumerate(centres):
        a, c = boundaries[j : j + 2]
        width = min(2.51, c - a - 0.36, 2 * (x - a) - 0.24, 2 * (c - x) - 0.24)
        rise = width / 2
        for sill, top, cap in ((79.32, 82.72, 83.37), (83.37, 87.12, 89.45)):
            spring = top - rise
            _add_arched_wall_y(b.bm, a, c, 0.0, 0.30, sill, cap, x, width, spring, top, 9)
            if detail:
                front.light(x, width, sill, top, rise=rise, blind=True, trim=0.112)
                if j % 2:
                    recessed.light(x, width, sill, top, rise=rise, lights=6, trim=0.12)
                    for k in range(-3, 4):
                        angle = math.pi * k / 8
                        u, h = rise * math.sin(angle), rise * math.cos(angle)
                        front.panel(
                            [
                                (x - 0.038, spring),
                                (x + 0.038, spring),
                                (x + u + 0.038, spring + h),
                                (x + u - 0.038, spring + h),
                            ],
                            -0.219,
                            -0.116,
                        )
                    for k in range(1, 5):
                        z = sill + (spring - sill) * k / 5
                        front.box(x, width, z - 0.017, z + 0.017, -0.259, -0.19, LEAD)
    for z, d, h in (
        (71.64, 0.29, 0.22),
        (79.14, 0.24, 0.18),
        (83.27, 0.26, 0.18),
        (88.29, 0.18, 0.15),
        (89.0, 0.43, 0.18),
        (89.18, 0.52, 0.12),
        (91.02, 0.56, 0.17),
    ):
        if detail or z == 91.02:
            front.box(mid, length, z, z + h, -1.1, d)
    pitch = length / 90
    if detail:
        for j in range(90):
            x = left + j * pitch
            front.box(x, 0.145, 88.34, 89.12, -0.12, 0.39)
            front.hood(x + pitch / 2, pitch - 0.145, 88.79, 0.196, 0.128, -0.10, 0.39, segs=5)
    b.add_box(left, END, -0.42, 1.25, 89.28, 91.04)
    for i in range(27):
        x = left + (i + 0.5) * length / 27
        front.box(x, 0.88, 91.12, 91.84, -0.66, 0.44)
        front.box(x, 1.0, 91.79, 91.97, -0.72, 0.52)
    # Bed the slate on a solid roof plate behind the merlons.
    b.add_box(left, END, 1.10, REAR + 1.1, 89.65, 90.42)
    b.loft(
        [
            (left, 1.1, 90.42),
            (END, 1.1, 90.42),
            (END, REAR + 1.1, 90.42),
            (left, REAR + 1.1, 90.42),
        ],
        [
            (left, 1.1, 91.11),
            (END, 1.1, 91.11),
            (END, REAR + 1.1, 93.49),
            (left, REAR + 1.1, 93.49),
        ],
        SLATE,
    )


def _drums(b, *, detail=True, foundation=STUDY_FOUNDATION_Z):
    for x, r in [(-4.89, 2.69), (43.04, 2.11)]:
        b.add_cylinder(x, 0.45, foundation, 93.0, r, segments=32)
        if detail:
            for z in (65.0, 72.0, 79.12, 83.26, 89.0):
                b.add_cylinder(x, 0.45, z, z + 0.22, r + 0.17, segments=32, mat=TRIM)
                b.add_cylinder(x, 0.45, z - 0.14, z, r, r + 0.137, segments=32, mat=DARK)
            corbels(b, x, 0.45, r, 89.9, int(5 * r), 0.61)
        # Keep the roof deck at the existing drum height. The louvres
        # and the raised outer lip are inferred from the upper course.
        b.add_cylinder(x, 0.45, 92.82, 93.03, r + 0.145, segments=40, mat=TRIM)
        b.add_cylinder(x, 0.45, 93.016, 93.045, r - 0.13, segments=40, mat=DARK)
        for face in radial(b, x, 0.45, r, 10):
            face.box(0, 0.67, 93.01, 93.551, -0.408, 0.071, WALL)
            face.box(0, 0.757, 93.52, 93.643, -0.47, 0.132)
        if detail:
            for face in radial(b, x, 0.45, r, 8):
                face.light(0, 0.486, 90.601, 91.97, trim=0.084)
                for k in range(5):
                    z = 90.72 + k * 0.184
                    face.box(0, 0.49, z, z + 0.071, 0.017, 0.074, LEAD)
                for z in (74.0, 80.0, 84.7):
                    face.light(0.0, 0.55, z, z + 1.8, lights=2, trim=0.085)


def _build(collection, name, *, detail, foundation):
    b = Block(name)
    b.mat_index(WALL)
    front = Face(b)
    _arcades(b, front, detail=detail, foundation=foundation)
    _upper_range(b, front, detail=detail)
    _drums(b, detail=detail, foundation=foundation)
    return b.place(collection, *high.ORIGIN, math.radians(high.ANGLE))


def build_garden_front(collection):
    """Build the promoted front shell with open arches and floor/guard heights."""
    return _build(collection, GARDEN_PROXY, detail=False, foundation=FOUNDATION_Z)


def build(collection):
    proxy = bpy.data.objects.get(GARDEN_PROXY)
    if proxy is not None:
        bpy.data.objects.remove(proxy, do_unlink=True)
    return _build(
        collection, "STUDY_Range_GardenArcade", detail=True, foundation=STUDY_FOUNDATION_Z
    )
