"""Details at the break between the lantern stair and east abutment."""

from math import cos, sin, pi
import numpy as np

from ..mass import xy
from ..upper.common import MAT_DARK, MAT_RETAINING, MAT_TRIM, MAT_WALL
from ..approach.common import sd_box, sd_pointed_arch_spandrel

GROUP = "Terrain"


def _scroll(b):
    """Two curved stone bands at crop (338,620). The back is inferred."""

    def band(name, path, radius):
        rings = []
        for p, t, r in zip(
            path, np.gradient(path, axis=0), np.broadcast_to(radius, len(path))
        ):
            normal = np.cross(t, [0, 1, 0])
            normal /= np.linalg.norm(normal)
            side = np.cross(t, normal)
            side /= np.linalg.norm(side)
            ring = []
            for a, c in (
                (1, 0.63),
                (0.76, 1),
                (-0.76, 1),
                (-1, 0.63),
                (-1, -0.63),
                (-0.76, -1),
                (0.76, -1),
                (1, -0.63),
            ):
                x, d, z = p + r * (normal * a + side * c)
                ring.append((*xy(x, d), z))
            rings.append(ring)
        b.loft_chain("Retaining_Scroll" + name, rings, MAT_TRIM, GROUP)

    band(
        "Bowl",
        np.array(
            [
                (45 + 1.09 * cos(t), 211.3 + 0.38 * cos(t), 91.35 + 1.44 * sin(t))
                for t in np.linspace(2.47, 2 * pi + 0.88, 32)
            ]
        ),
        0.36,
    )
    band(
        "Twist",
        np.array(
            [
                (45 + 1.31 * cos(t), 211.18 + 0.88 * sin(t), 90.81 + 1.61 * t / pi)
                for t in np.linspace(-0.57 * pi, 0.95 * pi, 32)
            ]
        ),
        0.34,
    )
    for i, sign in enumerate((-1, 1)):
        band(
            f"Tip{i}",
            np.array(
                [
                    (
                        45 + sign * (0.77 + 0.36 * t * t),
                        211.3 + sign * 0.28,
                        92.29 + 0.95 * t,
                    )
                    for t in np.linspace(0, 1, 8)
                ]
            ),
            np.linspace(0.21, 0.055, 8),
        )


def build(b):
    def wall(name, a, c, p, q, z, h, mat=MAT_RETAINING):
        sd_box(b, "Retaining_" + name, a, c, p, q, z, h, mat, GROUP)

    # Narrow bay and stepping parapets under the scroll. The reference
    # shows an arched recess, without evidence of a route through the wall.
    wall("ScrollSeat", 43.45, 46.6, 210.37, 213.37, 57, 89.22)
    wall("ScrollPlinth", 43.31, 46.76, 210.23, 213.5, 89.08, 89.63, MAT_TRIM)
    # A broad saddle catches the heel and the lower arc of the bowl.
    wall("ScrollBed", 43.74, 46.26, 210.07, 212.41, 89.59, 89.79, MAT_TRIM)
    wall("ScrollSaddle", 44.17, 45.83, 210.10, 212.10, 89.76, 89.97, MAT_TRIM)
    wall("ScrollNiche", 44.19, 45.89, 210.26, 210.5, 80.3, 87.34, MAT_DARK)
    sd_pointed_arch_spandrel(
        b,
        "Retaining_ScrollArch",
        43.41,
        46.65,
        209.97,
        210.52,
        85.99,
        87.29,
        88.1,
        1.7,
        group=GROUP,
    )
    for i, x in enumerate((43.8, 46.26)):
        wall(f"ScrollPost{i}", x - 0.39, x + 0.39, 209.95, 210.49, 72, 86.01)
    _scroll(b)
    for i, (a, c, d, h) in enumerate(
        (
            (40.2, 41.78, 207.45, 83.92),
            (41.7, 43.9, 206.95, 85.35),
            (43.82, 50.8, 206.6, 87.26),
            (50.6, 52.98, 207.3, 88.04),
        )
    ):
        wall(f"Break{i}", a, c, d, d + 3.55, 55, h)
        wall(
            f"BreakLip{i}",
            a - 0.11,
            c + 0.09,
            d - 0.16,
            d + 3.66,
            h - 0.18,
            h + 0.13,
            MAT_TRIM,
        )
        count = round((c - a) / 1.12)
        for j in range(count):
            x = a + (j + 0.5) * (c - a) / count
            wall(
                f"BreakCap{i}_{j}",
                x - 0.42,
                x + 0.42,
                d - 0.11,
                d + 0.83,
                h,
                h + 0.52,
                MAT_WALL,
            )
            wall(
                f"BreakFlag{i}_{j}",
                x - 0.48,
                x + 0.48,
                d - 0.19,
                d + 0.91,
                h + 0.49,
                h + 0.67,
                MAT_TRIM,
            )
    # Slender stops, lamp niches and strings break up the tall cheeks.
    for i, (x, y, h) in enumerate(
        (
            (40.7, 206.93, 82.9),
            (43.84, 205.94, 85.98),
            (49.5, 206.1, 87.55),
            (52.42, 206.65, 88.32),
        )
    ):
        wall(f"Stop{i}", x - 0.55, x + 0.55, y, y + 2.05, 56, h)
        for j, z in enumerate((h - 6.95, h - 3.44, h - 0.23)):
            wall(
                f"Stop{i}Course{j}",
                x - 0.64,
                x + 0.64,
                y - 0.12,
                y + 1.99,
                z,
                z + 0.32,
                MAT_TRIM,
            )
        wall(
            f"Stop{i}Slit",
            x - 0.15,
            x + 0.15,
            y - 0.06,
            y + 0.06,
            h - 2.81,
            h - 1.75,
            MAT_DARK,
        )
        wall(f"Stop{i}Sill", x - 0.28, x + 0.28, y - 0.21, y + 0.06, h - 2.94, h - 2.80, MAT_TRIM)
        wall(f"Stop{i}Head", x - 0.28, x + 0.28, y - 0.21, y + 0.06, h - 1.76, h - 1.62, MAT_TRIM)
        for sgn, tg in ((-1, "L"), (1, "R")):
            sx = x + sgn * 0.205
            wall(f"Stop{i}Jamb{tg}", sx - 0.06, sx + 0.06, y - 0.20, y + 0.06, h - 2.81, h - 1.75, MAT_TRIM)
