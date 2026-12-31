"""Tower sockets, traversable openings and end landings of the through gallery."""

from math import cos, pi, radians, sin, tan
from typing import NamedTuple

import numpy as np

from .mason3 import Store, arch, plane, portal, xyz

Z = 79.989
HALF = 2.570
OPEN = 1.650
SPRING = Z + 2.640
RISE = 0.520


class End(NamedTuple):
    prefix: str
    tag: str
    centre: np.ndarray
    theta: float
    n: int
    radius: float
    inner: float
    row: tuple
    ns: int

    @property
    def normal(self):
        return plane(self.theta)[0]

    @property
    def t(self):
        return plane(self.theta)[1]

    @property
    def body(self):
        return self.radius * cos(pi / self.n)

    @property
    def inside(self):
        return self.inner * cos(pi / self.n)

    @property
    def span(self):
        return self.radius * sin(pi / self.n)

    @property
    def mouth(self):
        return self.centre + self.body * self.normal

    def panels(self):
        # One lower doorway per turret. At IV the two adjacent lancets
        # would be cut down to 130 mm slits at the sides of the abutment.
        if self.tag == "IvyDoor":
            for row in [self.row, (83.68, 87.83)]:
                for j in [-1, 0, 1]:
                    yield self.theta + j * 2 * pi / self.n, row, (j == 0 and row == self.row)
        else:
            yield self.theta, self.row, True


IV = End(
    "R3_Range_",
    "IvyDoor",
    np.array([18.209, 119.114]),
    radians(167.92139612719467),
    12,
    4.4,
    3.42,
    (79.15, 83.31),
    8,
)
NT = End(
    "R3_S04_",
    "NorthDoor",
    np.array([-22.027, 162.008]),
    radians(87.83 + 8 * 360.0 / 14),
    14,
    0.443 * 17.764,
    0.443 * 17.764 - 1.58,
    (77.102, 83.932),
    10,
)
ENDS = IV, NT

# All four vectors in world XY. Entries are already oriented IV → NT.
START, START_DIR = IV.mouth, IV.normal
END, END_DIR = NT.mouth, -NT.normal


def _remove_panel(v, p, theta, row):
    """Locate a whole four-contour portal by its unique lower-left upright.

    Vertices on boundaries can have identical coordinates in adjoining closed
    solids. Retain every neighbour, including the annular band under this row.
    """
    u, t = plane(theta)
    low, high = row
    corner = p.centre + u * p.body - t * p.span
    left = np.linalg.norm(v[:, :2] - corner, axis=1) < 0.00008
    pairs = np.flatnonzero(
        left[:-1] & left[1:] & (abs(v[:-1, 2] - low) < 0.00008) & (abs(v[1:, 2] - high) < 0.00008)
    )
    assert len(pairs) == 1, (p.tag, theta, row, pairs)
    ix = int(pairs[0]) + np.arange(4 * (p.ns + 3))
    a = v[ix].astype(float)
    depth = (a[:, :2] - p.centre) @ u
    w = (a[:, :2] - p.centre) @ t
    assert np.max(abs(depth[: len(ix) // 2] - p.body)) < 0.00008
    assert np.max(abs(depth[len(ix) // 2 :] - p.inside)) < 0.00008
    assert np.max(abs(w)) < p.span + 0.00008
    assert a[:, 2].min() >= low - 0.00008 and a[:, 2].max() <= high + 0.00008
    return ix


def cut(k, v, grey=False):
    """Transform callback. A vertex mask is returned only for changed objects."""
    for p in ENDS:
        if not k.startswith(p.prefix):
            continue
        key = k[len(p.prefix) :]
        sizes = {
            "Hoods": 8 * (p.ns + 3),
            "Sills": 8,
            "Keys": 8,
            "Tracery": 28 if p is IV else 0,
            "Lights": 2 * (p.ns + 3),
        }
        if key != "Shaft" and sizes.get(key, 0) == 0:
            break
        keep = np.ones(len(v), bool)
        for theta, row, is_door in p.panels():
            if key == "Shaft":
                keep[_remove_panel(v, p, theta, row)] = False
            else:
                # Decorative solids for these rows lie wholly inside one wedge.
                u, t = plane(theta)
                x = v[:, :2] - p.centre
                drop = (v[:, 2] > row[0]) & (v[:, 2] < row[1]) & (abs(x @ t) < (x @ u) * tan(pi / p.n))
                assert np.count_nonzero(drop) == sizes[key], (k, theta, row, drop.sum())
                keep[drop] = False
        return v, keep, k
    return v, None, k


def _prism(b, label, mat, xy, lo, hi, decor=False):
    b.layers(label, mat, [np.c_[xy, np.full(len(xy), z)] for z in (lo, hi)], decor=decor)


def _blind(b, p, theta, row):
    u, t = plane(theta)
    vertices = np.array(
        [
            p.centre + r * (cos(pi / p.n) * u + j * sin(pi / p.n) * t)
            for r, j in [(p.inner, -1), (p.radius, -1), (p.radius, 1), (p.inner, 1)]
        ]
    )
    _prism(b, "Returns", "wall", vertices, *row)


def _orders(b, p):
    """Pointed stone orders without a raised cross-sill."""
    if b.grey:
        return
    u, t = p.normal, p.t

    def frame(at, depth, w0, w1, top0, top1, mat):
        def curve(r, w, h):
            a = arch(w, Z - 0.020 - (w - w0) * 0.62, SPRING, RISE + h, 0.49, 16)
            return np.c_[p.centre + r * u + a[:, 0, None] * t, a[:, 1]]

        rings = [[curve(r, w0, top0), curve(r, w1, top1)] for r in [at, at + depth]]
        b.frame("Orders", mat, *rings, decor=True)

    frame(p.body - 0.009, 0.084, 0.822, 0.975, 0, 0.071, "trim")
    frame(p.body + 0.074, 0.038, 0.883, 0.938, 0.030, 0.055, "coping")
    frame(p.inside + 0.009, -0.054, 0.824, 0.869, 0, 0.043, "trim")
    for side in (-1, 1):
        q = p.mouth + 0.076 * u + side * 0.947 * t
        b.rod("Jambs", "trim", xyz(q, Z + 0.187), xyz(q, SPRING - 0.071), 0.053, n=10)
        b.block("Bases", "trim", q, Z - 0.034, Z + 0.187, 0.166, 0.196, p.theta, True, top=(0.92, 0.90))
        b.block(
            "Bases", "coping", q, SPRING - 0.089, SPRING + 0.025, 0.176, 0.191, p.theta, True, top=(1.07, 1.16)
        )
    b.block(
        "Key",
        "coping",
        p.mouth + 0.095 * u,
        SPRING + RISE - 0.038,
        SPRING + RISE + 0.090,
        0.164,
        0.151,
        p.theta,
        True,
        top=(1.0, 1.4),
    )


def _room(b, p):
    # Polygonal floor to the actual inside arrises of the turret. The lower
    # lip has 0.13 m of bearing, including on the backs of both new jambs.
    base = p.theta - pi / p.n
    b.axial(
        "Landing",
        "stone",
        p.centre,
        [(Z - 0.342, p.inner + 0.130), (Z - 0.266, p.inner + 0.130), (Z - 0.239, p.inner), (Z, p.inner)],
        p.n,
        base,
    )

    # Low window sills predate the raised landing. A continuous kerb and
    # guard around the other facets prevent an exit through unglazed layout
    # windows. Omit only the new door facet. Chamfers meet at the vertices.
    for i in range(1, p.n):
        theta = p.theta + 2 * pi * i / p.n
        u, t = plane(theta)

        def rim(label, mat, a, c, h0, h1, decor=False):
            q = np.array(
                [
                    p.centre + (p.inside - r) * (u + j * t * tan(pi / p.n))
                    for r, j in [(a, -1), (a, 1), (c, 1), (c, -1)]
                ]
            )
            _prism(b, label, mat, q, Z + h0, Z + h1, decor)

        rim("Kerb", "wall", 0.019, 0.194, 0, 0.156)
        rim("Guard", "coping", 0.040, 0.173, 0.955, 1.046)
        rim("Rail", "iron", 0.068, 0.143, 0.523, 0.577)
        # Let the end posts sit entirely outside the 1.56 m door clearance.
        count = 2 if p is IV else 3
        for s in np.linspace(-0.86, 0.86, count):
            q = p.centre + (p.inside - 0.106) * (u + s * t * tan(pi / p.n))
            b.block("GuardPosts", "iron", q, Z + 0.156, Z + 0.955, 0.081, 0.081, theta)
            b.block("Ferules", "coping", q, Z + 0.845, Z + 0.961, 0.119, 0.119, theta, True, top=(1.15, 1.15))


def _shoulders(b, p):
    # Bridge each setback between the plane of the end section and the
    # receding flank. Embed the inner edge into actual masonry. At IV the
    # upper octagon projects over the smaller twelve-sided drum.
    def edge(side, z, upper=0.0, over=0.0):
        h = p.span - 0.047
        back = (HALF - p.span) * tan(2 * pi / p.n) + 0.067
        if p is IV:
            h = h * (1 - upper) + 1.923 * upper
            back = back * (1 - upper) + 0.316 * upper
        # The NT return passes a pair of high lancets at z98.026. Step in
        # at the adjacent sill and carry the narrower end through the cap.
        recess = 0.315 * max(0.0, min(1.0, (z - 97.24) / 0.45)) if p is NT else 0.0
        a = HALF - 0.009 + over - recess
        q = np.array([[-0.061, h], [0.011, h], [0.048, a], [-back, a]])
        xy = p.mouth + q[:, 0, None] * p.normal + (q[:, 1, None] * side) * p.t
        return np.c_[xy, np.full(len(q), z)]

    for side in [-1, 1]:
        levels = (
            [(79.64, 0.0), (88.12, 0.0), (89.061, 1.0), (98.973, 1.0)]
            if p is IV
            else [(79.64, 0.0), (97.24, 0.0), (97.69, 0.0), (98.973, 0.0)]
        )
        b.layers("Shoulders", "wall", [edge(side, z, h) for z, h in levels])
        b.layers("Copings", "coping", [edge(side, z, 1.0, 0.031) for z in (98.973, 99.10)])
        if not b.grey:
            for lo, hi in [
                (79.64, 79.814),
                (84.620, 84.813),
                (89.610, 89.803),
                (94.596, 94.756),
                (95.32, 95.447),
                (97.78, 97.893),
            ]:
                b.layers("Bands", "trim", [edge(side, z, float(z > 89.0), 0.067) for z in (lo, hi)], decor=True)


def build(grey=False):
    b = Store(grey)
    for p in ENDS:
        b.tag = "R4_" + p.tag
        for theta, row, is_door in p.panels():
            if is_door:
                portal(
                    b,
                    "Opening",
                    p.centre,
                    theta,
                    p.inside,
                    p.body,
                    p.span,
                    p.inner * sin(pi / p.n),
                    *row,
                    Z,
                    SPRING,
                    RISE,
                    OPEN,
                    shape=0.49,
                    glass=None,
                    deco=0,
                    ns=16,
                )
                _orders(b, p)
            else:
                _blind(b, p, theta, row)
        _room(b, p)
        _shoulders(b, p)
    return b
