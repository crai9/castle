"""Measured Ivy Turret and North Tower, including both gallery doorways.

The two stores use identical wall and opening dimensions. Gallery spans and
their bearing piers are supplied by the curve generator. Dimensions in metres.
"""

from math import cos, pi, radians, sin, tan

import numpy as np

from . import north_levels, portals4
from .mason3 import (
    Store,
    arch,
    brackets,
    plane,
    polygon_roof,
    portal,
    tooth,
    towerwall,
    xyz,
)
from .panes11 import pane
from .portals4 import IV, NT


def foot(b, p, r, z, h, n, phi, step=0.36):
    b.axial(
        "Foot",
        "dark",
        p,
        [(z, r + step + 0.14), (h - 1.15, r + step), (h - 0.36, r + 0.17), (h - 0.14, r + 0.17), (h, r)],
        n,
        phi,
    )
    b.band("Skirt", "trim", p, h - 0.39, h - 0.17, r + 0.13, r + 0.26, n, phi, True)


# Measurements of the octagonal oriel. The 12-sided lower drum is shared
# with the radial doorway cutter. Both window rows use the same reveal.
_ORIEL = 4.816885122071066
_HALF_BAY = 0.26023108149995167
_WINDOW_WIDTH = 1.586955267102013
_RAISE = 0.027224502677563944
_FACE = radians(77.92139612719467)


def _oriel_row(b, z, h, sill, span):
    centre, phi, r = IV.centre, _FACE, _ORIEL
    alpha, sector, ri, w = _HALF_BAY, pi / 4, 3.80, _WINDOW_WIDTH
    outside, inside = r * cos(alpha), ri * cos(alpha)
    spring = sill + span - 0.837
    for j in range(8):
        a = phi + j * sector
        u, t = plane(a)
        portal(
            b,
            "Shaft",
            centre,
            a,
            inside,
            outside,
            r * sin(alpha),
            ri * sin(alpha),
            z,
            h,
            sill,
            spring,
            0.837,
            w,
            shape=0.322,
            glass=None,
            deco=0,
            ns=16,
            windows=2,
            splay=0.045,
            relief=0.111,
        )
        for k in range(4):
            p0 = a + alpha + (sector - 2 * alpha) * k / 4
            p1 = p0 + (sector - 2 * alpha) / 4
            left = plane(p0)[0]
            q = plane(p1)[0]
            points = [centre + left * ri, centre + left * r, centre + q * r, centre + q * ri]
            b.layers("Shaft", "wall", [np.c_[points, np.full(4, lev)] for lev in (z, h)])
        if b.grey:
            continue
        pane(
            b,
            centre,
            a,
            inside,
            outside,
            w,
            sill,
            spring,
            0.837,
            0.322,
            16,
            "lanternLight" if j == 7 and sill > 94 else "roseGrey",
            0.045,
            0.153,
            0.192,
            2,
        )

        # Chamfered orders, reeded stop and inclined sill.
        def layer(off, dep):
            xz = arch(0.5 * w + off, sill - off, spring, 0.837 + off, 0.29, 16)
            return np.c_[centre + (outside + dep) * u + xz[:, 0, None] * t, xz[:, 1]]

        for lo, hi, a0, a1, mat in [
            (-0.015, 0.048, -0.01, 0.038, "trim"),
            (0.048, 0.086, 0.006, 0.103, "coping"),
            (0.086, 0.14, 0.006, 0.067, "trim"),
            (0.14, 0.186, -0.012, 0.021, "trim"),
        ]:
            b.frame("Hoods", mat, [layer(lo, a0), layer(hi, a0)], [layer(lo, a1), layer(hi, a1)], True)
        b.frieze(
            "Sills",
            "coping",
            [(-0.26, sill - 0.34), (0.38, sill - 0.23), (0.39, sill - 0.07), (-0.26, sill - 0.021)],
            centre + u * outside,
            a - pi / 2,
            -w / 2 - 0.219,
            w / 2 + 0.219,
            True,
        )
        for j0 in [-1, 1]:
            p = centre + u * (outside + 0.082) + t * (w * 0.5 + 0.055) * j0
            b.rod("Colonettes", "trim", xyz(p, sill - 0.04), xyz(p, spring + 0.024), 0.051, n=8)
            b.block("Key", "coping", p, spring - 0.08, spring + 0.038, 0.133, 0.153, a, True)


def _ivy(b):
    centre, phi, r = IV.centre, _FACE, _ORIEL
    ri, sector, dz = 3.80, pi / 4, _RAISE
    tip = 115.568
    e = tip - 15.389
    b.select("Range")
    foot(b, centre, IV.radius, 53.0, 67.2, 24, phi - pi / 24)
    towerwall(
        b,
        centre,
        IV.radius,
        IV.inner,
        IV.n,
        phi,
        67.2,
        88.12,
        [
            # The abutting gable occupies the bottom of the tenth opening.
            (68, 73.14, 1.16, 68.55, 71.5, 0.91, 0.64, 2, dict(deco=2, splay=0.075, use=lambda j: j != 9)),
            (74, 78.9, 1.31, 74.7, 77.05, 0.96, 0.53, 2, dict(deco=2, splay=0.075)),
            (79.15, 83.31, 1.33, 79.7, 81.96, 0.95, 0.44, 2, dict(deco=2, splay=0.075)),
            (83.68, 87.83, 1.34, 84.14, 86.56, 0.87, 0.30, 2, dict(deco=2, splay=0.075)),
        ],
    )
    for z in [68.0, 73.37, 78.95, 83.38]:
        b.band("Girdle", "trim", centre, z - 0.14, z, 4.27, 4.53, 48, phi, True)
    b.axial(
        "Haunch",
        "wall",
        centre,
        [
            (88.12, 3.42),
            (88.12, 4.4),
            (88.49, 4.46),
            (88.77, 4.66),
            (88.91, r + 0.041),
            (89.06 + dz, r + 0.041),
            (89.06 + dz, ri),
        ],
        48,
        phi,
        True,
    )
    b.band("Girdle", "trim", centre, 88.92, 89.087 + dz, r - 0.06, r + 0.113, 64, phi, True)
    b.band("Girdle", "coping", centre, 89.087 + dz, 89.15 + dz, r - 0.06, r + 0.127, 64, phi, True)
    # Narrow arcaded frieze beneath the overhang. A moulding rounds into the spring of each arch.
    if not b.grey:
        for j in range(50):
            a = phi + j * pi / 25
            u, t = plane(a)
            outer = r + 0.026
            hw = outer * tan(pi / 50)
            arch0 = np.linspace(0.0, pi, 9)
            xx = 0.187 * np.cos(arch0)
            zz = 88.559 + 0.243 * np.sin(arch0)
            for s in [-1.0, 1.0]:
                pos = centre + u * 4.587 + t * s * (0.187 + hw) * 0.5
                b.block(
                    "Console", "trim", pos, 88.064, 88.561, 0.528, hw - 0.187 + 0.003, a, True, top=(1.0, 1.02)
                )
            for i in range(8):
                p = [(xx[i + 1], zz[i + 1]), (xx[i], zz[i]), (xx[i], 88.94), (xx[i + 1], 88.94)]
                b.frieze("Console", "trim", p, centre, a, 4.406, outer, True)
            for s in [-1.0, 1.0]:
                b.block(
                    "Console",
                    "trim",
                    centre + u * 4.597 + t * s * (0.187 + hw) * 0.5,
                    88.558,
                    88.94,
                    0.508,
                    hw - 0.187 + 0.003,
                    a,
                    True,
                )
    _oriel_row(b, 89.06 + dz, 93.78, 90.06129812804778 + dz, 2.807382289246287)
    _oriel_row(b, 93.78, 98.4, 94.61339895326061 + dz, 2.7953171931624565)
    if not b.grey:
        for j in range(8):
            a = phi + j * sector
            for lev in [91.69, 96.18]:
                for k in range(8):
                    p0 = a + 0.2025 + (sector - 0.405) * (k + 0.5) / 8
                    u = plane(p0)[0]
                    wid = r * (sector - 0.405) / 8
                    b.block(
                        "BeltReturns",
                        "trim",
                        centre + u * (r - 0.016),
                        lev,
                        lev + 0.086,
                        0.146,
                        wid + 0.017,
                        p0,
                        True,
                    )
                    b.block(
                        "BeltReturns",
                        "coping",
                        centre + u * (r + 0.014),
                        lev + 0.086,
                        lev + 0.137,
                        0.166,
                        wid + 0.022,
                        p0,
                        True,
                    )
    b.band("Girth", "wall", centre, 98.4, e - 0.58, ri, r, 48, phi)
    b.cyl("Table", "trim", centre, e - 0.58, e - 0.34, r, r + 0.3, 48, phi)
    b.cyl("Table", "wall", centre, e - 0.34, e, r + 0.3, r + 0.29, 48, phi)
    brackets(b, centre, r - 0.06, e - 0.58, 0.39, 32, phi, 0.62, 0.31)
    polygon_roof(b, centre, e, tip, 10.629 * 0.5, 8, phi - pi / 8, "sweep", spike=0.59)


# Each of the five dormers cuts one or two adjacent faces of the 12-sided cone.
# The triangle indices preserve the reviewed seams on those faces. Local vertices
# are sorted first by height, then left to right, including each opening's rim.
_PLAIN = ((0, 1, 3), (3, 2, 0))
_FACE_TRIANGLES = (
    ((8, 7, 6), (6, 5, 8), (1, 3, 2), (4, 6, 7), (0, 1, 2), (0, 4, 7), (0, 2, 4)),
    ((1, 7, 4), (2, 0, 3), (6, 5, 7), (1, 3, 0), (4, 7, 5), (4, 3, 1)),
    ((4, 5, 6), (1, 3, 2), (7, 6, 5), (1, 2, 0), (0, 4, 6), (4, 0, 2)),
    ((1, 8, 4), (2, 0, 3), (7, 5, 6), (1, 3, 0), (7, 6, 8), (4, 3, 1), (4, 8, 6)),
    _PLAIN,
    ((9, 8, 7), (7, 6, 9), (1, 4, 3), (5, 7, 8), (1, 3, 2), (0, 5, 8), (0, 1, 2), (2, 5, 0)),
    ((2, 0, 1), (5, 4, 6), (1, 6, 3), (3, 2, 1), (3, 6, 4)),
    ((7, 6, 5), (4, 5, 6), (1, 3, 2), (0, 4, 6), (0, 1, 2), (2, 4, 0)),
    ((1, 8, 4), (2, 0, 3), (7, 5, 6), (1, 3, 0), (7, 6, 8), (4, 3, 1), (4, 8, 6)),
    _PLAIN,
    ((1, 8, 5), (2, 0, 3), (0, 2, 4), (1, 3, 0), (7, 0, 4), (5, 3, 1), (7, 4, 6), (5, 8, 6), (7, 6, 8)),
    _PLAIN,
)
_BASE = 112.028
_TOP = 130.664
_RADIUS = 8.882 * 0.868
_SHOE = 118.482
_SLOPE = 0.912
_PEAK = 121.335
_DORMERS = np.deg2rad(18.8 + np.arange(5) * 72)


def _rim(corners, halfplanes):
    """Clip a planar roof face to the dormer's five sides, in tangent and Z."""
    points = corners
    for row in range(5):
        height = halfplanes(points)[:, row]
        keep = []
        for j, point in enumerate(points):
            before, after = height[j - 1], height[j]
            if before * after < 0:
                keep.append(points[j - 1] + (point - points[j - 1]) * before / (before - after))
            if after >= 0:
                keep.append(point)
        if not keep:
            return []
        points = np.array(keep)
    return list(points)


def _exposed(start, end, halfplanes):
    """Yield the exposed segments of a seam or slate course beside a dormer."""
    low, high = 0.0, 1.0
    da, db = halfplanes(np.array([start, end]))
    for a, b in zip(da, db):
        if a < 0 and b < 0:
            yield start, end
            return
        if a < 0:
            low = max(low, a / (a - b))
        elif b < 0:
            high = min(high, a / (a - b))
    if low >= high:
        yield start, end
    else:
        if low > 0:
            yield start, start + low * (end - start)
        if high < 1:
            yield start + high * (end - start), end


def _facet(b, index, faces):
    """One roof panel. The nearest dormer is the only one that can intersect it."""
    normal, tangent = plane((index + 0.25) * pi / 6)
    nearest = _DORMERS[np.argmax([normal @ plane(a)[0] for a in _DORMERS])]
    across = plane(nearest)[1]

    def offset(points):
        s, z = points.T
        r = _RADIUS + (0.09 - _RADIUS) * (z - _BASE) / (_TOP - _BASE)
        return normal * (r * cos(pi / 12))[:, None] + tangent * s[:, None]

    def halfplanes(points):
        w = offset(points) @ across
        z = points[:, 1]
        ridge = _PEAK - 0.126 - z
        return np.c_[z - _SHOE, 0.735 + w, 0.735 - w, ridge + _SLOPE * w, ridge - _SLOPE * w]

    def world(points):
        return np.c_[NT.centre + offset(points), points[:, 1]]

    x, y = _RADIUS * sin(pi / 12), 0.09 * sin(pi / 12)
    corners = np.array([[-x, _BASE], [x, _BASE], [y, _TOP], [-y, _TOP]])
    local = [*corners, *_rim(corners, halfplanes)]
    local.sort(key=lambda p: (round(p[1], 7), p[0]))
    assert len(local) == max(max(f) for f in faces) + 1
    if not b.grey:
        for segment in _exposed(corners[1] - [0.00001, 0], corners[2] - [0.00001, 0], halfplanes):
            if np.linalg.norm(segment[1] - segment[0]) >= 0.075:
                b.rod("Ridges", "lead", *world(np.array(segment)), 0.048, 0.035, 7)
        for z in np.arange(_BASE + 0.331, _TOP - 0.664, 0.326):
            half = x + (y - x) * (z - _BASE) / (_TOP - _BASE)
            for segment in _exposed(np.array([-half, z]), np.array([half, z]), halfplanes):
                if segment[1][0] - segment[0][0] >= 0.085:
                    b.rod("SlateCourses", "slate", *world(np.array(segment)), 0.024, None, 5)
    return world(np.array(local))[list(faces)]


def _roof(b):
    # Weld shared seam vertices, then join the two skins around every free edge.
    vertices, indices, outside, edges = [], {}, [], {}
    for i, faces in enumerate(_FACE_TRIANGLES):
        for tri in _facet(b, i, faces):
            face = []
            for v in tri:
                key = tuple(np.round(v, 5))
                if key not in indices:
                    indices[key] = len(vertices)
                    vertices.append(v)
                face.append(indices[key])
            outside.append(face)
            for a, c in zip(face, face[1:] + face[:1]):
                assert (a, c) not in edges
                edges[a, c] = None
    n = len(vertices)
    inside = np.array(vertices)
    inside[:, :2] = NT.centre + (inside[:, :2] - NT.centre) * 0.978
    triangles = outside + [[a + n, c + n, d + n] for a, d, c in outside]
    for a, c in edges:
        if (c, a) not in edges:
            triangles.extend([[a, c + n, c], [a, a + n, c + n]])
    b.add("Roof", "slate", np.vstack([vertices, inside]), triangles)


def _dormers(b):
    r, peak, shoe, slope = 4.79, _PEAK, _SHOE, _SLOPE
    # Align the timber sill with the slot. The seat returns from the projecting slate to the mullion.
    z = peak - 1.03
    for ang in _DORMERS:
        u, t = plane(ang)
        p = NT.centre
        face = r - 0.139

        def pt(v, x, h):
            return xyz(p + u * v + t * x, h)

        portal(
            b,
            "Dormer",
            p,
            ang,
            face - 0.578,
            face,
            0.848,
            0.848,
            shoe - 0.168,
            z + 0.04,
            shoe + 0.329,
            z - 0.796,
            0.721,
            0.966,
            "trim",
            0.69,
            "recess",
            1,
            ns=10,
            relief=0.113,
            trim="metal",
            splay=0.042,
        )
        b.frieze(
            "Gable",
            "trim",
            [(-0.876, z - 0.053), (0.876, z - 0.053), (0.0, peak - 0.112)],
            p,
            ang,
            face - 0.732,
            face + 0.044,
        )
        for sign in (-1.0, 1.0):
            # Side walls return into the cone around the opening.
            b.layers(
                "Cheeks",
                "dark",
                [
                    [
                        pt(d, sign * y, h)
                        for d, h in [
                            (face - 1.155, shoe - 0.076),
                            (face + 0.489, shoe - 0.076),
                            (face - 0.006, z + 0.035),
                            (face - 1.155, z + 0.035),
                        ]
                    ]
                    for y in [0.721, 0.893]
                ],
            )
            maxrun = 1.122
            fall = maxrun * slope
            b.frieze(
                "DormerRoof",
                "slate",
                [
                    (0, peak - 0.142),
                    (sign * maxrun, peak - 0.142 - fall),
                    (sign * maxrun, peak - fall),
                    (0, peak),
                ],
                p,
                ang,
                3.588,
                r,
            )
            b.rod(
                "Flashings",
                "lead",
                pt(r, 0.0, peak - 0.113),
                pt(r, sign * maxrun, peak - 0.134 - fall),
                0.049,
                n=7,
            )
            b.rod(
                "Flashings",
                "lead",
                pt(r, sign * maxrun, peak - 0.142 - fall),
                pt(3.934, sign * maxrun, peak - 0.142 - fall),
                0.056,
                n=7,
            )
            # A broad drip covers the pitched cheek roof.
            for j in range(4):
                f = (j + 0.5) * 0.24
                b.rod(
                    "SlateRibs",
                    "slate",
                    pt(r - 0.01, sign * f, peak - slope * f),
                    pt(3.667, sign * f, peak - slope * f),
                    0.028,
                    n=5,
                )
        b.rod("Flashings", "lead", pt(r, 0, peak), pt(3.598, 0, peak), 0.058, n=7)
        b.layers(
            "Saddle",
            "lead",
            [
                [
                    pt(s, x, h)
                    for s, h in [
                        (face - 0.189, shoe - 0.182),
                        (5.282, shoe - 0.262),
                        (5.282, shoe - 0.099),
                        (face - 0.189, shoe + 0.224),
                    ]
                ]
                for x in (-0.946, 0.946)
            ],
        )
        b.block("Sills", "trim", p + u * (face - 0.055), shoe + 0.129, shoe + 0.297, 0.526, 1.423, ang, True)
        b.block("Mullions", "iron", p + u * (face - 0.169), shoe + 0.312, z - 0.236, 0.072, 0.047, ang, True)
        for h in [shoe + 0.584, shoe + 1.051]:
            b.block("Bars", "iron", p + u * (face - 0.154), h, h + 0.029, 0.052, 1.018, ang, True)


def _north(b):
    b.select("S04")
    p, r, ri = NT.centre, NT.radius, NT.inner
    A = 8.882
    face = radians(north_levels.ALPHA)
    n = NT.n
    phi = face - pi / n
    foot(b, p, r, 53.0, 77.0, 24, pi / 2 - pi / 24)
    if not b.grey:
        tip, spike = 131.764, 1.10
        b.axial(
            "Finial",
            "metal",
            p,
            [(tip - spike, 0.104), (tip - spike * 0.74, 0.122), (tip - spike * 0.63, 0.073), (tip, 0.025)],
            8,
            0,
            False,
            True,
        )

    def line(z, rr=r, N=n, off=0.18):
        a = face - pi / N
        b.band("Courses", "trim", p, z - 0.083, z + 0.073, rr - 0.065, rr + off, N, a, True)
        b.band("Courses", "coping", p, z + 0.073, z + 0.151, rr - 0.032, rr + off + 0.053, N, a, True)

    def wall(j, z, h, sill, spring, rise, w, panes, focus=False):
        # Five courses on one polygonal core with closed side bays.
        for i in range(n):
            a = face + i * 2 * pi / n
            u, t = plane(a)
            c = cos(pi / n)
            s = sin(pi / n)
            if abs(cos(a)) >= 0.859:
                dx = np.array([u * v * c + t * w * v * s for v, w in ((ri, -1), (r, -1), (r, 1), (ri, 1))]) + p
                b.layers("Shaft", "wall", [np.c_[dx, np.full(4, height)] for height in [z, h]])
            else:
                glazed = "recess" if j == 0 else "glass"
                chamber = focus and i == 0
                v = (96.834, 98.245, 0.656, 1.394, 2) if chamber else (sill, spring, rise, w, panes)
                lo, sp, ht, ap, sub = v
                # Window hoods and reveal splay share the same opening in the walkable export.
                portal(
                    b,
                    "Shaft",
                    p,
                    a,
                    ri * c,
                    r * c,
                    r * s,
                    ri * s,
                    z,
                    h,
                    lo,
                    sp,
                    ht,
                    ap,
                    "wall",
                    0.49,
                    "warm" if chamber else glazed,
                    2,
                    ns=10,
                    windows=sub,
                    relief=0.142,
                    trim="trim",
                    splay=0.06,
                )
                if b.grey:
                    continue
                if chamber:
                    b.block(
                        "Lintels",
                        "trim",
                        p + u * (c * r + 0.071),
                        lo - 0.34,
                        lo - 0.25,
                        0.39,
                        ap + 0.608,
                        a,
                        True,
                    )
                    for sign in [-1.0, 1.0]:
                        b.block(
                            "Lintels",
                            "trim",
                            p + u * (c * r + 0.082) + sign * 0.624 * t,
                            lo - 0.676,
                            lo - 0.28,
                            0.31,
                            0.25,
                            a,
                            True,
                            top=(1.42, 1.4),
                        )
                if j in [3, 4]:
                    for dx in (-1, 1):
                        b.rod(
                            "Crocks",
                            "coping",
                            xyz(p + u * (c * r + 0.08) + t * dx * (ap * 0.5 + 0.122), lo - 0.02),
                            xyz(p + u * (c * r + 0.08) + t * dx * (ap * 0.5 + 0.122), sp + 0.10),
                            0.079,
                            n=8,
                        )
                if sub == 3:
                    for height in np.arange(lo + 0.657, sp - 0.123, 0.721):
                        b.block(
                            "Bars", "iron", p + u * (r * c - 0.157), height, height + 0.036, 0.052, ap, a, True
                        )

    # A short circular shoe beds the 14-sided built wall onto the older 24-sided shaft.
    b.band("Shaft", "wall", p, 77.0, 77.102, ri - 0.024, r + 0.013, 56, phi)
    wall(0, 77.102, 83.932, 79.52, 80.34, 0.31, 0.455, 1)
    wall(1, 83.932, 87.133, 85.518, 86.294, 0.528, 1.471, 3)
    wall(2, 87.133, 91.323, 88.103, 89.035, 0.427, 0.574, 1)
    wall(3, 91.323, 96.497, 92.711, 94.243, 0.807, 1.51, 3)
    wall(4, 96.497, 101.512, 98.026, 99.884, 0.788, 1.917, 3, True)
    for z in [78.187, 85.083, 91.312]:
        line(z)
    for i in range(n):
        a = phi + i * 2 * pi / n
        u, t = plane(a)
        if abs(cos(a)) > 0.886:
            continue
        b.block("Piers", "wall", p + u * (r + 0.014), 85.164, 101.487, 0.415, 0.429, a)
        b.rod("Piers", "trim", xyz(p + u * (r + 0.185), 85.281), xyz(p + u * (r + 0.185), 101.398), 0.108, n=8)
        for z in [85.232, 91.372, 97.723, 101.171]:
            b.block("Piers", "trim", p + u * (r + 0.055), z, z + 0.248, 0.527, 0.648, a, True)
            b.block("Piers", "coping", p + u * (r + 0.055), z + 0.248, z + 0.317, 0.64, 0.732, a, True)
    # Offset short pointed windows paired above the three lancets.
    line(101.55, r, 28, 0.244)
    towerwall(
        b,
        p,
        r + 0.058,
        ri,
        28,
        face,
        101.512,
        104.723,
        [
            (
                101.512,
                104.723,
                0.948,
                102.021,
                102.973,
                0.752,
                0.38,
                2,
                dict(deco=2, relief=0.128, glass="recess", splay=0.049, ns=8),
            )
        ],
    )
    line(104.71, r + 0.058, 28, 0.31)
    b.axial(
        "Haunch",
        "wall",
        p,
        [
            (104.723, ri),
            (104.723, r + 0.051),
            (105.048, r + 0.058),
            (105.975, 8.224),
            (106.58, 8.382),
            (106.58, ri),
        ],
        56,
        phi,
        True,
    )
    b.band("Moulding", "trim", p, 105.96, 106.127, 8.041, 8.421, 56, phi, True)
    line(106.494, 8.386, 56, 0.157)
    # A perforated ring of round-headed corbels.
    towerwall(
        b,
        p,
        8.473,
        ri,
        48,
        face,
        106.58,
        108.527,
        [
            (
                106.58,
                108.527,
                0.619,
                106.729,
                107.705,
                0.345,
                0.01,
                1,
                dict(deco=1, glass="recess", relief=0.124, ns=6),
            )
        ],
    )
    brackets(b, p, 8.292, 107.151, 0.355, 48, face + pi / 48, h=0.586, w=0.35)
    b.axial(
        "Cornice",
        "trim",
        p,
        [(108.527, ri), (108.527, 8.458), (108.728, 8.788), (108.83, A), (108.999, A), (108.999, ri)],
        48,
        phi,
        True,
    )
    b.band("Cornice", "coping", p, 108.734, 108.863, 8.584, A + 0.02, 48, phi, True)
    towerwall(
        b,
        p,
        A - 0.137,
        ri,
        32,
        face,
        108.999,
        111.62,
        [
            (
                108.999,
                111.62,
                0.626,
                109.453,
                110.277,
                0.433,
                0.36,
                2,
                dict(deco=1, glass="recess", relief=0.126, ns=8),
            )
        ],
    )
    b.cyl("Deck", "stone", p, 111.62, _BASE, A - 0.06, A - 0.06, 48, phi)
    b.band("Parapet", "wall", p, _BASE, 112.421, A - 0.92, A - 0.19, 48, phi)
    b.band("Parapet", "trim", p, 112.421, 112.578, A - 0.94, A - 0.105, 48, phi)
    tooth(b, p, A - 0.156, 112.578, 113.118, 24, 0.69, 1.216, face)
    if not b.grey:
        for j in range(16):
            a = np.deg2rad(8.109 + j * 22.5)
            u, t = plane(a)
            b.block("Spandrel", "trim", p + u * 8.127, 105.103, 105.372, 0.64, 0.262, a, True, top=(1.0, 1.49))
            b.rod(
                "Spandrel", "metal", xyz(p + u * 8.371, 105.187), xyz(p + u * 8.391, 105.593), 0.058, 0.203, n=7
            )
            b.rod(
                "SpandrelLight",
                "warm",
                xyz(p + u * 8.391, 105.589),
                xyz(p + u * 8.386, 105.697),
                0.167,
                0.087,
                n=7,
            )
    _roof(b)
    _dormers(b)


def _openings(source: Store) -> Store:
    """Cut only complete masonry and glazing units. Preserve their material order."""
    result = Store(source.grey)
    for name, parts in source.data.items():
        # The measured cuts and course indices use the original single-precision mesh.
        vertices = np.vstack([piece[0] for piece in parts]).astype(np.float32)
        vertices, door, _ = portals4.cut(name, vertices, source.grey)
        vertices, windows, _ = north_levels.edit(name, vertices, source.grey)
        keep = np.ones(len(vertices), dtype=bool)
        for mask in (door, windows):
            if mask is not None:
                keep &= mask
        result.tag, label = name.rsplit("_", 1)
        start = 0
        for points, faces, material, _, _, decor in parts:
            end = start + len(points)
            selection = keep[start:end]
            if selection.all():
                result.add(label, material, vertices[start:end], faces, decor)
            elif selection.any():
                raise ValueError(f"Door or window cuts a partial solid in {name}")
            start = end
    return result


def build(grey: bool) -> Store:
    """Produce the two connected tower ends with a 79.989 m gallery floor."""
    shell = Store(grey)
    _ivy(shell)
    _north(shell)
    result = _openings(shell)
    for package in (north_levels.build(grey), portals4.build(grey)):
        for name, pieces in package.data.items():
            result.data[name].extend(pieces)
    return result
