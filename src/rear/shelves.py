"""Pass 2 only. Test rear ground levels independently of the lawn ascent.

The road and detached flights are visible fragments, not a through route.
S and D are *horizontal* metres in the frame of winter A. Work in this frame
to retain independent depth choices without fitting either camera again.
"""

import numpy as np

from .mass import ANGLE, hit, rect, xy

# Centreline picks on the native winter grid (±20–40 px). Last column is
# assumed horizontal depth. Round levels to build a continuous grade.
ROAD_PICKS = [
    (40, 2360, 128),
    (470, 2310, 135),
    (875, 2190, 142),
    (1080, 2100, 148),
    (1190, 2010, 155),
    (1240, 1900, 166),
    (1200, 1780, 181),
    (1155, 1680, 194),
    (1160, 1580, 205),
    (1190, 1515, 217),
    (1200, 1460, 228),
]
ROAD = np.round([hit(*p) for p in ROAD_PICKS], 1)
ROAD[:, 2] = [57.4, 58.1, 59.3, 60.4, 61.5, 63, 64.6, 66.5, 68.2, 69.8, 71]
ROAD = np.vstack(
    [[-89.5, 123, 57], ROAD[:-1], [-92, 225, 71], [-92, 228, 71], [-92, 232, 71]]
)
WIDTH = np.array([5.8] * 9 + [5.4, 5, 4, 4, 4])


def _steps(top, foot, counts, rise, landing=3.2, end=3.2):
    """Cross section from upper to lower landing, with explicit nosings."""
    top = np.asarray(top, float)
    delta = np.asarray(foot) - top[:2]
    line = delta / np.linalg.norm(delta)
    tread = (np.linalg.norm(delta) - (len(counts) - 1) * landing) / sum(counts)
    assert tread >= 0.30 and 0 < rise <= 0.19
    z = top[2]
    spans = [(-end, 0, z)]
    pos = 0.0
    for i, count in enumerate(counts):
        if i:
            spans.append((pos, pos + landing, z))
            pos += landing
        for _ in range(count):
            z -= rise
            spans.append((pos, pos + tread, z))
            pos += tread
    spans.append((pos, pos + end, z))
    centres = [[*(top[:2] + line * ((a + b) / 2)), z] for a, b, z in spans]
    return np.array(centres), spans


# The top of the flight shares the Z64 terrace. Its 209 m depth leaves
# room for the projecting lantern in both trials. Do not force the row 1640
# pick to fit by leaving a 1.5 m step up from the terrace.
FLIGHT, PROFILE = _steps([31.73, 209, 64], [29.41, 192], [21, 21], 0.18)
# Another short run turns along the lower shelf near (5510,2245).
# No evidence for a direct path between these two flights.
LOWER, LOW_PROFILE = _steps([84, 173, 48.9], [64, 161], [14, 14], 0.185)


def _stair(m, name, centres, spans, base, width=3.4):
    axis = centres[-1, :2] - centres[0, :2]
    axis /= np.linalg.norm(axis)
    side = np.array([-axis[1], axis[0]]) * width / 2
    origin = centres[0, :2] - axis * spans[0][0] / 2
    profile = [(spans[0][0], base)]
    for a, b, z in spans:
        if not np.isclose(profile[-1][1], z):
            profile.append((a, z))
        profile.append((b, z))
    profile.append((spans[-1][1], base))
    v = [
        (*xy(*(origin + axis * p + sign * side)), z)
        for sign in (-1, 1)
        for p, z in profile
    ]
    n = len(profile)
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    m.solid(name, v, faces)


def _grid(m, name, rows, base=-9):
    """Closed faceted rock or road. Each row runs left to right in plan."""
    w, h = len(rows[0]), len(rows)
    top = [(*xy(s, d), z) for row in rows for s, d, z in row]
    n = len(top)
    faces = []
    for j in range(h - 1):
        for i in range(w - 1):
            k = w * j + i
            for a, b, c in [(k, k + 1, k + w + 1), (k, k + w + 1, k + w)]:
                faces.extend([(a, b, c), (c + n, b + n, a + n)])
    ring = [
        *range(w),
        *range(2 * w - 1, n, w),
        *range(n - 2, n - w - 1, -1),
        *range(n - 2 * w, 0, -w),
    ]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        faces.append((b, a, a + n, b + n))
    m.solid(name, top + [(x, y, base) for x, y, z in top], faces)


def _road(m):
    # Use common mitres at changes of heading so successive grades meet.
    tangents = np.diff(ROAD[:, :2], axis=0)
    tangents /= np.linalg.norm(tangents, axis=1)[:, None]
    normal = tangents[:, ::-1] * [1, -1]
    normals = np.vstack((normal[0], normal)) + np.vstack((normal, normal[-1]))
    normals /= (normals * np.vstack((normal[0], normal))).sum(1)[:, None]
    deck, shoulders = [], []
    for (s, d, z), n, w in zip(ROAD, normals, WIDTH):

        def at(t, h):
            return (*(np.array([s, d]) + n * t), h)

        deck.append([at(-w / 2, z), at(w / 2, z)])
        r = w / 2
        extra = min(5.5, max(1.0, (215 - d) * 0.2))
        shoulders.append(
            [
                at(-r - 3 - extra, z - 2 - extra * 2.4),
                at(-r - 3, z - 1.4),
                at(-r - 0.8, z - 0.15),
                at(r + 0.8, z - 0.15),
                at(r + 3, z - 2.7),
                at(r + 3 + extra, z - 2 - extra * 2.4),
            ]
        )
    _grid(m, "RockRoadBench", shoulders, 15)
    _grid(m, "ApproachRoad", deck, 53)
    # A single raised shelf at the gate. Its far end remains unresolved.
    m.box("RockGateSeat", *xy(-92, 229), 16, 8, 61, 70.85, ANGLE)


def _wall(m, name, p, q, base, top, width=1.7):
    a, b = xy(*p), xy(*q)
    yaw = np.degrees(np.arctan2(*(b - a)[::-1]))
    m.box(name, *((a + b) / 2), np.linalg.norm(b - a) + 0.3, width, base, top, yaw)


def _right(m):
    _stair(m, "TerraceSteps", FLIGHT, PROFILE, 49)
    _stair(m, "LowerSteps", LOWER, LOW_PROFILE, 36)
    # Bury the lower ends in individual shelves, leaving the uncertain
    # intervening grade open. Taper both seats into the hillside.
    for name, s, d, w, depth, yaw, bed, z in [
        ("RockStepFoot", 30, 189, 10, 8, 0, 36, 56.40),
        ("RockLowerFoot", 62, 160, 8, 6, 31, 30, 43.68),
    ]:

        def ring(pad, level):
            corners = rect(*xy(s, d), w + pad, depth + pad, ANGLE + yaw)
            return [(*p, level) for p in corners]

        m.loft(name, ring(5, bed), ring(0, z))

    # Upper wall bends near (4364,1465), (4977,1523), stepped crest.
    # Only short segments of the return survive past the last corner.
    bends = [(37, 207), (49, 204), (60, 206), (74.8, 204), (86, 207)]
    for i, (a, b, z) in enumerate(zip(bends, bends[1:], [73.6, 73.6, 71.2, 71.2])):
        _wall(m, f"RetainingBend{i}", a, b, 52, z)
    _grid(
        m,
        "RockUpperBend",
        [
            [(*p, z) for p, z in zip(bends, [72.2, 72.2, 70, 70, 70])],
            [(s, 207.8, 64) for s, d in bends],
        ],
        52,
    )
    _wall(m, "RetainingSpur", (40, 196), (52, 193), 51, 60.2)
    _wall(m, "RetainingToe", (52, 193), (69, 191), 48, 58.5)
    # Segmented ledge above the dark drop at the right of winter.
    m.box("LowerShelf", *xy(98.5, 173), 27, 3.4, 39, 48.9, ANGLE)
    _wall(m, "LowerRetaining", (86, 171), (110, 171), 38, 49.55, 0.9)


def _bedrock(m, variant):
    # Z −9 embeds at least 1 m below the lowest valley triangle (−8).
    # A supports the full extended slab. B and C stop the high shoulder at
    # the shortened edge. The main cliff takes the rest of the underside.
    limit = 66 if variant == "A" else 52
    m.loft(
        "RockSlabShoulder",
        [(-11, 32, -9), (147, 32, -9), (147, limit + 22, -9), (-11, limit + 22, -9)],
        [(-4, 42, 58), (132, 42, 58), (132, limit, 58), (-4, limit, 58)],
    )
    # Comparable sections across the valley. Interior shelves are level
    # *only* under the proposed footprints. The front falls away between
    # drum and road and again between enclosure and descent.
    # fmt: off
    stations = [-118, -103, -90, -82, -70, -58, -48, -41, -23, -6, 14, 21, 25, 36, 48, 65, 80, 91, 101, 113, 122]
    rows = [
        (86, [-7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7]),
        (118, [-7, 17, 32, 42, 40, 32,  1,  5,  8, 20, 21, 20, 18, 15, 19, 26, 32, 37, 41, 43, 45]),
        (135, [ 1, 31, 48, 54, 54, 49, 16, 17, 29, 31, 31, 25, 23, 24, 27, 32, 36, 39, 41, 47, 48]),
        (151, [ 1, 24, 46, 51, 56, 54, 19, 36, 39, 44, 42, 38, 31, 31, 33, 37, 40, 41, 43, 47, 48]),
        (161, [ 5, 19, 46, 51, 54, 55, 28, 50, 50, 50, 50, 50, 36, 38, 41, 41, 44, 45, 45, 46, 46]),
        (175, [12, 29, 50, 58, 59, 47, 34, 50, 50, 50, 50, 50, 42, 43, 46, 45, 47, 47, 47, 46, 41]),
        (188, [19, 44, 59, 61, 61, 53, 39, 50, 50, 50, 50, 50, 54, 54, 53, 54, 53, 49, 47, 44, 39]),
        (194, [22, 52, 61, 62, 62, 57, 43, 50, 50, 50, 50, 50, 54, 54, 55, 55, 55, 54, 49, 43, 36]),
        (201, [32, 56, 62, 64, 64, 60, 54, 53, 55, 57, 54, 53, 54, 54, 59, 59, 59, 57, 48, 39, 32]),
        (208, [44, 59, 64, 64, 64, 62, 58, 56, 58, 58, 59, 59, 54, 54, 64, 64, 64, 64, 51, 40, 30]),
        (211, [51, 60, 64, 64, 64, 64, 60, 57, 59, 59, 60, 61, 64, 64, 64, 64, 64, 64, 52, 41, 33]),
        (219, [56, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 54, 44, 28]),
        (238, [56, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 48, 28, 17]),
        (255, [51, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 41, 17,  7]),
        (267, [37, 51, 54, 56, 59, 61, 64, 64, 64, 64, 64, 64, 64, 64, 64, 50, 43, 37, 24,  9, -1]),
        (279, [24, 32, 41, 48, 50, 53, 57, 64, 64, 64, 64, 64, 60, 55, 38, 33, 26, 20, 14,  1, -6]),
        (290, [ 1, 12, 26, 27, 33, 42, 48, 51, 52, 55, 54, 51, 47, 40, 31, 20, 15, 10,  2, -6, -7]),
    ]
    # fmt: on
    _grid(
        m,
        "RockHill",
        [
            [(s, d, z) for s, z in zip(stations, levels, strict=True)]
            for d, levels in rows
        ],
    )


def build(m, variant):
    _bedrock(m, variant)
    _road(m)
    _right(m)
