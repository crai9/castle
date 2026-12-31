"""Upper North Tower window levels. The gallery door, lit chamber and cups stay fixed.

Tests on the 14-facet wall imply a second high ledge interrupted by the existing
watch chamber. The short paired openings are a separate 28-facet ring above it.
The default matches the reduced gallery. With the original U roof, pass
ridge=99.759 to edit. Only the rear window above the gallery follows this value.
"""

from math import cos, pi, radians, sin

import numpy as np

from .crown import GALLERY
from .mason3 import Store, plane
from .portals4 import NT

CENTRE = NT.centre
ALPHA = 87.83
RADIUS = NT.radius
INNER = NT.inner
JOIN = 102.372
LEDGE = 98.844
HIDDEN = (6, 7, 8)
RIDGE = GALLERY.ridge
DECOR = {"Hoods", "Keys", "Sills", "Lights", "Tracery", "Bars", "Crocks"}
SHELL = {"Shaft", "Courses", "Piers"} | DECOR


def bay_numbers(xyz, n):
    x, y = (xyz[:, :2] - CENTRE).T
    a = (np.degrees(np.arctan2(y, x)) - ALPHA + 180.0) % 360.0 - 180.0
    return np.rint(a * (n / 360.0)).astype(int)


def move(z, old, new):
    return z + np.interp(z, old, np.subtract(new, old))


def upper(z):
    return move(
        z,
        [101.512, 101.788, 102.021, 102.973, 103.725, 103.915, 104.723],
        [JOIN, 103.012, 103.245, 103.825, 104.323, 104.513, 104.723],
    )


def main(z):
    # Keep stone moulding depths at the opening springs, sills and heads.
    return move(
        z,
        [
            91.323,
            92.464,
            92.711,
            94.243,
            95.050,
            95.26,
            96.497,
            97.779,
            98.026,
            99.884,
            100.672,
            100.882,
            101.512,
        ],
        [91.323, 94.393, 94.640, 96.246, 97.053, 97.263, 98.634, 99.313, 99.560, 101.076, 101.864, 102.074, JOIN],
    )


def alley(z, ridge):
    sill, head = rear_opening(ridge)
    rise = min(0.788, 0.348 * (head - sill))
    return move(
        z,
        [
            91.323,
            92.464,
            92.711,
            94.243,
            95.050,
            95.26,
            96.497,
            97.779,
            98.026,
            99.884,
            100.672,
            100.882,
            101.512,
        ],
        [
            91.323,
            91.836,
            92.083,
            93.377,
            94.080,
            94.290,
            96.497,
            sill - 0.247,
            sill,
            head - rise,
            head,
            head + 0.210,
            JOIN,
        ],
    )


def rear_opening(ridge=RIDGE):
    sill = max(98.026, ridge + 0.425)
    head = min(sill + 2.646, 101.864)
    assert head - sill >= 1.60
    return sill, head


def narrow(v, mask, j):
    # Tuck the jamb clear of the flanker or gallery shoulder. Tangential shift only.
    _, t = plane(radians(ALPHA + j * 360 / 14))
    x = (v[mask, :2] - CENTRE) @ t
    shift, scale = {-2: (0.485, 0.645), -5: (0.285, 0.81), -7: (-0.285, 0.81)}[j]
    v[mask, :2] += (shift + (scale - 1.0) * x)[:, None] * t


def shaft(v, z, mask, blind, abutment, ridge):
    # Locate complete portal rings in both original Q and post-door arrays.
    start = int(np.flatnonzero(z > 91.324)[0]) - 1
    stop = int(np.flatnonzero(z > 104.724)[0])
    assert stop - start == 2336 and abs(z[start] - 91.323) < 0.0001
    index = start
    for floor in (3, 4):
        for sector in range(14):
            j = (sector + 7) % 14 - 7
            active = abs(cos(radians(ALPHA + j * 360.0 / 14))) < 0.859
            size = 52 if active else 8
            sel = slice(index, index + size)
            if abs(j) in (1, 2):
                v[sel, 2] = main(z[sel])
            elif j == -6:
                v[sel, 2] = alley(z[sel], ridge)
            elif floor == 4:
                v[sel, 2] = np.where(z[sel] > 101.511, JOIN, z[sel])
            if j in (-2, -5, -7) and abutment:
                assert size == 52
                narrow(v, slice(index + 13, index + 39), j)
            index += size
    assert index == start + 1104
    for j in range(28):
        sel = slice(index, index + 44)
        assert abs(z[index] - 101.512) < 0.0001
        v[sel, 2] = upper(z[sel])
        if blind and j in HIDDEN:
            mask[sel] = False
        index += 44
    assert index == stop


def edit(k, xyz, grey=False, *, blind=True, abutment=True, ridge=RIDGE):
    if not k.startswith("R3_S04_"):
        return xyz, None, k
    kind = k[7:]
    if kind not in SHELL:
        return xyz, None, k
    v = xyz.astype(float).copy()
    z = xyz[:, 2].astype(float)
    keep = np.ones(len(v), bool)
    if kind == "Shaft":
        shaft(v, z, keep, blind, abutment, ridge)
    elif kind == "Courses":
        band = (z > 101.4) & (z < 101.73)
        v[band, 2] += JOIN - 101.512
    elif kind == "Piers":
        cap = (z > 101.0) & (z < 101.51)
        middle = (z > 97.7) & (z < 98.1)
        front = np.isin(bay_numbers(xyz, 28), (-5, -3, -1, 1, 3, 5))
        v[cap & front, 2] += JOIN - 101.512
        v[middle & front, 2] += LEDGE - 0.113 - 97.723
    else:
        number = bay_numbers(xyz, 14)
        number[number == 7] = -7
        mid = (z > 92.25) & (z < 101.18)
        core = mid & np.isin(number, (-2, -1, 1, 2))
        v[core, 2] = main(z[core])
        rear = mid & (number == -6)
        v[rear, 2] = alley(z[rear], ridge)
        if abutment:
            for j in (-2, -5, -7):
                narrow(v, mid & (number == j), j)
        short = (z > 101.75) & (z < 104.35)
        v[short, 2] = upper(z[short])
        if blind:
            keep[short & np.isin(bay_numbers(xyz, 28), HIDDEN)] = False
    return v, None if np.all(keep) else keep, k


def zband(b, j, x0, x1, z, h, rin, rout, material):
    # Crop the centre face short of the lit chamber. The string returns
    # onto the adjacent pier face instead of passing through the opening.
    a = radians(ALPHA + j * 360.0 / 14)
    u, t = plane(a)
    pts = []
    for r, x in [(rin, x0), (rout, x0), (rout, x1), (rin, x1)]:
        lateral = x if x is not None else (-1.0 if len(pts) < 2 else 1.0) * r * sin(pi / 14)
        pts.append(CENTRE + u * r * cos(pi / 14) + t * lateral)
    b.layers("String", material, [np.c_[pts, np.full(4, q)] for q in (z, h)], decor=True)


def build(grey=False, *, blind=True, abutment=True, ridge=RIDGE):
    b = Store(grey).select("S04_Return")
    if blind:
        # These three attic windows opened directly into the attached DS shell.
        for j in HIDDEN:
            a = radians(ALPHA + j * 360.0 / 28)
            u, t = plane(a)
            pts = [
                CENTRE + u * r * cos(pi / 28) + t * q * r * sin(pi / 28)
                for r, q in ((INNER, -1), (RADIUS + 0.058, -1), (RADIUS + 0.058, 1), (INNER, 1))
            ]
            b.layers("Shaft", "wall", [np.c_[pts, np.full(4, z)] for z in (JOIN, 104.723)])
    if not grey:
        for j, x0, x1 in [
            (-2, -0.527, None),
            (-1, None, None),
            (0, None, -0.92),
            (0, 0.92, None),
            (1, None, None),
            (2, None, None),
        ]:
            zband(b, j, x0, x1, LEDGE - 0.083, LEDGE + 0.073, RADIUS - 0.065, RADIUS + 0.180, "trim")
            zband(b, j, x0, x1, LEDGE + 0.073, LEDGE + 0.151, RADIUS - 0.032, RADIUS + 0.233, "coping")
    return b if b.data else None
