"""Rear relief in the horizontal S,D frame of A. Heights and runs in metres."""

import numpy as np

from . import banks, curtain, landing, steps, terraces, traverse
from ..mass import A, FRAME, xy
from ..upper import terrain
from ..upper.common import MAT_CRAG, MAT_ROCK
from ..approach.road import ROAD_CENTRELINE

# Cross sections at different distances down the hill. Compare specs/rear/relief.json.
# Left rock spur, cleft, drum spur, open fan, two right shelves. Past the skyline
# the old Z64 court and foundation contacts take priority over inferred relief.
# fmt: off
STATIONS = [-150, -126, -102, -84, -70, -60, -50, -43, -35, -24, -10, 5, 19, 31, 44, 55, 70, 84, 98, 118, 134, 148]
SECTIONS = {
     82: [-6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6],
    105: [-5, 10, 25, 32, 32, 29, 29, 30, 31, 33, 34, 36, 37, 38, 38, 37, 36, 35, 35, 34, 17, -4],
    120: [-4, 25, 40, 47, 43, 39, 37, 38, 39, 40, 41, 42, 42, 43, 42, 41, 39, 40, 40, 38, 22, -3],
    132: [-4, 32, 47, 54, 52, 46, 41, 41, 42, 42, 44, 45, 46, 46, 45, 43, 41, 41, 42, 42, 32, -3],
    143: [-3, 37, 50, 56, 58, 55, 44, 43, 45, 47, 47, 48, 49, 49, 48, 45, 42, 43, 44, 46, 36, -2],
    152: [-3, 40, 52, 56, 59, 59, 47, 45, 48, 51, 51, 50, 51, 51, 50, 46, 42, 44, 45, 47, 39, -2],
    161: [-2, 43, 51, 56, 60, 57, 49, 47, 55, 56, 55, 52, 52, 52, 51, 49, 43, 44, 45, 48, 40, -1],
    166: [-2, 43, 51, 57, 60, 56, 50, 50, 56, 55, 56, 51, 52, 53, 52, 50, 45, 45, 46, 49, 41, -1],
    171: [-1, 44, 52, 58, 60, 55, 51, 52, 54, 50, 50, 50, 52, 53, 53, 51, 46, 47, 47, 50, 42, -1],
    178: [-1, 44, 54, 59, 60, 55, 52, 52, 52, 50, 50, 51, 53, 54, 54, 52, 50, 51, 51, 52, 44, -1],
    186: [0, 46, 56, 61, 61, 56, 54, 54, 53, 52, 52, 53, 54, 55, 54, 56, 55, 57, 57, 58, 46, 0],
    194: [1, 48, 59, 63, 63, 59, 56, 56, 55, 54, 55, 55, 56, 55, 55, 58, 59, 61, 61, 60, 48, 0],
    202: [2, 53, 61, 64, 64, 61, 59, 58, 58, 57, 57, 57, 58, 57, 61, 62, 65, 65, 64, 63, 50, 0],
    210: [5, 57, 64, 64, 64, 64, 62, 61, 61, 60, 61, 61, 62, 61, 64, 67, 69, 68, 66, 65, 52, 1],
    220: [9, 63, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 65, 66, 66, 65, 62, 50, 1],
    234: [15, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 63, 52, 32, 0],
    250: [11, 56, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 54, 31, 13, -3],
    264: [4, 40, 51, 56, 59, 61, 64, 64, 64, 64, 64, 64, 64, 64, 64, 59, 46, 38, 30, 14, 4, -4],
    277: [-1, 21, 32, 44, 50, 53, 57, 64, 64, 64, 64, 64, 64, 64, 56, 45, 31, 24, 12, 3, -3, -6],
    290: [-6, 1, 12, 25, 33, 42, 48, 51, 52, 55, 53, 50, 46, 43, 37, 26, 19, 11, 4, -4, -6, -8],
}
# fmt: on


def ease(x):
    t = np.clip(x, 0, 1)
    return t * t * (3 - 2 * t)


def field(s, d):
    """Blend bedding planes around the spurs, cut the grade below paths."""

    def ridge(x, y, w, h):
        return np.exp(-(((s - x) / w) ** 2) - ((d - y) / h) ** 2)

    rng = np.random.default_rng(309)

    def variation(scale):
        x, y = (s + 200) / scale, d / scale
        i, j = x.astype(int), y.astype(int)
        a = rng.uniform(-1, 1, (j.max() + 2, i.max() + 2))
        u, v = ease(x - i), ease(y - j)
        return (1 - v) * ((1 - u) * a[j, i] + u * a[j, i + 1]) + v * (
            (1 - u) * a[j + 1, i] + u * a[j + 1, i + 1]
        )

    # Warp contours in plan, keeping the grade smooth on the open lower slope.
    exposed = ease((221 - d) / 13) * ease((d - 94) / 20)
    cliff = np.minimum(
        1,
        ridge(-54, 150, 32, 46)
        + ridge(-24, 157, 18, 14)
        + ridge(73, 196, 38, 24)
        + ridge(100, 160, 24, 11),
    )
    warp = exposed * (0.55 + cliff)
    u = s + warp * (3 * variation(12) + variation(4))
    v = d + warp * (3 * variation(10) + variation(5))
    rows = np.array(list(SECTIONS))
    i = np.searchsorted(rows, v).clip(1, len(rows) - 1)
    z = np.zeros_like(s)
    for j, (a, b) in enumerate(zip(rows, rows[1:]), 1):
        mask = i == j
        t = np.clip((v[mask] - a) / (b - a), 0, 1)
        z[mask] = (1 - t) * np.interp(u[mask], STATIONS, SECTIONS[a]) + t * np.interp(
            u[mask], STATIONS, SECTIONS[b]
        )
    z += warp * (1.15 * variation(8) + 0.68 * variation(3) + 0.32 * variation(1.4))
    z += cliff * exposed * 0.55 * np.tanh(3 * np.sin(z * 2.3 + s * 0.6 - d * 0.22))
    # Inferred gully under road returns, climbing to meet the house.
    # The cleft narrows towards the road bend and curves around the drum.
    channel = -41 - 0.14 * (d - 130) - 1.35 * np.sin((d - 130) / 6)
    z -= 7.8 * ridge(channel, 151, 5.2, 20)
    z -= 2.1 * ridge(channel + 1.5, 145, 2.8, 11)
    # Shoulders around the foot of the gable and along the broken east wall.
    z += 2.25 * ridge(-23, 160, 13, 5)
    z += 2.85 * ridge(-1, 161, 6, 9)
    z += 3.4 * ridge(42, 199, 9, 6)
    z += 2.1 * ridge(57, 195, 11, 6)
    z += 1.65 * ridge(15, 145, 11, 7) - 1.4 * ridge(-3, 138, 9, 9)
    z += 2.0 * ridge(-13, 164, 8, 3)

    # Shoulder of the carriageway. The old ribbon alone exposed a near
    # vertical cut along the bend. Run grade out beyond both parapets.
    variation_road = variation(3) * 0.95
    for x, y, h in ROAD_CENTRELINE:
        run = np.hypot(s - x, d - y)
        z = np.maximum(
            z, h - 0.55 - np.maximum(run - 4, 0) ** 1.22 * 0.52 + warp * variation_road
        )
    # Replace the former flat Z=64 east plateau shelf with a natural receding
    # eastern hillside shoulder shared with the promoted greybox terrain.
    try:
        from greybox import promoted_layout as pl
    except ImportError:
        from src.greybox import promoted_layout as pl

    x, y = np.moveaxis(A.origin[:2] + np.stack((s, d), axis=-1) @ FRAME, -1, 0)
    shoulder_z, east_mask = pl.eval_east_hillside_shoulder_z(x, y)
    undul = (
        1.45 * np.sin(0.11 * x + 0.08 * y)
        + 0.95 * np.cos(0.19 * x - 0.14 * y + 0.7)
        + 0.45 * np.sin(0.37 * x + 0.29 * y)
    )
    z = np.where(east_mask > 1e-4, z + east_mask * np.maximum(0.0, shoulder_z - z), z)
    # Trim the former high plateau ridge strictly on the vacated eastern shelf (X > 92, Y < 44)
    # where SECTIONS alone still held a flat 64 m table, so the slope recedes naturally.
    vacated = (
        ease((x - 91.0) / 6.0)
        * ease((142.0 - x) / 10.0)
        * ease((46.0 - y) / 8.0)
        * ease((y + 6.0) / 10.0)
    )
    recede_cap = (
        64.6
        - 0.36 * np.maximum(0.0, x - 92.0)
        - 0.18 * np.maximum(0.0, 30.0 - y)
        + 0.9 * undul
    )
    z -= vacated * np.maximum(0.0, z - recede_cap)
    # Cross sections through the stair banks. A narrow green at the foot,
    # the two stepped spurs under the ribs and a diagonal ridge below the
    # eastern flight. Do not propagate the grade into the garden or road.
    stations = [11, 19, 26, 31, 36, 42, 48, 54, 61, 69, 76, 83, 91, 99, 106]
    sections = {
        162: [52, 52, 52, 52, 52, 51, 49, 48, 46, 44, 44, 44, 46, 46, 47],
        170: [55, 56, 55, 55, 55, 55, 55, 54, 51, 49, 48, 48, 48, 49, 49],
        176: [56, 58, 57, 56, 57, 58, 58, 57, 54, 53, 52, 49, 49, 50, 51],
        180: [57, 60, 58, 56, 58, 60, 61, 61, 60, 57, 55, 54, 53, 53, 53],
        184: [59, 62, 59, 56, 60, 61, 66, 68, 68, 64, 61, 59, 55, 55, 55],
        188: [61, 64, 61, 56, 62, 65, 69, 73, 72, 66, 65, 63, 60, 58, 57],
        192: [62, 65, 64, 57, 64, 69, 72, 74, 74, 70, 68, 64, 62, 60, 59],
        196: [63, 67, 67, 58, 65, 72, 74, 75, 76, 75, 72, 68, 64, 62, 60],
        200: [65, 69, 70, 60, 65, 74, 75, 75, 77, 76, 73, 70, 66, 64, 62],
        205: [65, 72, 71, 63, 64, 75, 76, 76, 76, 76, 74, 74, 70, 67, 65],
        210: [66, 75, 73, 65, 64, 73, 74, 76, 75, 74, 72, 72, 72, 70, 67],
        215: [64, 67, 67, 64, 64, 65, 66, 66, 67, 67, 66, 65, 65, 66, 66],
    }
    blend = (
        ease((s - 10) / 8)
        * ease((107 - s) / 12)
        * ease((d - 161) / 10)
        * ease((215 - d) / 5)
    )
    rough = ease((s - 35) / 12)
    u = s + (0.28 + rough) * variation(5)
    v = d + (0.38 + rough) * variation(4)
    relief = np.zeros_like(z)
    for (a, lo), (b, hi) in zip(sections.items(), list(sections.items())[1:]):
        mask = (v >= a) & (v < b)
        t = (v[mask] - a) / (b - a)
        relief[mask] = (
            np.interp(u[mask], stations, lo) * (1 - t)
            + np.interp(u[mask], stations, hi) * t
        )
    relief += (0.3 + rough) * (variation(3) + 0.4 * variation(1.6))
    relief += 1.8 * ridge(46, 184, 5, 3) + 1.24 * ridge(38, 190, 3.3, 5)
    z = np.maximum(z, z + blend * (relief - z))
    # Soft aprons between the retaining faces. Outside each edge the bank
    # tapers down to a new ledge instead of falling to the valley floor.
    z += (
        1.2 * ridge(53, 179, 12, 4)
        + 3.5 * ridge(68, 177, 10, 5)
        + 3.1 * ridge(76, 182, 11, 4)
    )
    z += (
        3.2 * ridge(83, 198, 7, 4)
        + 0.4 * ridge(75, 196, 6, 3)
        + 4.3 * ridge(64, 193, 5, 6)
    )
    z += 1.13 * ridge(41, 181, 6, 4) + 1.7 * ridge(56, 173, 10, 3)
    z -= 3.5 * ridge(39, 194, 4, 9) + 2 * ridge(46, 183, 7, 4)
    z += 3.9 * ridge(23, 191, 6, 5) + 2.5 * ridge(54, 166, 11, 6)
    z += 3.5 * ridge(75, 191, 6, 4) - 1.5 * ridge(69, 187, 4, 4)
    z += 1.7 * ridge(90, 191, 4, 6) + 1.64 * ridge(68, 197, 8, 3)
    z += 2.6 * ridge(22, 195, 5, 3) + 3.7 * ridge(20, 198, 6, 6)
    # Ease the flare where the stair opens onto the lower shelf.
    z -= 1.85 * ridge(38, 188, 5, 6) + 1.4 * ridge(45, 178, 4, 4)
    z += 1.5 * ridge(83, 184, 4, 6) + 1.8 * ridge(58, 171, 7, 6)
    z -= 3.45 * ridge(42, 191, 4, 6) + 1.6 * ridge(47, 181, 5, 4)
    z += 1.8 * ridge(51, 176, 12, 3) - 1.8 * ridge(70, 183, 5, 4)
    z += 1.72 * ridge(24, 194, 8, 3) + 1.05 * ridge(30, 182, 6, 3)
    z -= 6.5 * ridge(40, 201, 4, 6) + 2.1 * ridge(40, 197, 4, 7)
    z += 1.35 * ridge(45, 184, 6, 3) - 1.52 * ridge(51, 173, 9, 4)
    z = steps.grade(s, d, z)
    # Shallow ledges along the open apron below the bastion.
    for x, y, w, h in (
        (-29, 131, 7, 3),
        (-12, 129, 4, 2.6),
        (1, 136, 5, 2.5),
        (23, 143, 5, 2.5),
    ):
        z += 1.7 * ridge(x, y, w, h)

    # Retain the wooded shoulder only beyond the right bank.
    bank = ease((s - 110) / 18) * ease((146 - s) / 24)
    bank *= ease((d - 96) / 26) * ease((168 - d) / 12)
    z += bank * (13 + 5 * variation(11) + 1.8 * variation(4))

    def cut(mask, height):
        z[mask] = np.minimum(z[mask], np.broadcast_to(height, z.shape)[mask])

    for path, width in [
        (ROAD_CENTRELINE, 4.0),
        (curtain.FLIGHT, 2.7),
    ]:
        for x, y, h in path:
            cut((s - x) ** 2 + (d - y) ** 2 < width**2, h - 0.38)
    cut((s > 26) & (s < 40) & (d > 209.5) & (d < 216), 63.91)
    # Expose the west ledge, then let the bank climb behind its coping.
    west = ease((s - 10) / 6) * ease((29 - s) / 4) * ease((d - 182) / 8)
    apron = 62.4 + 1.7 * ease((d - 188) / 6) + 9 * ease((d - 194.6) / 4)
    z -= west * np.maximum(z - apron, 0)
    # Ease the open forebank down to the outer edge of the stair.
    meadow = ease((s - 10) / 6) * ease((30 - s) / 3) * ease((d - 180) / 6)
    meadow *= ease((199 - d) / 4)
    z -= meadow * np.maximum(z - (56.7 + 0.27 * (d - 187)), 0)
    # Keep the heel of the ridge under the paving inside the bend.
    cut((s > 40) & (s < 60) & (d > 184) & (d < 208), 75.22)
    # Seat the paved walk without the slope breaking through its sides.
    cut((s > -28) & (s < 0) & (d >= 169.25) & (d < 177), 49.96)
    return np.maximum(-8, _crossing(s, d, z, variation(4), variation(1.7)))


def _crossing(s, d, z, rough, seams):
    """Cut an oblique dry gully through both shoulders, down to the valley."""
    # A recessed bed under the vault. Separate rock shoulders turn
    # towards the camera and splay apart at the foot of the slope.
    centre = traverse.CENTRE + 0.5 * (d - traverse.DEPTH)
    centre += 1.4 * np.sin((d - 171) / 6) + rough * 1.2
    away = np.abs(s - centre)
    floor = np.interp(
        d, [107, 130, 147, 163, 174, 180, 186], [34, 36, 37, 38, 39.4, 42, 52]
    )
    toe = ease((away - 2.7) / 9.8)
    bed = floor + toe * (9.7 + 0.8 * rough) + 0.50 * rough + 0.36 * seams
    throat = ease((d - 103) / 20) * ease((188 - d) / 11)
    z += throat * ease((19 - away) / 7) * np.minimum(0, bed - z)

    # Low shoulders along the meadow rake and the two independent
    # landings. Flatten only the last metre or two beyond each threshold.
    def bench(a, c, ha, hc, settle, width, feather):
        nonlocal z
        x, y = c - a
        t = np.clip(((s - a[0]) * x + (d - a[1]) * y) / (x * x + y * y), 0, 1)
        dist = np.hypot(s - a[0] - x * t, d - a[1] - y * t)
        fade = ease((dist - width) / feather)
        lip = (1 - t) * ha + t * hc - settle
        z += (1 - fade) * (lip + fade * (1.25 * rough + seams * 0.4) - z)

    bench(traverse.FOOT, traverse.BEND, traverse.BOTTOM, traverse.DECK, 0.47, 2.35, 5)
    bench(
        traverse.FOOT - 1.5 * traverse.UP,
        traverse.FOOT,
        traverse.BOTTOM,
        traverse.BOTTOM,
        0.045,
        2.3,
        4.25,
    )
    for a, c in ((83.8, 85.3), (107.8, 111.8)):
        bench(
            np.array([a, traverse.DEPTH]),
            np.array([c, traverse.DEPTH]),
            traverse.DECK,
            traverse.DECK,
            0.1 if a > 100 else 0.53,
            2.35,
            3.6,
        )
    # The hillside flights follow the contours. The full landing lengths
    # are included so the last tread never projects over a vertical drop.
    start = traverse.HILL_HEAD
    u, v = traverse.DOWN
    station = (s - start[0]) * u + (d - start[1]) * v
    abscissa, grade = [], []
    for a, c, h in traverse.HILL_PROFILE:
        abscissa.extend((a, c))
        grade.extend((h, h))
    t = np.clip(station, 0, c)
    dist = np.hypot(s - start[0] - u * t, d - start[1] - v * t)
    fade = ease((dist - 2.25) / 6.5)
    height = np.interp(station, abscissa, grade)
    cut = 0.23 * ease(station / 2) * ease((c - station) / 2) + 0.055
    z += (1 - fade) * (height - cut + fade * rough - z)
    # The top landing opens onto a grassy shoulder instead of ending
    # against the steep uphill side of a trench. Keep the eastern spur
    # clear of masonry, with no assumed onward route.
    shoulder = ease((d - 190.8) / 1.8) * ease((207 - d) / 10)
    shoulder *= ease((s - 104) / 4.5) * ease((132 - s) / 10)
    bench_top = grade[0] - 0.055 + 0.12 * np.maximum(0, d - 193)
    bench_top += ease((s - 112) / 8) * (0.7 * rough + 0.35 * seams)
    z += shoulder * (bench_top - z)
    # Expose both skewbacks. Keep a low bench beyond the vault faces
    # so the opening exits onto actual ground, including at the imposts.
    y = np.abs(d - traverse.DEPTH)
    x = np.abs(s - traverse.CENTRE)
    skirt = (
        39.7
        + 0.43 * rough
        + 0.34 * seams
        + 8.35 * ease((x - 5.65) / 5.3)
        + 0.24 * np.maximum(y - 3.4, 0)
    )
    z += ease((8.6 - y) / 4) * np.minimum(0, skirt - z) * ease((14 - x) / 3)
    # Only the ground beyond the east threshold returns to sill height.
    lip = traverse.DECK - 0.38 + 0.30 * ease((s - 108.2) / 1.6)
    z += (
        ease((5.5 - y) / 2.5)
        * ease((112.5 - s) / 1.6)
        * ease((s - 100) / 3)
        * np.minimum(0, lip - z)
    )
    # Bring the far landing flush with the turf between it and the
    # hillside steps. Each end is independently accessible on foot.
    edge = ease((s - 107.7) / 1.35) * ease((115.3 - s) / 1.8) * ease((3.4 - y) / 1.1)
    z += edge * (traverse.DECK - 0.045 - z)

    # Retain the lantern stair's existing full landing. Ease the grass
    # against its last flag, with no new hard surface beyond the edge.
    a = steps.EDGES[-1]
    side = steps.SIDES[-1]
    x = (s - a[0]) * side[0] + (d - a[1]) * side[1]
    y = (s - a[0]) * side[1] - (d - a[1]) * side[0]
    verge = ease((3.6 - np.abs(x)) / 1.4) * ease((y + 1.5) / 1.2) * ease((4 - y) / 2.5)
    z += verge * (steps.HEIGHTS[-1] - 0.085 - z)
    return z


def _dry_banks(b, s, d, z):
    """Irregular tilted strata exposed where the bridge cuts into the banks."""
    rng = np.random.default_rng(14677)
    # S,D centre, strike length, visible height, dip, count.
    for i, (x, y, length, h, dip, n) in enumerate(
        (
            (84, 166, 3.3, 0.8, -0.21, 12),
            (87, 168, 2.5, 0.7, -0.42, 14),
            (89, 178, 3.8, 0.84, -0.46, 14),
            (93, 179, 3.4, 0.56, -0.39, 9),
            (99, 166, 4.2, 0.63, 0.34, 12),
            (104, 168, 3.9, 0.85, 0.38, 14),
            (103, 179, 4.2, 0.76, 0.31, 14),
            (79, 168, 3.5, 0.7, -0.20, 10),
            (95, 162, 3.5, 0.72, 0.31, 11),
            (96, 179, 4.2, 0.86, 0.16, 9),
            (83, 161, 4.2, 0.62, -0.18, 10),
            (105, 163, 4.8, 0.64, 0.19, 12),
        )
    ):
        for j in range(n):
            u, v = rng.integers((x - 2, y - 2), (x + 3, y + 3))
            row, col = v - 82, u + 150
            a, c, level = s[row, col], d[row, col], z[row, col]
            angle = np.arange(9) * 2 * np.pi / 9 + rng.uniform(0, 0.5)
            r = 0.5 * length * rng.uniform(0.42, 1.12)
            edge = np.column_stack((np.cos(angle), np.sin(angle)))
            edge *= rng.uniform(0.72, 1.16, (9, 1)) * [r, 0.62 * r]
            strike = dip + rng.uniform(-0.1, 0.1)
            lean = rng.uniform(-0.28, 0.28)
            edge[:, 1] += lean * edge[:, 0]
            height = level + rng.uniform(0.25, 1) * h
            if (
                169 < c < 176
                or np.linalg.norm(traverse.LOWER_FLIGHT[:, :2] - [a, c], axis=1).min()
                < 2.65 + r
                or np.linalg.norm(traverse.HILLSIDE[:, :2] - [a, c], axis=1).min()
                < 2.65 + r
            ):
                continue

            def bed(scale, shift, dz):
                pts = edge * scale * rng.uniform(0.92, 1.10, (9, 1))
                return [
                    (*xy(a + p, c + q + shift), height + dz + p * strike + 0.14 * q)
                    for p, q in pts
                ]

            b.loft_chain(
                f"RockCrag_Dry{i}_{j}",
                [
                    bed(0.78, -0.18, -4.25),
                    bed(1, -0.27, -0.65),
                    bed(1.04, -0.12, -0.25),
                    bed(0.78, 0, 0),
                ],
                MAT_CRAG if j % 4 else MAT_ROCK,
                "Terrain",
            )


def ledges(b):
    """Fractured outcrops with an inclined bedding plane and offset cap slabs."""
    rng = np.random.default_rng(1412)
    # (S,D,crest,radius along strike, inward run, exposed depth, dip)
    sites = [
        (-49, 141, 50, 4, 5, 11, -0.74),
        (-51, 134, 47, 5, 4, 9, -0.83),
        (-53, 126, 44, 5, 4, 7, -0.62),
        (-36, 151, 51, 5, 5, 10, 0.72),
        (-32, 140, 47, 6, 5, 8, 0.45),
        (-24, 142, 48, 5, 5, 7, 0.35),
        (-17, 148, 50, 4, 6, 9, 0.21),
        (-7, 158, 55, 6, 5, 8, -0.42),
        (1, 163, 56, 6, 4, 8, -0.19),
        (42, 201, 66, 6, 5, 9, 0.35),
        (37, 200, 60.25, 2.8, 5, 6, 0.31),
        (-86, 119, 54, 7, 5, 12, -0.45),
        (-79, 124, 53.8, 8, 4, 14, -0.38),
        (-73, 127, 56, 6, 4, 14, -0.31),
        (-65, 132, 57, 6, 4, 13, -0.47),
        (-57, 141, 59, 5, 4, 15, -0.38),
        (-56, 155, 59.6, 5, 5, 15, -0.5),
        (-64, 182, 61, 6, 4, 13, -0.32),
        (-103, 205, 63, 7, 5, 11, 0.38),
        (-77, 120, 51, 10, 4, 11, -0.33),
        (-65, 125, 53, 8, 5, 10, -0.59),
        (-62, 128, 54, 9, 4, 9, -0.51),
        (-58, 133, 56, 6, 5, 8, -0.57),
        (-54, 141, 56, 6, 5, 10, -0.49),
        (-52, 149, 54, 6, 5, 8, -0.51),
        (-53, 155, 55, 6, 5, 11, -0.35),
        (-55, 164, 56, 5, 5, 10, -0.57),
        (-94, 187, 63, 6, 6, 12, 0.32),
        (-107, 191, 63, 8, 6, 9, 0.47),
        (-116, 193, 63, 7, 5, 9, 0.4),
        (-74, 130, 53, 9, 5, 12, -0.28),
        (-67, 133, 55, 8, 5, 13, -0.43),
        (-59, 140, 56, 7, 5, 14, -0.55),
        (-56, 150, 58, 5, 6, 15, -0.64),
        (-57, 160, 57, 5, 6, 14, -0.61),
        (-60, 170, 59, 6, 5, 12, -0.44),
        (-69, 188, 61, 6, 5, 12, -0.28),
        (-92, 194, 64, 5, 6, 12, 0.33),
        (-37, 161, 55, 5, 5, 10, 0.38),
        (-33, 153, 52, 5, 6, 10, 0.55),
        (-27, 151, 53, 7, 5, 10, 0.23),
        (-19, 155, 54, 6, 4, 9, 0.18),
        (-12, 164, 57, 6, 3, 8, 0.20),
        (-38, 143, 47, 5, 4, 9, 0.33),
        (13, 162, 54, 4, 5, 7, -0.35),
        (19, 173, 56, 4, 6, 8, -0.30),
        (48, 212, 80, 5, 4, 15, 0.41),
        (53, 212, 85, 6, 4, 17, 0.53),
        (57, 212, 89, 6, 4, 17, -0.48),
        (60, 210, 82, 5, 4, 14, -0.55),
        (64, 205, 73, 5, 6, 13, 0.55),
        (72, 200, 72, 6, 6, 12, 0.35),
        (82, 205, 77, 6, 5, 12, -0.34),
        (90, 210, 76, 7, 5, 14, -0.52),
        (98, 211, 73, 6, 6, 12, -0.4),
        (15, 185, 59, 6, 6, 8, 0.35),
        (22, 191, 58, 4, 4, 9, 0.38),
        (36, 185, 57, 3, 5, 7, 0.33),
        (46, 183, 56, 6, 5, 7, 0.19),
        (63, 182, 55, 7, 4, 8, -0.26),
        (49, 174, 55, 5, 5, 8, -0.37),
        (72, 183, 55, 7, 3, 7, 0.21),
        (40, 184, 55, 5, 5, 8, 0.25),
        (52, 195, 62, 6, 5, 9, 0.16),
        (60, 187, 59, 7, 4, 9, 0.18),
        (72, 191, 62, 7, 5, 10, 0.20),
        (78, 201, 69, 8, 6, 11, 0.32),
        (87, 198, 68, 8, 6, 12, -0.31),
        (94, 202, 70, 6, 7, 12, -0.28),
        (85, 188, 60, 7, 5, 9, -0.26),
        (67, 180, 54, 6, 3, 8, 0.14),
        (95, 164, 47, 7, 4, 8, 0.29),
        (110, 165, 48, 8, 4, 9, -0.27),
        (85, 160, 46, 6, 4, 8, 0.27),
        (42, 182, 62, 3, 3, 5, 0.3),
        (46, 181, 62.3, 3, 2, 5, -0.22),
        (53, 178, 61.8, 5, 2, 5, 0.23),
        (38.8, 195, 68, 3, 4, 6, 0.5),
        (43, 186, 66.7, 3, 3, 5, 0.28),
        (56, 184, 67.6, 3, 4, 6, 0.25),
        (60, 183, 67.7, 3, 3, 5, -0.3),
        (65, 188, 70.2, 4, 3, 5, -0.35),
        (66, 192, 74.1, 4, 5, 7, -0.48),
        (60, 197, 80.5, 3, 4, 7, -0.4),
        (62, 194, 78, 4, 5, 7, -0.56),
        (70, 195, 75.8, 4, 3, 6, -0.39),
        (76, 195, 73, 5, 3, 6, -0.4),
        (83, 193, 68, 4, 3, 7, -0.49),
        (88, 201, 70, 3, 4, 7, -0.55),
        (72, 184, 65.2, 3, 4, 8, -0.29),
        (78, 186, 65, 4, 3, 6, -0.44),
        (85, 189, 63, 4, 4, 6, -0.39),
        (92, 191, 64, 5, 5, 7, 0.34),
        (65, 176, 58, 4, 4, 7, -0.22),
        (71, 181, 60.7, 5, 3, 6, 0.31),
        (56, 176, 59, 3, 4, 5, -0.37),
        (48, 175, 56.7, 3, 4, 5, 0.34),
        # Broken platforms at the feet of the curtain and return walls.
        (44, 182, 67.5, 4, 3, 7, -0.23),
        (50, 181, 65.2, 4, 3, 7, 0.18),
        (55, 180, 66.6, 4, 3, 8, 0.32),
        (59, 181, 68.2, 3, 3, 7, 0.24),
        (66, 183, 69.4, 4, 4, 9, -0.37),
        (68, 182, 66.8, 3, 4, 8, -0.22),
        (74, 185, 66.9, 3, 3, 8, 0.31),
        (80, 186, 65.4, 3, 3, 7, -0.35),
        (56, 176, 61.3, 3, 3, 8, 0.37),
        (59, 176, 60.4, 3, 2, 8, -0.22),
        (63, 175, 57.5, 3, 2, 7, -0.33),
        (49, 165, 53.7, 5, 3, 6, -0.21),
    ]
    for k, (s, d, h, w, r, drop, dip) in enumerate(sites):
        # Subordinate flakes share the dip of the larger beds. The outer edge
        # steps downhill, breaking up the long vertical skirt in side view.
        if 72 <= s <= 94 and 198 <= d <= 205:
            # Keep the rock toe below the cropped east parapet.
            h = min(h, 67)
        if 34 <= s <= 45 and 181 <= d <= 198:
            h -= 4
        if 62 < s < 88 and 181 <= d < 190:
            h -= 1.5
        for j in range(24):
            t = (j % 12) / 12
            x = s + w * rng.uniform(-0.83, 0.83)
            y = d - r * t + rng.uniform(-0.8, 0.8)
            z = h + dip * (x - s) * 0.6 - drop * t * 0.68 + rng.uniform(-0.6, 0.6)
            size = 1 if j < 12 else 0.48
            if 35 < s < 96 and 173 <= d <= 200:
                size *= 0.7
            a = w * rng.uniform(0.21, 0.52) * size
            c = r * rng.uniform(0.32, 0.74) * size
            if j >= 12:
                y -= 1.5
                z -= 0.9
            # A common inclined datum keeps the fractured rings ordered.
            # Lean the face outward at the toe and chip the top edge back.
            phase = rng.uniform(-0.28, 0.28)
            angles = np.arange(10) * np.pi / 5 + phase
            outline = np.column_stack((np.cos(angles) * a, np.sin(angles) * c))
            outline *= rng.uniform(0.73, 1.19, (10, 1))
            strike = rng.uniform(-0.46, 0.46)
            outline[:, 1] += strike * outline[:, 0]
            thickness = rng.uniform(0.5, 1.45) * size

            def ring(scale, toe, height):
                pts = outline * scale * rng.uniform(0.89, 1.11, (10, 1))
                pts[:, 0] -= toe * dip
                pts[:, 1] -= 0.56 * toe
                return [(*xy(x + u, y + v), height + dip * u + 0.3 * v) for u, v in pts]

            # The road sits on diagonally sheared beds. Carry the same
            # dip through the tall exposed base, across the face of the cut.
            lean = 5.1 if s < -45 and d < 170 else 1.4
            # Re-bed the three foreground outcrop clusters in the new
            # gully. Preserve RNG order for all neighbouring landforms.
            if (s, d) in ((95, 164), (110, 165), (85, 160)):
                z -= {(95, 164): 6.2, (110, 165): 1.7, (85, 160): 6.8}[s, d]
            b.loft_chain(
                f"RockCrag_Bed{k}_{j}",
                [
                    ring(1.15, lean * size, min(z - 20, 38)),
                    ring(1.13, (0.9 + lean * 0.38) * size, z - 4.5 * size),
                    ring(1.07, 0.55 * size, z - 1.38 * thickness),
                    ring(0.95, 0.68 * size, z - 0.77 * thickness),
                    ring(0.78, 0.12 * size, z - 0.24 * thickness),
                    ring(0.44, 0, z),
                ],
                MAT_CRAG if j % 4 else MAT_ROCK,
                "Terrain",
            )


def _outcrops(b, s, d, z):
    """Shallow split ledges bedded into the local grade at the curtain foot."""
    rng = np.random.default_rng(38211)
    centres = [
        (42, 186),
        (48, 181),
        (50, 180),
        (53, 179),
        (56, 182),
        (59, 176),
        (63, 180),
        (66, 180),
        (69, 178),
        (72, 182),
        (75, 181),
        (79, 183),
        (82, 186),
        (85, 186),
        (88, 187),
        (91, 191),
        (66, 190),
        (62, 191),
        (65, 194),
        (70, 193),
        (74, 194),
        (78, 195),
        (85, 198),
        (88, 201),
        (16, 191),
        (16, 193),
        (18, 194),
        (38, 195),
        (37, 199),
    ]
    for i, (x, y) in enumerate(centres):
        for j in range(12):
            u, v = np.rint(rng.normal((x, y), (1.95, 1.35))).astype(int)
            if np.min(np.linalg.norm(steps.EDGES - [u, v], axis=1)) < 5:
                continue
            if np.min(np.linalg.norm(curtain.FLIGHT[:, :2] - [u, v], axis=1)) < 5:
                continue
            row, col = v - 82, u + 150
            a, c, h = s[row, col], d[row, col], z[row, col]
            angles = np.arange(7) * (2 * np.pi / 7) + rng.uniform(-0.3, 0.3)
            shape = np.column_stack((np.cos(angles), np.sin(angles)))
            shape *= rng.uniform(0.74, 1.19, (7, 1)) * rng.uniform(
                (0.45, 0.36), (1.77, 1.09)
            )
            tilt = rng.uniform(-0.37, 0.3)

            def rim(scale, offset, height):
                return [
                    (*xy(a + p, c + q + offset), height + p * tilt + 0.23 * q)
                    for p, q in shape * scale
                ]

            top = h + rng.uniform(0.07, 0.85)
            b.loft_chain(
                f"RockCrag_Apron{i}_{j}",
                [
                    rim(1, 0, h - 4),
                    rim(1.04, -0.15, top - 0.54),
                    rim(0.93, -0.23, top - 0.19),
                    rim(0.67, 0, top),
                ],
                MAT_CRAG,
                "Terrain",
            )


def _east_promontory(b):
    """Natural rocky cliff promontory and fractured outcrops under the moved east wing.

    Extends the south-east cliff slope (TER_MainCliffCampus) organically beneath
    STR_EastConicalTower (72.63, -21.82), STR_EastGothicWing (86.80, -21.82) and
    STR_EastSpireTower (98.82, -21.82) up to Z~47..50.5 m so the fitted battered
    masonry plinths and buttresses seat directly into bedrock instead of dropping
    32 m to the valley floor.
    """
    try:
        from greybox import promoted_layout as pl
    except ImportError:
        from src.greybox import promoted_layout as pl

    rng = np.random.default_rng(77101)
    xs = np.linspace(62.0, 118.0, 29)
    ys = np.linspace(-38.0, 6.0, 23)
    gx, gy = np.meshgrid(xs, ys)
    z, _ = pl.eval_east_promontory_z(gx, gy)
    b.grid_solid("RockCrag_EastPromontory", np.dstack((gx, gy, z)), base_z=-6.0, mat=MAT_ROCK, group="Terrain")

    # Fractured inclined rock outcrops bedding into the south & east plinth toes
    outcrop_sites = [
        # Around EastConicalTower (72.6, -21.8)
        (69.5, -24.5, 48.0, 4.4, 3.8, -0.28),
        (72.5, -26.5, 47.2, 4.8, 4.0, -0.22),
        (76.0, -26.8, 47.6, 4.6, 3.8, -0.15),
        # Along EastGothicWing south cliff toe
        (80.5, -27.2, 47.0, 5.4, 4.2, -0.18),
        (86.2, -28.0, 46.6, 5.6, 4.4, -0.12),
        (91.8, -28.6, 46.4, 5.4, 4.2, 0.16),
        # Around EastSpireTower (98.8, -21.8) & east cliff drop
        (97.5, -27.2, 47.2, 5.0, 4.0, 0.24),
        (102.5, -24.0, 47.8, 5.0, 4.2, 0.32),
        (103.5, -19.0, 48.2, 4.8, 4.0, 0.28),
        (99.5, -15.0, 49.0, 4.6, 3.8, 0.18),
        # Along east flank of stepped connecting gallery
        (84.5, -11.5, 51.6, 4.4, 4.0, 0.25),
        (86.0, -4.5, 54.8, 4.6, 4.0, 0.22),
        (87.2, 2.0, 57.4, 4.4, 3.8, 0.18),
        # Lower cliff ledges beneath the south face flaring naturally into the lower slope
        (74.0, -30.5, 39.2, 6.2, 4.8, -0.20),
        (83.5, -31.8, 38.5, 6.6, 5.0, -0.14),
        (93.5, -31.5, 39.0, 6.4, 4.8, 0.22),
        (104.5, -27.5, 40.2, 5.8, 4.8, 0.30),
    ]
    for i, (cx, cy, top_z, rx, ry, dip) in enumerate(outcrop_sites):
        for j in range(3):
            ox = cx + rng.uniform(-1.6, 1.6)
            oy = cy + rng.uniform(-1.4, 1.4)
            hz = top_z + rng.uniform(-1.4, 0.8) - 1.3 * j
            a_rad = rx * rng.uniform(0.58, 0.96)
            b_rad = ry * rng.uniform(0.58, 0.96)
            ang = np.arange(8) * (2.0 * np.pi / 8.0) + rng.uniform(0, 0.4)
            shape = np.column_stack((np.cos(ang) * a_rad, np.sin(ang) * b_rad))
            shape *= rng.uniform(0.76, 1.18, (8, 1))

            def ring(sc, dy_off, dz):
                pts = shape * sc
                return [
                    (float(ox + px), float(oy + py + dy_off), float(hz + dz + dip * px + 0.16 * py))
                    for px, py in pts
                ]

            b.loft_chain(
                f"RockCrag_EastPromBed{i}_{j}",
                [
                    ring(1.42, -2.0, -12.5),
                    ring(1.22, -0.95, -4.6),
                    ring(0.98, -0.22, -1.2),
                    ring(0.66, 0.0, 0.0),
                ],
                MAT_CRAG if j % 2 else MAT_ROCK,
                "Terrain",
            )


def build(b):
    terrain._court_and_landing(b, "refined", landing_start=210.45)
    steps.build(b)
    banks.build(b)
    curtain.build(b)
    s, d = np.meshgrid(
        np.arange(-150, 149, dtype=float), np.arange(82, 291, dtype=float)
    )
    rng = np.random.default_rng(438)
    for axis in (s, d):
        axis += rng.uniform(-0.18, 0.18, s.shape) * ease((219 - d) / 8)
    z = field(s, d)
    plane = A.origin[:2] + np.stack((s, d), axis=-1) @ FRAME
    b.grid_solid("RockHill", np.dstack((plane, z)), base_z=-9)
    ledges(b)
    _outcrops(b, s, d, z)
    _dry_banks(b, s, d, z)
    _east_promontory(b)
    terraces.build(b)
    landing.build(b)
    _ravine(b, s, d, z)


def _ravine(b, s, d, z):
    """Jointed beds dipping into the cleft and debris fans below their toes."""
    rng = np.random.default_rng(14201)
    fracture = np.random.default_rng(4150)

    def slab(name, x, y, h, width, run, thickness, dip, rake, mat):
        # Break the corners of each joint. The sheared rings share a plane
        # normal so even the thin loose flakes keep their edges in order.
        shape = np.array(
            [
                (-1, -0.63),
                (-0.78, -1),
                (0.61, -1),
                (1, -0.47),
                (1, 0.72),
                (0.53, 1),
                (-0.69, 1),
                (-1, 0.54),
            ]
        ) * rng.uniform(0.85, 1.08, (8, 1))
        shape *= (width, run)
        shape[:, 1] += rake * shape[:, 0]

        def rim(scale, depth, shift, outline=shape):
            return [
                (*xy(x + u, y + v), h + dip * u + 0.18 * v - depth * thickness)
                for u, v in outline * scale + (0, shift * run)
            ]

        cap = rng.uniform(0.63, 0.88)
        if thickness > 4:
            # Divide the outer face into beds along the dip. Keep the
            # buried spine continuous so overhanging lips remain attached.
            # The strongest seams in the road cut are 15–50 winter px
            # apart at (1000,2700), about 0.4–1.3 m at this inferred depth.
            rings = [rim(0.69, 1 + 8 / thickness, 0.74), rim(0.78, 1, 0.23)]
            spacing = fracture.uniform(0.35, 1.35, fracture.integers(5, 9))
            levels = np.r_[1, 1 - spacing.cumsum() / spacing.sum()]
            for bottom, top in zip(levels, levels[1:]):
                span = bottom - top
                # Stagger joints both across strike and into the face.
                # Keep each chipped outline star-shaped about its centre.
                edge = shape * fracture.uniform(0.81, 1.16, (8, 1))
                edge[:, 0] += fracture.uniform(-0.19, 0.19) * width
                shift = fracture.uniform(-0.20, 0.06) + 0.19 * bottom
                foot = fracture.uniform(0.85, 1.11)
                rings.extend(
                    [
                        rim(foot, bottom - 0.24 * span, shift, edge),
                        rim(foot * 0.96, top + 0.15 * span, shift - 0.08, edge),
                        rim(foot * cap, top, shift + 0.06, edge),
                    ]
                )
        else:
            rings = [
                rim(0.82, 1, 0.18),
                rim(1, 0.69, 0),
                rim(0.97, 0.18, -0.09),
                rim(cap, 0, 0),
            ]
        b.loft_chain(name, rings, mat, "Terrain")

    # Winter: the long fractures fall right from (740,2430) towards
    # (1150,2900), left from (2190,2330) towards (1960,2670).
    # Depth and the continuation behind the visible edges are inferred.
    # S, D, crest Z, half strike length, dip, number of exposed courses.
    for i, (x, y, h, w, dip, count) in enumerate(
        [
            (-74, 117, 53, 5, -0.69, 3),
            (-66, 119, 53, 6, -0.92, 4),
            (-60, 121, 51, 5, -0.82, 4),
            (-58, 128, 55, 5, -0.85, 3),
            (-53, 132, 54, 5, -0.82, 3),
            (-50, 139, 54, 4, -0.86, 3),
            (-54, 146, 57, 3, -0.62, 2),
            (-36, 158, 55, 3, 0.66, 2),
            (-34, 148, 52, 4, 0.93, 3),
            (-32, 139, 48, 4, 0.97, 2),
            (-29, 144, 50, 4, 0.72, 3),
            (-24, 153, 54, 5, 0.47, 3),
            (-22, 139, 48, 4, 0.50, 2),
            # Shallower cross-beds beneath the road lip at (890,2380)
            # to (1410,2260). Their broken ends overlie the steep ribs.
            (-55, 129, 58, 4.2, 0.16, 1),
            (-52, 136, 58.5, 4.7, 0.21, 1),
            (-49, 141, 58.2, 3.4, 0.11, 1),
        ]
    ):
        for j in range(count):
            # Offset each seam across the strike, with shorter broken ends.
            split = rng.uniform(-0.56, 0.56)
            for k, (a, c) in enumerate([(-1, split), (split, 1)]):
                u = w * (a + c) / 2
                slab(
                    f"RockCrag_Fault{i}_{j}_{k}",
                    x + u,
                    y - 2.25 * j + rng.uniform(-0.65, 0.65),
                    h + dip * u - 2.9 * j + rng.uniform(-0.55, 0.55),
                    w * (c - a) * 0.56,
                    rng.uniform(2.4, 3.7),
                    rng.uniform(4.4, 6.2),
                    dip + rng.uniform(-0.13, 0.13),
                    rng.uniform(-0.4, 0.4),
                    MAT_CRAG,
                )

    # Seat the scree at actual jittered grid vertices, keeping the throat
    # open between the two deposits.
    for i, (x, y) in enumerate(
        [
            (-71, 108),
            (-62, 107),
            (-55, 112),
            (-49, 121),
            (-46, 129),
            (-36, 129),
            (-29, 132),
            (-22, 131),
            (-17, 140),
            (-54, 115),
            (-48, 125),
            (-26, 132),
            (-21, 134),
        ]
    ):
        for j in range(62):
            u, v = np.rint(rng.normal((x, y), (2.3, 2.0))).astype(int)
            row, col = v - 82, u + 150
            size = rng.uniform(0.18, 1.48) if j < 10 else rng.uniform(0.09, 0.43)
            depth = size * fracture.uniform(0.47, 1.1)
            slab(
                f"RockCrag_Talus{i}_{j}",
                s[row, col],
                d[row, col],
                z[row, col] + depth * rng.uniform(0.45, 0.88),
                size,
                size * rng.uniform(0.45, 1.07),
                depth,
                rng.uniform(-0.8, 0.8),
                rng.uniform(-0.7, 0.7),
                MAT_ROCK if j % 5 == 0 else MAT_CRAG,
            )
