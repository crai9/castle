"""Lantern stair and open apron. S and D in metres, rising away from A."""

import numpy as np
from ..mass import xy
from ..upper.common import MAT_DARK, MAT_PAVING, MAT_TRIM, MAT_ROCK, VIEW_ANGLE
try:
    from greybox import promoted_layout as pl
except ImportError:
    from src.greybox import promoted_layout as pl


EDGES, SIDES, HEIGHTS = pl.compute_castle_stair_flight()
UPPER_FLIGHT = np.column_stack(((EDGES[:-1] + EDGES[1:]) / 2, HEIGHTS))
RUNS = np.linalg.norm(np.diff(EDGES, axis=0), axis=1)
UPPER_TREAD = float(RUNS.min())
WIDTH = pl.CASTLE_STAIR_WIDTH


def grade(s, d, z):
    """Cut the actual stair into a wide bank. Leave both sides open."""
    nearest = np.full_like(s, np.inf)
    grade = np.zeros_like(s)
    for a, c, h in zip(EDGES, EDGES[1:], HEIGHTS):
        dx, dy = c - a
        t = np.clip(((s - a[0]) * dx + (d - a[1]) * dy) / (dx * dx + dy * dy), 0, 1)
        distance = np.hypot(s - a[0] - dx * t, d - a[1] - dy * t)
        use = distance < nearest
        nearest[use] = distance[use]
        grade[use] = h
    # Wider shallow slopes ahead of the landing. Blend a mild cross slope
    # with the flight so the full path remains legible from the rear.
    bank = np.clip((nearest - 2.55) / 7.8, 0, 1)
    blend = bank**2 * (3 - 2 * bank)
    return blend * z + (1 - blend) * (grade - 0.28 + bank * 0.68)


def build(b):
    for i, h in enumerate(HEIGHTS):
        a, c = EDGES[i : i + 2]
        left, right = SIDES[i : i + 2]

        def slab(label, t1, t2, width, lo, hi, mat):
            ps = [
                p + sign * width * ((1 - t) * left + t * right)
                for t, sign in ((t1, -1), (t1, 1), (t2, 1), (t2, -1))
                for p in [a + t * (c - a)]
            ]
            rings = [[(*xy(*p), z) for p in ps] for z in (lo, hi)]
            b.loft(f"TerraceSteps_{label}{i}", *rings, mat, "Terrain")

        slab("Bed", 0, 1, 1.7, 49, h - 0.125, MAT_PAVING)
        slab("Flag", 0, 1, 1.74, h - 0.14, h, MAT_PAVING)
        if i not in (0, 22, 44):
            slab("Nose", 0.84, 1.045, 1.75, h - 0.088, h + 0.002, MAT_TRIM)
        # Flared gravel shoulders bridge the stepped surface to the hill.
        for side in (-1, 1):

            def shoulder(t, offset, height):
                p = a + t * (c - a) + side * offset * ((1 - t) * left + t * right)
                return (*xy(*p), height)

            b.loft(
                f"TerraceSteps_Shoulder{i}_{side}",
                [
                    shoulder(t, r, h - 1.1)
                    for t, r in ((0, 1.69), (1, 1.69), (1, 3.45), (0, 3.45))
                ],
                [
                    shoulder(t, r, h - drop)
                    for t, r, drop in (
                        (0, 1.69, 0.014),
                        (1, 1.69, 0.15),
                        (1, 3.45, 0.33),
                        (0, 3.45, 0.19),
                    )
                ],
                MAT_ROCK,
                "Terrain",
            )
    # Sparse posts follow the outer bend, away from the usable tread.
    for i, sign in ((2, -1), (13, -1), (28, -1), (40, -1), (18, 1), (36, 1)):
        p = UPPER_FLIGHT[i, :2] + sign * SIDES[i] * 2.64
        z = HEIGHTS[i]
        b.profile_tower(
            f"Retaining_PathPost{i}",
            *xy(*p),
            [
                (z - 1.25, 0.17, 0.17),
                (z + 0.33, 0.17, 0.17),
                (z + 0.51, 0.079, 0.079),
                (z + 2.42, 0.063, 0.063),
                (z + 2.53, 0.18, 0.18),
                (z + 2.87, 0.16, 0.16),
                (z + 3.09, 0.025, 0.025),
            ],
            8,
            VIEW_ANGLE,
            mat=MAT_DARK,
            group="Terrain",
        )
        b.profile_tower(
            f"Retaining_Lamp{i}",
            *xy(*p),
            [(z + 2.55, 0.19, 0.19), (z + 2.8, 0.19, 0.19)],
            8,
            VIEW_ANGLE,
            mat=MAT_TRIM,
            group="Terrain",
        )
