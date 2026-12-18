"""Independent stone crossing in the meadow, in A's horizontal metre frame.

The diagonal rake, slender level run and three broken flights are visible.
Depth, construction and the number of openings are inferred. The lantern
stair already has its own 3.2 m foot landing in steps.py.
"""

import numpy as np

from ..mass import xy
from ..upper.common import MAT_PAVING, MAT_RETAINING, MAT_TRIM, MAT_WALL

GROUP = "LowerDescent"
DECK = 48.90
DEPTH = 172.5
CENTRE = 96.5
HALF_SPAN = 7.0
SPRING = 44.15
RISE = 3.35
FOOT = np.array([60.4, 152.0])
BEND = np.array([84.0, DEPTH])
END = np.array([110.0, DEPTH])
RUN = np.linalg.norm(BEND - FOOT)
UP = (BEND - FOOT) / RUN
LEFT = np.array([-UP[1], UP[0]])
# Intersection of the two parallel offsets at the level turn.
MITRE = np.array([-UP[1] / (1 + UP[0]), 1.0])
BOTTOM = 46.50
GRADE = (DECK - BOTTOM) / (RUN - 2.0)


def _ramp(t):
    return [*(FOOT + t * UP), min(DECK, BOTTOM + GRADE * t)]


LOWER_FLIGHT = np.array([_ramp(t) for t in np.linspace(RUN, 0.12, 133)])
BRIDGE = np.linspace([*BEND, DECK], [109.88, DEPTH, DECK], 109)
WALK = np.vstack((LOWER_FLIGHT[::-1], BRIDGE[1:]))

# Distinct turf-side steps. Landings at each end open directly onto bank.
HILL_HEAD = np.array([110.2, 192.0])
DOWN = np.array([0.138, -0.99043])
DOWN /= np.linalg.norm(DOWN)
SIDE = np.array([-DOWN[1], DOWN[0]])
TREAD = 0.48
RISER = 0.184


def _hill_profile():
    a, h = 0.0, DECK + 25 * RISER
    yield a, 1.9, h
    a = 1.9
    for count, landing in ((8, 1.95), (9, 2.05), (8, 3.3)):
        for _ in range(count):
            h -= RISER
            yield a, a + TREAD, h
            a += TREAD
        yield a, a + landing, h
        a += landing


HILL_PROFILE = tuple(_hill_profile())
HILLSIDE = np.array(
    [[*(HILL_HEAD + DOWN * (a + c) / 2), h] for a, c, h in HILL_PROFILE]
)


def _vault(b):
    """Circular segment on rock-founded skewbacks, one radius for both faces."""
    radius = (HALF_SPAN**2 + RISE**2) / (2 * RISE)
    centre_z = SPRING + RISE - radius
    theta = np.arcsin(HALF_SPAN / radius)
    ring = 0.73
    edge = DEPTH - 2.20
    back = DEPTH + 2.20
    top = DECK - 0.36

    def point(angle, offset=0):
        return np.array(
            [
                CENTRE + (radius + offset) * np.sin(angle),
                centre_z + (radius + offset) * np.cos(angle),
            ]
        )

    def prism(name, prof, mat, front=edge, rear=back):
        b.loft(
            "LowerRetaining_" + name,
            *[[(*xy(s, d), z) for s, z in prof] for d in (front, rear)],
            mat,
            GROUP,
        )

    # Proud archivolts have narrow, recessed mortar joints. Continuous
    # voussoirs through the barrel avoid an applied ring over a dark void.
    angles = np.linspace(-theta, theta, 32)
    for i, (a, c) in enumerate(zip(angles, angles[1:])):
        p, q = point(a, ring), point(c, ring)
        prism(f"Fill{i}", [p, q, (q[0], top), (p[0], top)], MAT_RETAINING)
        proud = 0.17 if i == 15 else 0.09

        # A narrow chamfer on the outer arrises leaves the full joint in
        # contact through the thickness of the arch.
        def face(d, inset):
            profile = (
                point(a + inset / radius, inset),
                point(c - inset / radius, inset),
                point(c - inset / radius, ring - inset),
                point(a + inset / radius, ring - inset),
            )
            return [(*xy(s, d), z) for s, z in profile]

        b.loft_chain(
            f"LowerRetaining_Voussoir{i}",
            [
                face(edge - proud, 0.019),
                face(edge - proud + 0.024, 0),
                face(back + proud - 0.024, 0),
                face(back + proud, 0.019),
            ],
            MAT_TRIM if i % 5 != 1 else MAT_WALL,
            GROUP,
        )

    for sign in (-1, 1):
        s, z = point(sign * theta)
        x, h = point(sign * theta, ring)
        outside = s + sign * 3.5
        prism(
            f"Skewback{sign}",
            [(s, z), (x, h), (x, top), (outside, top), (outside, z)],
            MAT_RETAINING,
        )
        prism(
            f"Pier{sign}",
            [(s, 39.75), (s, z - 0.3), (outside, z - 0.3), (outside, 43.3)],
            MAT_RETAINING,
        )
        prism(
            f"Impost{sign}",
            [
                (s, z - 0.3),
                (s - sign * 0.11, z - 0.19),
                (s - sign * 0.11, z),
                (outside, z),
                (outside, z - 0.3),
            ],
            MAT_TRIM,
            edge - 0.10,
            back + 0.10,
        )
        # Short splayed wings retain the cheeks of the gully. The tops
        # descend into the bank rather than returning to another staircase.
        for side in (-1, 1):
            root = np.array([s + 1.55 * sign, DEPTH + side * 2.20])
            tip = root + [sign * 1.87, side * 2.54]
            pts = (root, tip, tip + [sign * 0.67, 0], root + [sign * 0.67, 0])

            def lip(heights):
                return [(*xy(*p), z) for p, z in zip(pts, heights)]

            levels = np.array([47.75, 45.7, 45.7, 47.75])
            key = f"LowerRetaining_Wing{sign}_{side}"
            b.loft(
                key, lip([43.55, 44.8, 44.8, 43.55]), lip(levels), MAT_RETAINING, GROUP
            )
            b.loft(key + "Cap", lip(levels), lip(levels + 0.20), MAT_TRIM, GROUP)


def _strip(b, key, a, c, left, right, ha, hc, foot, *, pier=False, rail=(0.75, 0.75)):
    """Raked or level masonry between two sections with jointed stone caps."""

    def block(label, u, v, base, head, mat, start=0, stop=1):
        def course(z):
            pair = np.broadcast_to(z, (2,))
            return [
                (
                    *xy(*((1 - t) * (a + w * left) + t * (c + w * right))),
                    (1 - t) * pair[0] + t * pair[1],
                )
                for t, w in ((start, u), (stop, u), (stop, v), (start, v))
            ]

        b.loft(key.format(label), course(base), course(head), mat, GROUP)

    h = np.array([ha, hc])
    if foot is not None:
        block("Bed", -2.20, 2.20, foot, h - 0.36, MAT_RETAINING)
    block("Drip", -2.27, 2.27, h - 0.36, h - 0.16, MAT_TRIM)
    block("Flag", -1.74, 1.74, h - 0.16, h, MAT_PAVING)
    if pier:
        return
    coping = h + np.asarray(rail)
    for sign in (-1, 1):
        block(
            f"Parapet{sign}",
            sign * 1.74,
            sign * 2.20,
            h - 0.16,
            coping,
            MAT_RETAINING,
        )
        length = np.linalg.norm(c - a + sign * 1.97 * (right - left))
        count = max(1, round(length / 0.89))
        for i in range(count):
            block(
                f"Cap{sign}_{i}",
                sign * 1.70,
                sign * 2.25,
                coping,
                coping + 0.18,
                MAT_TRIM,
                (i + 0.006) / count,
                (i + 0.994) / count,
            )


def build(b):
    _vault(b)
    # The darker break near x5240 reads as a joint or post. Use a pair
    # of low, broad piers beside the ramp, keeping the full walk clear.
    # Splay the ends down to the turf so the full guard height is kept
    # over the drop and the haunches, not across the open banks.
    stations = (0, 0.65, 3.4, 11, 12, RUN - 2, RUN)
    rail = (0.19, 0.19, 0.75, 0.75, 0.75, 0.75, 0.75)
    for i, (a, c) in enumerate(zip(stations, stations[1:])):
        p, q = _ramp(a), _ramp(c)
        _strip(
            b,
            f"LowerSteps_{{}}_{i}",
            np.array(p[:2]),
            np.array(q[:2]),
            LEFT,
            MITRE if c == RUN else LEFT,
            p[2],
            q[2],
            np.array([p[2], q[2]]) - 1.55,
            pier=a == 11,
            rail=rail[i : i + 2],
        )
    for sign in (-1, 1):
        p, q = FOOT + 11 * UP, FOOT + 12 * UP
        h = np.array([_ramp(t)[2] for t in (11, 12)])

        def collar(width, height):
            return [
                (*xy(*(pt + sign * width_i * LEFT)), h[j] + height)
                for pt, j, width_i in (
                    (p, 0, 1.74),
                    (q, 1, 1.74),
                    (q, 1, width),
                    (p, 0, width),
                )
            ]

        b.loft(
            f"LowerSteps_Pier{sign}",
            collar(2.43, -0.84),
            collar(2.43, 1.11),
            MAT_WALL,
            GROUP,
        )
        b.loft(
            f"LowerSteps_Hood{sign}",
            collar(2.50, 1.11),
            collar(2.50, 1.30),
            MAT_TRIM,
            GROUP,
        )
    stations = (84, 86, 107, 109.35, 110)
    rail = (0.75, 0.75, 0.75, 0.21, 0.21)
    for i, (a, c) in enumerate(zip(stations, stations[1:])):
        _strip(
            b,
            f"LowerShelf_{{}}_{i}",
            np.array([a, DEPTH]),
            np.array([c, DEPTH]),
            MITRE if i == 0 else np.array([0, 1]),
            np.array([0, 1]),
            DECK,
            DECK,
            None if i == 1 else 46.65,
            rail=rail[i : i + 2],
        )

    # Three short flights. The ground follows the stair, leaving only
    # the nosings and individual flags exposed between grassy margins.
    for i, (a, c, h) in enumerate(HILL_PROFILE):

        def ring(z):
            return [
                (*xy(*(HILL_HEAD + t * DOWN + w * SIDE)), z)
                for t, w in ((a, -1.70), (c, -1.70), (c, 1.70), (a, 1.70))
            ]

        b.loft(
            f"LowerSteps_HillBed{i}",
            ring(h - 1.55),
            ring(h - 0.20),
            MAT_RETAINING,
            GROUP,
        )
        b.loft(f"LowerSteps_HillFlag{i}", ring(h - 0.20), ring(h), MAT_PAVING, GROUP)
