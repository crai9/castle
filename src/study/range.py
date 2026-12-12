"""Only the visible garden backdrop in the upper left of above.png.

Plate picks (native px): corbels y=92..125, heads y=157/300, sills 280/410,
lower arch crests 455/690. The plate gives no depth beyond the connecting wing.
A short pierced elevation and end drums test that silhouette, without a rear plan.
"""

import math
from greybox.terrain_and_ascent import _add_arched_wall_y
from study.masonry import Block, Face, TRIM, DARK, radial, corbels


def build(collection):
    b = Block("STUDY_Range_GardenArcade")
    front = Face(b)
    length = 44.0
    b.mat_index("MAT_Greybox_Stone_Warm")
    # Continuous foot to below the valley surface. Recessed masonry behind the arcades.
    b.add_box(0, length, 0, 4.6, -9.0, 64.0)
    b.add_box(0, length, 3.0, 4.6, 64.0, 89.6, DARK)
    # The narrow strip between the parapet merlons reads as slate.
    b.loft(
        [(0, 1.1, 90.42), (length, 1.1, 90.42), (length, 4.55, 90.42), (0, 4.55, 90.42)],
        [(0, 1.1, 91.11), (length, 1.1, 91.11), (length, 4.55, 93.49), (0, 4.55, 93.49)],
        "MAT_Greybox_Roof_Slate",
    )
    for j in range(6):
        start = j * length / 6
        mid = start + length / 12
        for floor, spring, head, top in ((64.0, 67.4, 70.4, 71.9), (71.9, 75.0, 78.0, 79.2)):
            _add_arched_wall_y(
                b.bm, start, start + length / 6, 0.0, 1.65, floor, top, mid, 6.0, spring, head, 10
            )
            front.hood(mid, 6.0, spring, 3.0, 0.29, -0.14, 0.21, segs=10)
            for sign in (-1, 1):
                front.box(mid + sign * 3.33, 0.80, spring - 0.21, spring + 0.03, -0.18, 0.28)
        for i in range(13):
            front.box(mid + (i - 6) * 0.465, 0.155, 71.83, 72.59, -0.33, 0.015)
    front.box(22, length, 72.56, 72.72, -0.39, 0.095)
    b.add_box(0, length, 0, 3.2, 79.2, 89.68)
    for z, d, h in [
        (71.7, 0.25, 0.23),
        (79.15, 0.24, 0.18),
        (83.27, 0.26, 0.18),
        (88.29, 0.18, 0.15),
        (89.0, 0.43, 0.18),
        (89.18, 0.52, 0.12),
        (91.02, 0.56, 0.17),
    ]:
        front.box(22, length, z, z + h, -1.1, d)
    for j in range(15):
        x = 1.58 + 2.91 * j
        for bottom, top in ((79.32, 82.72), (83.45, 87.12)):
            front.light(x, 2.37, bottom, top, rise=1.19, lights=5, blind=bool(j % 2), trim=0.134)
            if j % 2 == 0:
                # Radial bars between the level transom and rounded head.
                for i in range(-2, 3):
                    a = math.pi * i / 6
                    u, h = 1.16 * math.sin(a), 1.16 * math.cos(a)
                    spring = top - 1.19
                    front.panel(
                        [
                            (x - 0.046, spring),
                            (x + 0.046, spring),
                            (x + u + 0.046, spring + h),
                            (x + u - 0.046, spring + h),
                        ],
                        0.075,
                        0.185,
                    )
    for j in range(77):
        front.box((j + 0.5) * length / 77, 0.24, 88.34, 89.12, -0.12, 0.39)
    b.add_box(0, length, -0.42, 1.25, 89.28, 91.04)
    for i in range(27):
        x = (i + 0.5) * length / 27
        front.box(x, 0.88, 91.12, 91.97, -0.66, 0.44)
        front.box(x, 1.0, 91.92, 92.06, -0.72, 0.52)
    for x, r in [(-3.48, 4.1), (43.04, 2.11)]:
        b.add_cylinder(x, 0.45, -9.0, 93.0, r, segments=32)
        for z in (65.0, 72.0, 79.12, 83.26, 89.0):
            b.add_cylinder(x, 0.45, z, z + 0.22, r + 0.17, segments=32, mat=TRIM)
        corbels(b, x, 0.45, r, 89.9, int(5 * r), 0.61)
        for face in radial(b, x, 0.45, r, int(r * 3.2)):
            for z in (74.0, 80.0, 84.7):
                face.light(0.0, 0.55, z, z + 1.8, trim=0.085)
    # XY datum along the aerial camera's horizontal right vector. This depth
    # clears STR_NWConnectingWing and gives ~33 px/m at the second window tier.
    b.place(collection, -17.25, 106.73, math.radians(-56.188))
