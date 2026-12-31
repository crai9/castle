"""A continuous, hollow, walkable gallery, driven by measured sockets and four independent views.
Components span arc length s and a signed distance y (+ toward the garden)."""

import math

import numpy as np

from . import crown
from .axis import sw
from .mason3 import Store, pi, portal
from .panes11 import pane
from .portals4 import HALF as D
from .portals4 import Z

I = D - 0.75
L = sw.L
BEDS = ("STR_RearHighGallery_NorthBed", "STR_RearHighGallery_IvyBed", "STR_RearHighGallery_CentralBed")


class Curved(Store):
    def __init__(self, grey, model=sw):
        super().__init__(grey)
        self.path = model

    def add(self, l, m, v, f, decor=False):
        if self.grey and decor:
            return
        x = np.asarray(v, float).reshape(-1, 3)
        assert x[:, 0].min() > -0.001 and x[:, 0].max() < L + 0.001, (self.tag, l, x[:, 0].min(), x[:, 0].max())
        super().add(l, m, self.path.bend(x), f, decor)

    def strip(self, l, m, a, c, y1, y2, lo, hi, decor=False):
        assert hi > lo and a < c and y2 > y1
        if self.grey and decor:
            return
        self.layers(
            l,
            m,
            [
                [[x, y1, lo], [x, y2, lo], [x, y2, hi], [x, y1, hi]]
                for x in np.linspace(a, c, 1 + math.ceil((c - a) / 0.52))
            ],
            decor=decor,
        )

    def core(self, i):
        k = BEDS[1 if i == 0 else 0 if i >= 4 else 2]
        self.tag = "R4_Bed" + str(i)
        return k

    def finish(self, k):
        self.data[k].extend(self.data.pop(self.tag + "_Bed"))


def barrel(b, l, r, low, peak, top, spring):
    # Extrude the real diminishing intrados between faces. The dressed voussoirs follow the same curve.
    th = np.linspace(-pi * 0.5, pi * 0.5, 33)
    x = (l + r) / 2 + (r - l) / 2 * np.sin(th)
    zz = spring + (peak - spring) * np.cos(th)
    b.layers(
        "Bed", "wall", [[[s, y, h] for y, h in [(-D, z), (D, z), (D, top), (-D, top)]] for s, z in zip(x, zz)]
    )
    if b.grey:
        return
    name = b.tag
    b.tag = "R4_Curve"
    for sign in (-1, 1):
        for j in range(32):

            def band(i, t):
                a = th[i] + t
                end = abs(np.sin(a)) > 0.98
                st = (r - l) * 0.5 * np.sin(a) + (l + r) * 0.5
                z = spring + (peak - spring) * np.cos(a)
                u = 0.333 * np.sin(a)
                h = 0.325 * np.cos(a)
                return [
                    [st + u * k, sign * (D + dy), z + h * k]
                    for dy, k in [(-0.04, 0), (0.07, 0), (0.112, 1), (-0.04, 1)]
                ]

            b.layers(
                "Voussoir", "trim" if j % 5 else "coping", [band(j, 0.00135), band(j + 1, -0.00135)], decor=True
            )
        b.strip(
            "Drip",
            "coping",
            l,
            r,
            D - 0.02 if sign == 1 else -D - 0.13,
            D + 0.13 if sign == 1 else -D + 0.02,
            top - 0.11,
            top + 0.02,
            True,
        )
    b.tag = name


# Upper chords follow the first two night arches. The lamp gallery and retaining stair pass UNDER separate spans.
piers = [10.05, 19.84, 29.04, 36.93, 46.07]


def feet(b):
    for i, s in enumerate(piers):
        k = b.core(i)
        z = 54.80
        b.strip("Bed", "dark", s - 0.84, s + 0.84, -D, D, z, 65.44)
        b.strip("Bed", "wall", s - 0.84, s + 0.84, -D, D, 65.44, 79.665)
        b.finish(k)
        b.tag = "R4_Curve"
        for w, h, y, r in [
            (62.61, 0.27, 0.12, 0.11),
            (66.72, 0.17, 0.118, 0.113),
            (67.37, 0.195, 0.14, 0.123),
            (71.80, 0.22, 0.18, 0.15),
            (75.43, 0.12, 0.11, 0.09),
            (75.78, 0.25, 0.13, 0.10),
            (76.22, 0.21, 0.195, 0.175),
        ]:
            b.strip(
                "Course",
                "coping" if h < 0.22 else "trim",
                s - 0.84 - r,
                s + 0.84 + r,
                -D - y,
                D + y,
                w,
                w + h,
                True,
            )
        for sign in (-1, 1):
            for dx in [-0.565, 0.565]:
                b.block("Pilaster", "wall", [s + dx, sign * (D + 0.09)], 62.05, 75.4, 0.225, 0.3, 0, True)
                b.block(
                    "Capital",
                    "trim",
                    [s + dx, sign * (D + 0.09)],
                    75.39,
                    75.68,
                    0.39,
                    0.44,
                    0,
                    True,
                    top=(1.1, 1.1),
                )
    for i, (l, r) in enumerate(zip([0] + [x + 0.829 for x in piers], [x - 0.829 for x in piers] + [L])):
        k = b.core(i)
        if i == 5:
            # Tall north seat against an open, narrower socket.
            b.strip("Bed", "wall", l, r, -D, D, 77.24, 79.655)
        else:
            if i == 0:
                b.strip("Bed", "wall", 0, 0.351, -D, D, 76.59, 79.659)
            barrel(b, l + 0.35 if i == 0 else l, r, 0, 79.532, 79.656, [76.60, 75.57, 75.5, 75.87, 77.181][i])
        if i in (1, 2, 3):
            barrel(b, l, r, 1, 71.36, 71.955, 67.69)
            b.strip("Bed", "stone", l, r, -D, D, 71.94, 72.16)
            for side in (-1.0, 1.0):
                y = side * (D - 0.157)
                b.strip("Bed", "wall", l, r, y - 0.16, y + 0.16, 72.15, 72.52)
                b.strip("Bed", "coping", l, r, y - 0.197, y + 0.197, 73.153, 73.292)
                for x in np.linspace(l + 0.12, r - 0.12, 1 + math.ceil((r - l) / 0.37)):
                    b.block("Bed", "trim", [x, y], 72.50, 73.173, 0.137, 0.176)
        b.finish(k)


# Seventeen radial planes. Small bays diminish toward the turn because the end drum masks the last ones.
planes = np.array(
    [
        0.09,
        3.212,
        6.878,
        10.045,
        13.61,
        16.60,
        19.965,
        22.90,
        25.95,
        28.44,
        31.68,
        34.69,
        37.66,
        40.7,
        43.86,
        46.8,
        L - 0.19,
    ]
)


def lights(b, dress):
    for start, end, H in [(0, planes[3], True), (planes[3], L, False)]:
        bands = (
            [(79.64, Z), (85.824, 86.145), (89.419, 89.747), (94.49, 94.837)]
            if H
            else [(79.64, Z), (85.689, 85.979), (90.244, 90.533)]
        )
        b.tag = "R4_IvyGallery" if H else "R4_Curve"
        for ix, (z0, z1) in enumerate(bands):
            b.strip("Walk", "stone", start, end, -I - 0.11, I + 0.11, z0, z1)
            for f in (-1, 1):
                b.strip(
                    "Ribbon",
                    "trim",
                    start,
                    end,
                    min(f * (D + 0.122), f * 1.76),
                    max(f * (D + 0.122), f * 1.76),
                    z0,
                    z0 + 0.188,
                )
                b.strip(
                    "Drip",
                    "coping",
                    start,
                    end,
                    min(f * (D + 0.16), f * 2.51),
                    max(f * (D + 0.16), f * 2.51),
                    z0 + 0.045,
                    z0 + 0.094,
                    True,
                )
                x0, x1 = (0, planes[0]) if H else (L - 0.19, L)
                b.block(
                    "Anta",
                    "wall",
                    [(x0 + x1) / 2, f * (D + I) / 2],
                    z0 + 0.173,
                    bands[ix + 1][0] + 0.007 if ix + 1 < len(bands) else bands[-1][1] + 0.003,
                    x1 - x0,
                    D - I,
                )
        for sign in [-1, 1]:
            x = planes[3] + (0.003 if H else 0.0)
            if H:
                b.block("Buttress", "wall", [x, sign * (D + 0.142)], 79.651, 94.625, 0.565, 0.334)
                for h in [79.94, 85.931, 89.532, 94.56]:
                    b.block(
                        "Offset",
                        "coping",
                        [x, sign * (D + 0.176)],
                        h - 0.076,
                        h + 0.066,
                        0.635,
                        0.436,
                        decor=True,
                    )
        # The second and third floors stop at the bay return. The ground floor passes through.
        if H:
            b.block("Party", "wall", [planes[3], 0], 85.685, 94.56, 0.31, 2 * I)
    for j, (x0, x1) in enumerate(zip(planes, planes[1:])):
        x = (x0 + x1) * 0.5
        w = x1 - x0
        ivy = j <= 2
        b.tag = "R4_IvyGallery" if ivy else ("R4_Curve" if j < 12 else "R4_Keep")
        # The first three bays close to the oriel use the measured blind–glass–blind rhythm.
        bands = (
            [(79.828, 85.836, 81.486, 85.588), (86.007, 89.425, 86.258, 89.176), (89.594, 94.507, 89.822, 94.096)]
            if ivy
            else [(79.828, 85.698, 81.286, 85.410), (85.877, 90.252, 86.158, 89.994)]
        )
        for level, (z, h, sill, crown) in enumerate(bands):
            for side in (-1, 1):
                ang = side * pi / 2
                point = [x, 0]
                width = min(2.52 if ivy else 2.165, w - 0.42)
                if j == 3:
                    width = 2.35
                rise = width * 0.508
                spring = crown - rise
                blind = side < 0 and (
                    (ivy and j != 1 and level > 0) or (j >= 3 and level == 2) or (j in (5, 9, 13) and level < 2)
                )
                special = dress and ivy and side < 0 and not blind
                tint = "azure" if ivy else "leaded"
                portal(
                    b,
                    "Wall",
                    point,
                    ang,
                    I,
                    D,
                    w / 2,
                    w / 2,
                    z,
                    h,
                    sill,
                    spring,
                    rise,
                    width,
                    shape=0.057,
                    glass=None if special or blind else tint,
                    windows=3,
                    ns=14 if ivy else 10,
                    deco=2,
                    relief=0.151,
                    splay=0.036,
                )
                if special:
                    pane(b, point, ang, I, D, width, sill, spring, rise, 0.057, 18, tint, 0.036, 0.223, 0.159, 4)
                if blind:
                    b.block("Blind", "wall", [x, side * (I + 0.17)], z + 0.025, h - 0.028, w - 0.092, 0.365)
                    b.block(
                        "Spring",
                        "trim",
                        [x, side * (I + 0.396)],
                        spring - 0.077,
                        spring + 0.061,
                        width + 0.087,
                        0.16,
                        0,
                        True,
                    )
                if b.grey:
                    continue
                for sign in (-1, 1):
                    cx = x + sign * (width / 2 + 0.106)
                    b.cyl("Shaft", "trim", [cx, side * (D + 0.045)], sill - 0.043, spring, 0.081, N=8, decor=True)
                    b.block(
                        "Capital",
                        "coping",
                        [cx, side * (D + 0.045)],
                        spring - 0.069,
                        spring + 0.071,
                        0.231,
                        0.238,
                        0,
                        True,
                    )
                if j % 3 == 0 and j > 0:
                    b.block(
                        "Respond", "trim", [x0, side * (D + 0.101)], z - 0.011, h + 0.026, 0.233, 0.238, 0, True
                    )


def build(grey=False, dress=True):
    b = Curved(grey)
    feet(b)
    lights(b, dress)
    crown.crown(b, step=planes[3])
    return b
