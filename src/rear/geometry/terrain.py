"""Rear relief in the horizontal S,D frame of A. Heights and runs in metres."""

import numpy as np

from . import banks, curtain, landing, steps, terraces
from ..mass import A, FRAME, xy
from ..upper import terrain
from ..upper.common import MAT_CRAG, MAT_ROCK
from ..approach.road import ROAD_CENTRELINE
from ..foreground.descent import LOWER_FLIGHT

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
    # Earth tapers into the blind north edge of the inherited east plateau.
    z = np.maximum(
        z,
        63.86
        - 1.6 * np.maximum(0, 216 - d)
        - np.maximum(0, -130 - s) * 2.3
        - np.maximum(0, d - 234) * 1.7
        - np.maximum(0, s + 102) * 1.25,
    )
    x, y = np.moveaxis(A.origin[:2] + np.stack((s, d), axis=-1) @ FRAME, -1, 0)
    z = np.maximum(
        z,
        64.09
        - 1.32 * np.maximum(0, np.maximum(x - 133, y - 54))
        - 2 * np.maximum(0, 99 - x)
        - 2 * np.maximum(0, 9 - y),
    )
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

    def cut(mask, height):
        z[mask] = np.minimum(z[mask], np.broadcast_to(height, z.shape)[mask])

    for path, width in [
        (ROAD_CENTRELINE, 4.0),
        (LOWER_FLIGHT, 3.5),
        (curtain.FLIGHT, 2.7),
    ]:
        for x, y, h in path:
            cut((s - x) ** 2 + (d - y) ** 2 < width**2, h - 0.38)
    cut((s > 81) & (d > 168) & (d < 177), 48.45)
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
    return np.maximum(-8, z)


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
    terraces.build(b)
    landing.build(b)
