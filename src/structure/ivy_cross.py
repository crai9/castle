"""Measured chimney range and cross roof. Pure metre-scale Store geometry.

The skirt starts at z=78.55. The integrator supplies the supporting walls or bed.
The levels of both ridges are shared. Six pitches meet along indexed deck edges.
Only the chimney visible on each ridge is pierced through the tile courses.
"""

from math import atan2, hypot, pi, radians

import numpy as np

from .mason3 import Store, plane, unit, xyz

# Absolute anchor and survey azimuths in Q coordinates. +Y points to the oriel.
P = np.array([31.531, 95.010])
ALPHA = radians(-1.70)
U, V = plane(ALPHA)
BETA = radians(2.90)
RIGHT, CROSS = plane(-BETA)
BEARING = 78.550
EAVE, RIDGE = 80.112, 85.211
DEPTH = 0.144
RISE = RIDGE - EAVE
FRONT, BACK = 8.045, 5.40
HALF = 4.197
L = P - U * 15.80
T = P + U * 9.014
S = T + CROSS * ((82.45 - T[1]) / CROSS[1])
H = T + CROSS * ((98.94 - T[1]) / CROSS[1])
LF, LB = L + FRONT * V, L - BACK * V
SW, SE = S - HALF * RIGHT, S + HALF * RIGHT


def western_corner(offset):
    t = (offset + HALF * (RIGHT @ V)) / (CROSS @ V)
    return T + t * CROSS - HALF * RIGHT


NW = western_corner(FRONT)
WB = western_corner(-BACK)
NE = NW + (2 * HALF) * RIGHT
F = (NW + NE) / 2
TRIPLE = P + V * 0.027
SINGLE = T + CROSS * ((87.33 - T[1]) / CROSS[1]) + RIGHT * 0.088
POT_CENTRES = np.array([xyz(TRIPLE + i * 0.781 * U, 88.635) for i in (1, 0, -1)] + [xyz(SINGLE, 87.487)])
# End faces in order around the outside. This is the fascia line, not a solid floor.
OUTLINE = np.array([LF, LB, WB, SW, SE, NE, NW])

# Each face is parameterised by a horizontal eave, ridge, and same-course direction.
# Degenerate eave and ridge segments are intentional where the hips are triangular.
FIELDS = [
    ("Front", LF, NW, L, T, U),
    ("Back", LB, WB, L, T, U),
    ("WestBack", SW, WB, S, T, CROSS),
    ("WestFront", NW, NW, T, H, CROSS),
    ("East", SE, NE, S, H, CROSS),
    ("Hip", NW, NE, H, H, RIGHT),
]


def inset(amount):
    """Parallel offsets of the seven wall runs, including the re-entrant corner."""
    d = np.roll(OUTLINE, -1, axis=0) - OUTLINE
    normal = np.c_[-d[:, 1], d[:, 0]] / np.linalg.norm(d, axis=1)[:, None]
    prior = np.roll(normal, 1, axis=0)
    miter = (normal + prior) / (1 + (normal * prior).sum(axis=1))[:, None]
    return OUTLINE + miter * amount


def _deck(b):
    # All patches share one sealed deck. No coincident vertical sheets in the valleys.
    idx, vertices, triangles, edges = {}, [], [], {}

    def vertex(p, z):
        key = (*p, z)
        if key not in idx:
            idx[key] = len(vertices)
            vertices.append(key)
        return idx[key]

    for label, a, c, d, e, axis in FIELDS:
        seq = list(dict.fromkeys((vertex(a, EAVE), vertex(c, EAVE), vertex(e, RIDGE), vertex(d, RIDGE))))
        if label == "East":
            seq.insert(3, vertex(T, RIDGE))
        p = np.asarray([vertices[i][:2] for i in seq])
        if np.sum(p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1)) < 0:
            seq.reverse()
        for i in range(1, len(seq) - 1):
            triangles.append((seq[0], seq[i], seq[i + 1]))
        for x, y in zip(seq, seq[1:] + seq[:1]):
            if (y, x) in edges:
                del edges[y, x]
            else:
                assert (x, y) not in edges
                edges[x, y] = True
    assert len(edges) == 9
    n = len(vertices)
    faces = triangles + [(k + n, j + n, i + n) for i, j, k in triangles]
    for i, j in edges:
        faces.extend([(j, i, i + n), (i + n, j + n, j)])
    top = np.asarray(vertices)
    b.add("HipDeck", "slate", np.vstack([top, top - [0.0, 0.0, DEPTH]]), faces)


def _stone(b):
    def ring(name, material, out, inside, low, high, decor=False):
        if b.grey and decor:
            return
        b.layers(
            name,
            material,
            [
                np.c_[inset(x), np.full(len(OUTLINE), z)]
                for x, z in ((out, low), (inside, low), (inside, high), (out, high))
            ],
            True,
            decor,
        )

    ring("HipWallHead", "wall", 0.255, 1.855, BEARING, EAVE - DEPTH + 0.02)
    # A continuous bearing rail closes the gap under the overhang on all six pitches.
    ring("HipSoffit", "wall", 0.044, 0.46, EAVE - 0.219, EAVE - 0.071)
    ring("HipCornice", "trim", 0.143, 0.372, EAVE - 0.56, EAVE - 0.424, True)
    ring("HipCornice", "coping", 0.098, 0.346, EAVE - 0.312, EAVE - 0.175, True)
    ring("HipFascia", "wood", 0.023, 0.082, EAVE - 0.231, EAVE - 0.086, True)
    # Close the two hidden, straight-cut roof ends; the observed north end is hipped.
    for c, a, neg, pos in ((L, ALPHA, BACK, FRONT), (S, pi / 2 - BETA, HALF, HALF)):
        ex = 0.255
        lo = EAVE - DEPTH
        profile = [
            (-neg + ex, lo),
            (pos - ex, lo),
            (pos - ex, lo + RISE * ex / pos + 0.008),
            (0, lo + RISE + 0.008),
            (-neg + ex, lo + RISE * ex / neg + 0.008),
        ]
        b.frieze("HipGable", "wall", profile, c, a, 0.255, 1.855)
    if b.grey:
        return
    for i in (1, 2, 4, 5, 6):
        a, c = OUTLINE[i], OUTLINE[(i + 1) % len(OUTLINE)]
        u = unit(c - a)
        t = np.array([-u[1], u[0]])
        span = np.linalg.norm(c - a)
        n = max(1, round(span / 0.805))
        for j in range(n):
            q = a + (j + 0.5) * span / n * u + t * 0.179
            b.block(
                "HipModillions",
                "trim",
                q,
                EAVE - 0.831,
                EAVE - 0.548,
                0.206,
                0.234,
                atan2(u[1], u[0]),
                True,
                (1.22, 1.15),
            )
        b.rod(
            "HipGutter", "lead", xyz(a - 0.015 * t, EAVE - 0.095), xyz(c - 0.015 * t, EAVE - 0.095), 0.073, n=10
        )


def _clip(poly, f):
    """Convex clipping in metric course coordinates (along the ridge, from eave)."""
    if not poly:
        return []
    result = []
    a = poly[-1]
    fa = f(*a)
    for c in poly:
        fc = f(*c)
        if (fa < 0) != (fc < 0):
            r = fa / (fa - fc)
            result.append((a[0] + (c[0] - a[0]) * r, a[1] + (c[1] - a[1]) * r))
        if fc >= 0:
            result.append(c)
        a, fa = c, fc
    return result


def _slates(b, field, seed):
    label, a, c, d, e, axis = field
    rng = np.random.default_rng(seed)
    # The surveyed main face repeats at about 9 / 7 pixels in the two frames.
    r = d - a
    run = r - axis * (r @ axis)
    xa, xc, xd, xe = [float((p - a) @ axis) for p in (a, c, d, e)]
    assert np.linalg.norm((e - c) - axis * ((e - c) @ axis) - run) < 1.0e-8
    assert xc >= xa - 1.0e-7 and xe >= xd - 1.0e-7
    mn, mx = min(xa, xd), max(xc, xe)
    rows = round(hypot(np.linalg.norm(run), RISE) / (0.187 if label != "Hip" else 0.197))
    pitch = 0.241 if label != "Hip" else 0.226
    # Actively clip the tiles at the lead weatherings, preserving the measured masonry seats.
    if label in ("Front", "Back"):
        stack = TRIPLE
        off, lim = 1.165, 0.535
    elif label in ("East", "WestBack"):
        stack = SINGLE
        off, lim = 0.341, 0.292
    else:
        stack = None
    sx = (stack - a) @ axis if stack is not None else 0.0
    runlen = np.linalg.norm(run)
    shades = ("slateTawny", "slateTawny", "slateDark", "slatePale", "slateTawny", "slateSmoked")
    if label in ("Hip", "WestBack", "WestFront"):
        shades = ("slateSmoked", "slateDark", "slate", "slateDark", "slateTawny", "slateSmoked")
    for j in range(rows):
        g = j / rows
        k = min(1.0, (j + 1.13) / rows)
        begin = mn - pitch * (0.5 if j % 2 else 0.0)
        lower = min(xa + g * (xd - xa), xa + k * (xd - xa))
        upper = max(xc + g * (xe - xc), xc + k * (xe - xc))
        i0 = max(0, int(np.floor((lower - begin) / pitch)))
        i1 = int(np.ceil((upper - begin) / pitch))
        for i in range(i0, i1):
            x0, x1 = begin + i * pitch + 0.0025, begin + (i + 1) * pitch - 0.0025
            if stack is not None and (1 - g) * runlen < lim and sx - off < (x0 + x1) / 2 < sx + off:
                continue
            poly = [(x0, g), (x1, g), (x1, k), (x0, k)]
            if x0 < max(xa + g * (xd - xa), xa + k * (xd - xa)):
                poly = _clip(poly, lambda x, t: x - (xa + t * (xd - xa)))
            if x1 > min(xc + g * (xe - xc), xc + k * (xe - xc)):
                poly = _clip(poly, lambda x, t: xc + t * (xe - xc) - x)
            if len(poly) < 3:
                continue
            if len(poly) != 4 or poly[0] != (x0, g):
                pts = np.asarray(poly)
                if np.min(np.linalg.norm((pts - np.roll(pts, 1, axis=0)) * [1.0, runlen], axis=1)) < 0.00065:
                    continue
            # Lower tail is raised above the upper head of the preceding course.
            h = rng.uniform(0.001, 0.006)
            vertices = [
                [
                    a[0] + axis[0] * x + run[0] * t,
                    a[1] + axis[1] * x + run[1] * t,
                    EAVE + RISE * t + h + 0.031 * (k - t) / (k - g),
                ]
                for x, t in poly
            ]
            v = np.asarray(vertices)
            b.layers(
                "HipSlates" + label, shades[rng.integers(len(shades))], [v, v + [0.0, 0.0, 0.018]], False, True
            )


def _lead(b):
    # Folded ridge over both pitches. Start and stop each length at the chimney seats.
    def crest(a, c, neg, pos):
        delta = c - a
        length = np.linalg.norm(delta)
        ang = atan2(delta[1], delta[0])
        n = max(1, round(length / 0.536))
        w = 0.245
        # Each cap is a shallow folded sheet whose lips follow the respective pitches.
        for sign, slope in [(-1, neg), (1, pos)]:
            s = sign * w
            for i in range(n):
                x0, x1 = length * i / n, length * (i + 1) / n
                b.frieze(
                    "HipLead",
                    "lead",
                    [
                        (sign * 0.009, RIDGE + 0.042),
                        (s, RIDGE + 0.045 - w * slope),
                        (s, RIDGE + 0.066 - w * slope),
                        (sign * 0.009, RIDGE + 0.081),
                    ],
                    a,
                    ang,
                    x0,
                    x1 - 0.001,
                    True,
                )
                b.rod(
                    "HipWelts",
                    "lead",
                    xyz(a + unit(delta) * x0, RIDGE + 0.077),
                    xyz(a + unit(delta) * x0 + plane(ang)[1] * s, RIDGE + 0.07 - w * slope),
                    0.011,
                    n=5,
                )
        b.rod("HipRidge", "lead", xyz(a, RIDGE + 0.074), xyz(c, RIDGE + 0.074), 0.041, n=10)

    if b.grey:
        return
    crest(L, P - U * 1.12, RISE / BACK, RISE / FRONT)
    crest(P + U * 1.12, T, RISE / BACK, RISE / FRONT)
    foot = T + CROSS * ((SINGLE - T) @ CROSS)
    crest(S, foot - CROSS * 0.30, RISE / HALF, RISE / HALF)
    crest(foot + CROSS * 0.30, H, RISE / HALF, RISE / HALF)
    # Two diagonal hips and the two independent valleys at the T. Standing rolls protect the cuts.
    for a, c, w in (
        (H, NW, 0.096),
        (H, NE, 0.096),
        (T, WB, 0.061),
        (T, NW, 0.061),
        (L, LF, 0.057),
        (L, LB, 0.057),
        (S, SW, 0.055),
        (S, SE, 0.055),
    ):
        start, end = xyz(a, RIDGE + 0.053), xyz(c, EAVE + 0.048)
        b.rod("HipRoll", "lead", start, end, w, n=10)
        direction = unit(end - start)
        for j in range(1, max(1, int(np.linalg.norm(end - start) / 0.905))):
            p = start + 0.905 * j * direction
            b.rod("HipSeams", "lead", p - direction * 0.016, p + direction * 0.016, w + 0.011, n=10)
    for a, c, offset, coeff in [(T, WB, -V, RISE / BACK), (T, NW, V, RISE / FRONT)]:
        # Valley cover strips fall towards line T-c on each rake.
        for vec, fall in [(RIGHT, RISE / HALF), (-offset, coeff)]:
            tail = xyz(vec * 0.148, fall * 0.148)
            ends = [xyz(0.945 * a + 0.055 * c, RIDGE + 0.046 - 0.055 * RISE), xyz(c, EAVE + 0.046)]
            p = np.array([ends[0] + 0.067 * tail, ends[1] + 0.067 * tail, ends[1] + tail, ends[0] + tail])
            b.layers("HipValley", "lead", [p, p + [0.0, 0.0, 0.016]], False, True)


def _pot(b, p, lo, top, angle, hand=1):
    # A twisted brick core, three raised mouldings, and a separate open soot-dark cowl.
    crown = top - 0.405
    neck = crown - 0.212
    b.cyl("HipPots", "wall", p, lo, neck + 0.034, 0.268, N=20, phi=angle)
    b.band("HipPots", "trim", p, neck, crown, 0.143, 0.335, N=20, phi=angle)
    b.band("HipCowl", "recess", p, crown - 0.035, top, 0.118, 0.174, N=16, phi=angle)
    if b.grey:
        return
    for z, h, w in [
        (lo + 0.016, 0.062, 0.310),
        (neck - 0.052, 0.076, 0.312),
        (neck + 0.048, 0.053, 0.353),
        (crown - 0.061, 0.075, 0.377),
    ]:
        b.band("HipMoulding", "coping", p, z, z + h, 0.211, w, N=20, phi=angle, decor=True)
    b.band("HipSoot", "recess", p, top - 0.053, top, 0.117, 0.191, N=16, phi=angle, decor=True)
    b.cyl("HipSoot", "recess", p, crown - 0.048, crown - 0.023, 0.137, N=16, phi=angle, decor=True)
    h = neck - lo
    # Spiral lead is measured from the repeating highlights on both flues.
    for j in range(6):
        layers = []
        for t in np.linspace(0.0, 1.0, 19):
            phi = angle + j * pi / 3 + hand * t * h * 3.37
            a, c = plane(phi)
            layers.append(
                [
                    xyz(p + a * x + c * y, lo + t * h)
                    for x, y in [
                        (0.256, -0.058),
                        (0.292, -0.051),
                        (0.307, -0.019),
                        (0.307, 0.019),
                        (0.292, 0.051),
                        (0.256, 0.058),
                    ]
                ]
            )
        b.layers("HipBrick", "trim", layers, False, True)


def _chimneys(b):
    for p, a, mx, my, z0, z1, triple in [
        (TRIPLE, ALPHA, 2.37, 1.095, 84.505, 86.012, True),
        (SINGLE, pi / 2 - BETA, 0.724, 0.698, 84.515, 85.411, False),
    ]:
        b.block("HipBreast", "wall", p, z0, z1 - 0.218, mx, my, a)
        b.block("HipBreast", "trim", p, z1 - 0.218, z1, mx + 0.122, my + 0.132, a)
        if not b.grey:
            b.block("HipStock", "coping", p, z1 - 0.093, z1 + 0.031, mx + 0.21, my + 0.204, a, True)
            b.block("HipStock", "trim", p, z1 - 0.303, z1 - 0.19, mx + 0.145, my + 0.149, a, True)
            b.block("HipStock", "wall", p, z1 - 0.43, z1 - 0.363, mx + 0.032, my + 0.034, a, True)
            # Counterflashing and stepped lead apron on either side of the penetration.
            along, side = plane(a)
            slopes = (RISE / BACK, RISE / FRONT) if triple else (RISE / HALF, RISE / HALF)
            for sign, fall in zip((-1, 1), slopes):
                k = my * 0.5
                diff = (p - (P if triple else T)) @ side
                lift = RIDGE - (k + sign * diff) * fall
                b.frieze(
                    "HipFlashing",
                    "lead",
                    [
                        (sign * (k - 0.025), lift + 0.059),
                        (sign * (k + 0.129), lift + 0.053 - 0.129 * fall),
                        (sign * (k + 0.129), lift + 0.082 - 0.129 * fall),
                        (sign * (k + 0.028), lift + 0.090),
                        (sign * (k + 0.028), lift + 0.261),
                        (sign * (k - 0.025), lift + 0.261),
                    ],
                    p,
                    a,
                    -mx * 0.5 - 0.047,
                    mx * 0.5 + 0.047,
                    True,
                )
    for i in (-1, 0, 1):
        _pot(b, TRIPLE + i * 0.781 * U, 86.007, 88.635, ALPHA, 1 if i else -1)
    _pot(b, SINGLE, 85.409, 87.487, pi / 2 - BETA, -1)


def build(grey=False, detail=True):
    b = Store(grey)
    b.tag = "R4_Clerestory"
    _deck(b)
    _stone(b)
    _chimneys(b)
    _lead(b)
    if detail and not grey:
        for i, field in enumerate(FIELDS):
            _slates(b, field, 271817 + i)
    return b
