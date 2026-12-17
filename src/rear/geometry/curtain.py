"""Lower east curtain and exposed stepped wall of the winter hillside.

Crop coordinates below are local to enhanced-winter-lantern-high.png.
The folded plan is inferred from overlaps. The two flights terminate at
separate landings. Neither is assumed to continue to the lawn.
"""

import numpy as np

from ..mass import xy
from ..upper.common import (
    MAT_DARK,
    MAT_PAVING,
    MAT_RETAINING,
    MAT_TRIM,
    MAT_WALL,
    VIEW_ANGLE,
)
from ..upper.terrain import _steps
from ..approach.common import sd_pointed_arch_spandrel

GROUP = "Terrain"
BASE = 44
CORNER = (70.7, 188)
# Ordered along the top edge, including the individual drops at (562,893)
# and (619,906). The first stone keys into the angled corner at (550,885).
FRONT = [
    (53.2, 184, 74.7),
    (54.05, 183.72, 74.66),
    (54.4, 183.6, 74.13),
    (56.94, 182.65, 73.98),
    (57.32, 182.51, 73.53),
    (58.65, 182, 73.43),
    (61.25, 182, 73.29),
    (64.45, 183.55, 72.96),
    (67.38, 186.6, 72.15),
    (69.25, 187.15, 72.09),
]
# The near wall steps down in front of the higher diagonal return.
LOW = [
    (72.25, 187.8, 70.34),
    (75.74, 186.98, 70.12),
    (77.48, 187.04, 69.65),
    (78.45, 187.17, 69.55),
    (79.15, 187.29, 69.06),
    (83.65, 189.93, 68.66),
    (86.1, 191.8, 68.32),
    (88.6, 194, 67.18),
]
BACK = [
    (71.8, 189, 71.58),
    (76.52, 192.86, 71.23),
    (80.9, 195.5, 72.42),
    (84.3, 198, 72.76),
    (87.14, 200, 71.55),
    (91.38, 203, 72.24),
    (96.8, 206, 73.19),
    (94.85, 207.99, 73.64),
    (90.84, 209.43, 74.67),
]


def _wall(b, name, path, width, window=False):
    """A battered wall with mitred corners and separately capped stones."""
    path = np.array(path, float)
    lengths = np.linalg.norm(np.diff(path[:, :2], axis=0), axis=1)
    tangents = np.diff(path[:, :2], axis=0) / lengths[:, None]
    normals = np.column_stack((-tangents[:, 1], tangents[:, 0]))
    bisectors = normals[:-1] + normals[1:]
    mitres = bisectors / np.sum(bisectors * normals[:-1], axis=1, keepdims=True)
    mitres = np.vstack((normals[0], mitres, normals[-1]))
    r = width / 2
    for i, length in enumerate(lengths):
        key = f"Retaining_{name}{i}"

        def ring(a, c, z, outside=-r, inside=r, slope=True):
            verts = []
            for t, w in ((a, outside), (c, outside), (c, inside), (a, inside)):
                s, d, h = path[i] * (1 - t) + path[i + 1] * t
                off = (1 - t) * mitres[i] + t * mitres[i + 1]
                verts.append((*xy(*([s, d] + off * w)), z + h if slope else z))
            return verts

        # The near side is battered only at the foot. The interior skin
        # remains vertical, so the return can sit against the hillside.
        shoe = min(path[i, 2], path[i + 1, 2]) - 5.35
        if window and i == 5:
            # A single dark lancet is visible in the long stretch at (662,961).
            # The jambs leave a real reveal in the outer face, with a blind back.
            centre = 59.59
            a, c = [(centre + delta - path[i, 0]) / length for delta in (-0.29, 0.29)]
            b.loft(
                key + "Base",
                ring(0, 1, BASE, -r - 0.46, r, False),
                ring(0, 1, 69.82, slope=False),
                MAT_RETAINING,
                GROUP,
            )
            for label, start, end in (("L", 0, a), ("R", c, 1)):
                b.loft(
                    key + label,
                    ring(start, end, 69.82, slope=False),
                    ring(start, end, -0.16),
                    MAT_RETAINING,
                    GROUP,
                )
            b.loft(
                key + "Back",
                ring(a, c, 69.82, -r + 0.43, r, False),
                ring(a, c, -0.16, -r + 0.43),
                MAT_RETAINING,
                GROUP,
            )
            b.loft(
                key + "Inset",
                ring(a, c, 69.82, -r + 0.36, -r + 0.44, False),
                ring(a, c, 70.83, -r + 0.36, -r + 0.44, False),
                MAT_DARK,
                GROUP,
            )
            sd_pointed_arch_spandrel(
                b,
                key + "Arch",
                centre - 0.29,
                centre + 0.29,
                182 - r - 0.06,
                182 - r + 0.45,
                70.43,
                70.84,
                71.08,
                0.44,
                mat=MAT_TRIM,
                group=GROUP,
            )
            b.loft(
                key + "Head",
                ring(a, c, 71.08, -r, -r + 0.44, False),
                ring(a, c, -0.16, -r, -r + 0.44),
                MAT_RETAINING,
                GROUP,
            )
        else:
            b.loft_chain(
                key,
                [
                    ring(0, 1, BASE, -r - 0.54, r, False),
                    ring(0, 1, shoe, -r - 0.28, r, False),
                    ring(0, 1, -0.16),
                ],
                MAT_RETAINING,
                GROUP,
            )
        # Real coping joints stay aligned through the bends, with each
        # slab given a shallow bevel and a slight variation in its crown.
        n = max(1, round(length / 0.76))
        for j in range(n):
            a, c = (j + 0.008) / n, (j + 0.992) / n
            top = 0.035 * np.sin(5 * i + 2 * j)
            b.loft_chain(
                f"{key}_Cap{j}",
                [
                    ring(a, c, -0.22, -r - 0.073, r + 0.073),
                    ring(a, c, top - 0.055, -r - 0.073, r + 0.073),
                    ring(a + 0.04 / n, c - 0.04 / n, top, -r - 0.03, r + 0.03),
                ],
                MAT_TRIM,
                GROUP,
            )


def _round_turn(b):
    """The flared foot disappears into rock below the low parapet at (801,901)."""
    s, d = CORNER
    stages = [
        (BASE, 3.51),
        (62.67, 3.34),
        (67.8, 2.91),
        (71.59, 2.78),
        (71.93, 2.82),
        (72.25, 2.82),
    ]
    b.profile_tower(
        "Retaining_CurtainTurn",
        *xy(s, d),
        [(z, r, r) for z, r in stages],
        24,
        VIEW_ANGLE,
        mat=MAT_RETAINING,
        group=GROUP,
    )
    for i in range(12):

        def ring(start, end, inside, outside, z):
            return [
                (*xy(s + r * np.cos(angle), d + r * np.sin(angle)), z)
                for a, r in (
                    (start, outside),
                    (end, outside),
                    (end, inside),
                    (start, inside),
                )
                for angle in [(i + a) * np.pi / 6]
            ]

        key = f"Retaining_CurtainTurn{i}"
        b.loft(
            key + "Kerb",
            ring(0, 1, 1.98, 2.8, 72.19),
            ring(0, 1, 1.98, 2.8, 72.59),
            MAT_RETAINING,
            GROUP,
        )
        top = 73.13 + 0.11 * np.sin(i * 2)
        b.loft(
            key + "Merlon",
            ring(0.055, 0.80, 1.99, 2.8, 72.56),
            ring(0.085, 0.77, 1.99, 2.8, top - 0.14),
            MAT_WALL,
            GROUP,
        )
        b.loft_chain(
            key + "Cap",
            [
                ring(0.035, 0.82, 1.92, 2.89, top - 0.18),
                ring(0.035, 0.82, 1.92, 2.89, top - 0.04),
                ring(0.085, 0.77, 1.98, 2.82, top + 0.04),
            ],
            MAT_TRIM,
            GROUP,
        )


# The flight itself is a depth hypothesis. The profile is controlled by the
# exposed rake from (752,741) to (905,826). End landings lie behind rock.
TOP = np.array([70.9, 199.0, 82.0])
TOE = np.array([84.2, 204.4])
FLIGHT, SPANS, TREAD = _steps(TOP, TOE, [17, 17], 0.18, landing=3.2, end=3.2)


def _hillside_steps(b):
    line = TOE - TOP[:2]
    line /= np.linalg.norm(line)
    perp = np.array([-line[1], line[0]])

    def ring(a, c, lo, hi, z):
        return [
            (*xy(*(TOP[:2] + t * line + v * perp)), z)
            for t, v in ((a, lo), (c, lo), (c, hi), (a, hi))
        ]

    # Keep the continuous support distinct from the exposed treads.
    start, stop = SPANS[0][0], SPANS[-1][1]
    b.loft(
        "Retaining_RockToeSeat",
        ring(start, stop, -2.38, 2.38, BASE),
        ring(start, stop, -2.21, 2.21, 75.58),
        MAT_RETAINING,
        GROUP,
    )
    for i, (a, c, z) in enumerate(SPANS):
        b.loft(
            f"Retaining_RockToeStep{i}",
            ring(a, c, -1.63, 1.63, 75.52),
            ring(a, c, -1.63, 1.63, z),
            MAT_PAVING,
            GROUP,
        )
    # Pair two tread lengths to a coping, stopping at the three landings.
    for side in (-1, 1):
        lo, hi = sorted((side * 1.61, side * 2.21))
        for i, (a, c, z) in enumerate(SPANS):
            key = f"Retaining_RockToeCheek{side}_{i}"
            b.loft(
                key,
                ring(a, c, lo, hi, 75.53),
                ring(a, c, lo, hi, z + 0.73),
                MAT_RETAINING,
                GROUP,
            )
            if i in (0, 18, 36):
                n = 4
            elif i % 18 == 1:
                n = 1
            elif i % 2 == 0:
                n = 1
                c = SPANS[i + 1][1]
            else:
                continue
            for j, (left, right) in enumerate(
                zip(np.linspace(a, c, n + 1), np.linspace(a, c, n + 1)[1:])
            ):
                b.loft_chain(
                    key + f"_Cap{j}",
                    [
                        ring(left, right, lo - 0.07, hi + 0.07, z + 0.51),
                        ring(left, right, lo - 0.07, hi + 0.07, z + 0.88),
                        ring(
                            left + 0.03, right - 0.03, lo - 0.025, hi + 0.025, z + 0.93
                        ),
                    ],
                    MAT_TRIM,
                    GROUP,
                )


def build(b):
    _wall(b, "Curtain", FRONT, 1.48, window=True)
    _round_turn(b)
    _wall(b, "CurtainLow", LOW, 1.18)
    _wall(b, "CurtainBack", BACK, 1.20)
    _hillside_steps(b)
