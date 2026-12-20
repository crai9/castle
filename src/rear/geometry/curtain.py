"""Lower east curtain, exposed stepped wall and east descent with resolved end platforms.

Crop coordinates below are local to enhanced-winter-lantern-high.png.
The folded plan and end landings are inferred from overlaps and slope geometry.
The east flight terminates deliberately at an upper closed postern platform (Z=82.0)
and a walled lower bastion platform (Z=75.88), with no unverified link to L3.
"""

import numpy as np

from ..mass import xy
from ..upper.common import (
    MAT_PAVING,
    MAT_RETAINING,
    MAT_TRIM,
    MAT_WALL,
    VIEW_ANGLE,
)
from ..upper.terrain import _steps
from ..approach.common import sd_box, sd_pointed_arch_spandrel

GROUP = "Terrain"
BASE = 44
CORNER = (70.7, 188)
# Ordered along the top edge, matching E east_crest[0..2] ((550,885),(666,914),(757,920)).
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
# Near wall steps down in front of the higher diagonal return, ending with a
# supported inward return into the eastern rock slope (no freestanding blade).
LOW = [
    (72.25, 187.8, 70.34),
    (75.74, 186.98, 70.12),
    (77.48, 187.04, 69.65),
    (78.45, 187.17, 69.55),
    (79.15, 187.29, 69.06),
    (83.65, 189.93, 68.66),
    (86.1, 191.8, 68.32),
    (88.6, 194.0, 67.18),
    (89.2, 198.2, 67.60),
]
# Higher east return parapet, refined to match E east_crest[4..5] ((864,927),(944,879))
# and wrap cleanly around the east stair foot platform into the eastern cliff shoulder.
BACK = [
    (71.8, 189.0, 71.58),
    (76.60, 192.80, 70.82),  # east_crest[4] E=(864, 927)
    (80.90, 195.50, 72.42),
    (84.20, 198.00, 73.32),  # east_crest[5] E=(944, 879)
    (87.14, 200.00, 72.10),
    (91.38, 203.00, 72.55),
    (95.40, 205.80, 73.50),
    (93.80, 208.10, 74.20),
    (89.20, 209.50, 75.20),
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
            # Narrow recessed stone-backed lancet at (662,961) — real jamb reveal
            # backed by masonry shadow without a flat black cutout.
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


def _curtain_shelves(b):
    """Paved rampart walk behind FRONT and terrace shelves behind LOW & BACK."""
    # Rampart walk behind FRONT connecting CurtainTurn back toward the great bend.
    front_walk = [
        (54.2, 184.4, 73.05),
        (58.65, 182.8, 72.35),
        (61.25, 182.8, 72.20),
        (64.45, 184.3, 72.10),
        (67.38, 187.3, 72.05),
        (69.40, 187.9, 72.05),
    ]
    for i, ((s0, d0, z0), (s1, d1, z1)) in enumerate(zip(front_walk, front_walk[1:])):
        quad = [
            (s0, d0, z0),
            (s1, d1, z1),
            (s1, d1 + 1.85, z1),
            (s0, d0 + 1.85, z0),
        ]
        b.loft(
            f"Retaining_CurtainWalk{i}",
            [(*xy(s, d), BASE) for s, d, _ in quad],
            [(*xy(s, d), z) for s, d, z in quad],
            MAT_PAVING,
            GROUP,
        )
        # Rear dressed drain curb separating rampart walk from uphill rock slope
        curb = [
            (s0, d0 + 1.65, z0 + 0.14),
            (s1, d1 + 1.65, z1 + 0.14),
            (s1, d1 + 1.90, z1 + 0.14),
            (s0, d0 + 1.90, z0 + 0.14),
        ]
        b.loft(
            f"Retaining_CurtainWalkCurb{i}",
            [(*xy(s, d), min(z0, z1) - 0.15) for s, d, _ in curb],
            [(*xy(s, d), z) for s, d, z in curb],
            MAT_TRIM,
            GROUP,
        )
    # Closed west termination return at S=54.2 against the east cheek of the great bend
    sd_box(b, "Retaining_CurtainWalkStop", 53.75, 54.45, 184.2, 186.5, BASE, 74.20, MAT_RETAINING, GROUP)
    sd_box(b, "Retaining_CurtainWalkStopCap", 53.68, 54.52, 184.1, 186.6, 74.16, 74.38, MAT_TRIM, GROUP)

    # Retaining shelf behind LOW (stops LOW reading as a freestanding blade)
    low_shelf = [
        (72.6, 188.4, 69.25),
        (76.0, 187.6, 69.00),
        (79.2, 187.9, 68.00),
        (83.6, 190.5, 67.60),
        (88.2, 194.4, 66.40),
    ]
    for i, ((s0, d0, z0), (s1, d1, z1)) in enumerate(zip(low_shelf, low_shelf[1:])):
        quad = [
            (s0, d0, z0),
            (s1, d1, z1),
            (s1 - 0.4, d1 + 2.4, z1 + 0.25),
            (s0 - 0.4, d0 + 2.4, z0 + 0.25),
        ]
        b.loft(
            f"Retaining_CurtainLowShelf{i}",
            [(*xy(s, d), BASE) for s, d, _ in quad],
            [(*xy(s, d), z) for s, d, z in quad],
            MAT_PAVING,
            GROUP,
        )
    # Corner pier buttressing the east turn of LOW into the hillside
    sd_box(b, "Retaining_CurtainLowCorner", 88.0, 89.2, 193.2, 194.6, BASE, 67.35, MAT_RETAINING, GROUP)
    sd_box(b, "Retaining_CurtainLowCornerCap", 87.9, 89.3, 193.1, 194.7, 67.30, 67.54, MAT_TRIM, GROUP)

    # Retaining terrace bench behind BACK[0..7] tying cleanly to EastFootDeck & cliff
    back_shelf = [
        (72.4, 189.6, 70.55),
        (76.8, 193.4, 69.95),
        (81.0, 196.1, 71.25),
        (84.2, 198.6, 72.10),
        (87.2, 200.6, 71.25),
        (91.2, 203.4, 71.75),
        (94.6, 205.8, 72.65),
    ]
    for i, ((s0, d0, z0), (s1, d1, z1)) in enumerate(zip(back_shelf, back_shelf[1:])):
        quad = [
            (s0, d0, z0),
            (s1, d1, z1),
            (s1 - 1.2, d1 + 2.8, z1 + 0.35),
            (s0 - 1.2, d0 + 2.8, z0 + 0.35),
        ]
        b.loft(
            f"Retaining_CurtainBackBench{i}",
            [(*xy(s, d), BASE) for s, d, _ in quad],
            [(*xy(s, d), z) for s, d, z in quad],
            MAT_PAVING,
            GROUP,
        )
    # Pocket fill closing the outer bastion turn between EastFootGuardEnd and BACK[6..8]
    pocket = [
        (89.5, 204.2),
        (94.8, 205.8),
        (93.4, 207.8),
        (89.0, 209.0),
    ]
    b.loft(
        "Retaining_CurtainBackPocket",
        [(*xy(s, d), BASE) for s, d in pocket],
        [(*xy(s, d), 72.90) for s, d in pocket],
        MAT_PAVING,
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
    # Recessed paved deck inside the round bastion kerb
    b.profile_tower(
        "Retaining_CurtainTurnDeck",
        *xy(s, d),
        [(71.95, 2.02, 2.02), (72.18, 2.02, 2.02)],
        24,
        VIEW_ANGLE,
        mat=MAT_PAVING,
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
# exposed rake from (752,741) to (905,826). Both ends terminate at resolved platforms.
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
        ring(start, stop, -2.40, 2.40, BASE),
        ring(start, stop, -2.23, 2.23, 75.58),
        MAT_RETAINING,
        GROUP,
    )
    for i, (a, c, z) in enumerate(SPANS):
        b.loft(
            f"Retaining_RockToeStep{i}",
            ring(a, c, -1.65, 1.65, 75.52),
            ring(a, c, -1.65, 1.65, z),
            MAT_PAVING,
            GROUP,
        )
    # Pair two tread lengths to a coping, leaving the uphill (+1) side of the top
    # landing open to the upper platform and the end of the foot landing open to the
    # lower bastion terrace.
    for side in (-1, 1):
        lo, hi = sorted((side * 1.63, side * 2.23))
        for i, (a, c, z) in enumerate(SPANS):
            # Keep the uphill side of the top landing open to the upper postern deck
            if side == 1 and i == 0:
                continue
            key = f"Retaining_RockToeCheek{side}_{i}"
            b.loft(
                key,
                ring(a, c, lo, hi, 75.53),
                ring(a, c, lo, hi, z + 0.78),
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
                        ring(left, right, lo - 0.06, hi + 0.06, z + 0.56),
                        ring(left, right, lo - 0.06, hi + 0.06, z + 0.90),
                        ring(
                            left + 0.03, right - 0.03, lo - 0.02, hi + 0.02, z + 0.95
                        ),
                    ],
                    MAT_TRIM,
                    GROUP,
                )

    # T5 Upper Landing Platform (Z=82.00): split strictly around RockToeStep0
    # (u in [start, 0], v in [-1.65, 1.65]) so zero coplanar faces overlap at Z=82.00.
    z_top = float(SPANS[0][2])
    b.loft(
        "Retaining_EastHeadDeckW",
        ring(start - 1.35, start - 0.002, -2.23, 4.75, BASE),
        ring(start - 1.35, start - 0.002, -2.23, 4.75, z_top),
        MAT_PAVING,
        GROUP,
    )
    b.loft(
        "Retaining_EastHeadDeckN",
        ring(start - 0.002, 0.0, 1.652, 4.75, BASE),
        ring(start - 0.002, 0.0, 1.652, 4.75, z_top),
        MAT_PAVING,
        GROUP,
    )
    # Non-overlapping guard parapets & caps with crisp 5 mm corner joints (no coplanar Z-fighting)
    b.loft(
        "Retaining_EastHeadGuardW",
        ring(start - 1.35, start - 0.75, -2.23, 4.75, z_top - 0.10),
        ring(start - 1.35, start - 0.75, -2.23, 4.75, z_top + 0.90),
        MAT_RETAINING,
        GROUP,
    )
    b.loft(
        "Retaining_EastHeadGuardWCap",
        ring(start - 1.42, start - 0.68, -2.30, 4.82, z_top + 0.90),
        ring(start - 1.42, start - 0.68, -2.30, 4.82, z_top + 1.06),
        MAT_TRIM,
        GROUP,
    )
    # Downhill edge guard trimmed strictly between GuardW (start - 0.75) and Cheek-1_0 (start)
    b.loft(
        "Retaining_EastHeadGuardS",
        ring(start - 0.748, start - 0.002, -2.23, -1.63, z_top - 0.10),
        ring(start - 0.748, start - 0.002, -2.23, -1.63, z_top + 0.90),
        MAT_RETAINING,
        GROUP,
    )
    b.loft(
        "Retaining_EastHeadGuardSCap",
        ring(start - 0.675, start - 0.005, -2.30, -1.56, z_top + 0.90),
        ring(start - 0.675, start - 0.005, -2.30, -1.56, z_top + 1.06),
        MAT_TRIM,
        GROUP,
    )
    # East wing guard closing the uphill side strictly outside Cheek1_1 (v >= 1.65, u <= -0.005)
    b.loft(
        "Retaining_EastHeadGuardE",
        ring(-0.62, -0.002, 1.652, 4.75, z_top - 0.10),
        ring(-0.62, -0.002, 1.652, 4.75, z_top + 0.90),
        MAT_RETAINING,
        GROUP,
    )
    b.loft(
        "Retaining_EastHeadGuardECap",
        ring(-0.68, -0.005, 1.655, 4.82, z_top + 0.90),
        ring(-0.68, -0.005, 1.655, 4.82, z_top + 1.06),
        MAT_TRIM,
        GROUP,
    )
    # Closed masonry postern gate set against LowerPlinth (D=202.6, S=67.6..69.6)
    sd_box(b, "Retaining_EastPosternBack", 67.35, 69.85, 202.15, 202.80, z_top, z_top + 3.15, MAT_RETAINING, GROUP)
    sd_box(b, "Retaining_EastPosternThresh", 67.65, 69.55, 201.65, 202.25, z_top - 0.04, z_top + 0.10, MAT_TRIM, GROUP)
    for j, sx in enumerate((67.62, 69.58)):
        sd_box(b, f"Retaining_EastPosternJamb{j}", sx - 0.24, sx + 0.24, 201.72, 202.25, z_top + 0.06, z_top + 2.18, MAT_TRIM, GROUP)
    sd_pointed_arch_spandrel(
        b,
        "Retaining_EastPosternArch",
        67.38,
        69.82,
        201.72,
        202.25,
        z_top + 2.16,
        z_top + 2.75,
        z_top + 3.10,
        1.52,
        mat=MAT_TRIM,
        group=GROUP,
    )
    sd_box(b, "Retaining_EastPosternHood", 67.25, 69.95, 201.60, 202.35, z_top + 3.06, z_top + 3.28, MAT_TRIM, GROUP)

    # T5 Lower Bastion Platform (Z=75.88): strictly disjoint from RockToeStep36
    # (u >= stop + 0.002) and non-overlapping corner caps (zero Z-fighting).
    z_bot = float(SPANS[-1][2])
    u_end = stop + 3.10
    b.loft(
        "Retaining_EastFootDeck",
        ring(stop + 0.002, u_end, -2.23, 2.23, BASE),
        ring(stop + 0.002, u_end, -2.23, 2.23, z_bot),
        MAT_PAVING,
        GROUP,
    )
    # End parapet owns both outer corners; SideL/SideR stop cleanly against End's inner face
    b.loft(
        "Retaining_EastFootGuardEnd",
        ring(u_end - 0.62, u_end, -2.23, 2.23, z_bot - 0.10),
        ring(u_end - 0.62, u_end, -2.23, 2.23, z_bot + 0.90),
        MAT_RETAINING,
        GROUP,
    )
    b.loft(
        "Retaining_EastFootGuardEndCap",
        ring(u_end - 0.68, u_end + 0.06, -2.30, 2.30, z_bot + 0.90),
        ring(u_end - 0.68, u_end + 0.06, -2.30, 2.30, z_bot + 1.06),
        MAT_TRIM,
        GROUP,
    )
    for tag, v0, v1 in (
        ("SideL", -2.23, -1.63),
        ("SideR", 1.63, 2.23),
    ):
        b.loft(
            f"Retaining_EastFootGuard{tag}",
            ring(stop + 0.002, u_end - 0.622, v0, v1, z_bot - 0.10),
            ring(stop + 0.002, u_end - 0.622, v0, v1, z_bot + 0.90),
            MAT_RETAINING,
            GROUP,
        )
        b.loft(
            f"Retaining_EastFootGuard{tag}Cap",
            ring(stop + 0.005, u_end - 0.685, v0 - 0.06, v1 + 0.06, z_bot + 0.90),
            ring(stop + 0.005, u_end - 0.685, v0 - 0.06, v1 + 0.06, z_bot + 1.06),
            MAT_TRIM,
            GROUP,
        )


def build(b):
    _wall(b, "Curtain", FRONT, 1.48, window=True)
    _round_turn(b)
    _wall(b, "CurtainLow", LOW, 1.18)
    _wall(b, "CurtainBack", BACK, 1.20)
    _curtain_shelves(b)
    _hillside_steps(b)
