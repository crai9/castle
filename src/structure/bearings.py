"""Stepped walls, caps and piers supporting the recessed Chimney Range."""

from math import atan2

import numpy as np
import shapely as sh
from shapely.geometry import Polygon

from src.rear.geometry import middle
from src.rear.upper.common import ShellBuilder

from .ivy_cross import BEARING, inset
from .mason3 import Store, pi, plane, portal
from .plan import CORNICE_Z as TABLE

BODIES = ("Cross_Body", "Cross_ForeBay_Body", "Cross_Rear_Body", "RightLink_Body", "RightLink_Return_Body")


def lower():
    # Derive the lower cornice from the actual five wall footprints. Float32
    # reproduces Blender's plan at the intersections used to clip the coping.
    builder = ShellBuilder()
    middle.build(builder)
    return sh.union_all([Polygon(np.asarray(builder.parts[tag][0][:4, :2], dtype=np.float32)) for tag in BODIES])


def caps(b, region, lo, hi, label, mat):
    # Triangulation including the non-convex central court.
    for t in sh.get_parts(sh.constrained_delaunay_triangles(region)):
        points = np.array(t.exterior.coords)[:-1]
        if t.area > 0.000001:
            b.layers(label, mat, [np.c_[points, np.full(3, h)] for h in [lo, hi]])


def linear(b, label, mat, a, c, z, h, w, decor=False):
    yaw = atan2(*(c - a)[::-1])
    b.block(label, mat, (c + a) / 2, z, h, np.linalg.norm(c - a), w, yaw, decor)


def rails(b, lines):
    for l in sh.get_parts(lines):
        if not hasattr(l, "coords"):
            continue
        p = np.array(l.coords)
        for a, c in zip(p, p[1:]):
            if np.linalg.norm(c - a) < 0.07:
                continue
            linear(b, "Parapet", "wall", a, c, TABLE + 0.188, TABLE + 1.222, 0.309)
            linear(b, "Coping", "coping", a, c, TABLE + 1.217, TABLE + 1.323, 0.37, True)


def build(grey=False):
    b = Store(grey)
    b.tag = "R4_Clerestory"
    under = lower()
    upper = Polygon(inset(0.255))
    # Only one flat bed where the existing wall caps and the new cross join.
    united = sh.union_all([under, upper])
    caps(b, united.buffer(0.026, join_style=2), TABLE - 0.015, TABLE + 0.206, "Deck", "stone")
    rails(b, under.boundary.difference(upper.buffer(0.15)))
    # The tall study is hollow above and below the new occupied level.
    # Support the underside at corner bearings exposed beyond the two old volumes.
    x = inset(0.789)
    anchor = []
    for a, c in zip(x, np.roll(x, -1, axis=0)):
        length = np.linalg.norm(c - a)
        N = int(np.ceil(length / 8.25))
        for i in range(N):
            p = a + i * (c - a) / N
            if under.contains(sh.Point(p)):
                continue
            anchor.append(p)
            b.block("Pier", "dark", p, 43.0, 62.74, 1.57, 1.57)
            b.block("Pier", "wall", p, 62.734, TABLE - 0.3, 1.38, 1.38)
            b.block("Spring", "trim", p, TABLE - 0.32, TABLE - 0.004, 1.52, 1.52, top=(1.21, 1.21))
    # Load paths straddle open ground under the clear central bay.
    for l in sh.get_parts(Polygon(inset(0.72)).boundary.difference(under.buffer(-0.143))):
        p = np.array(l.coords)
        for a, c in zip(p, p[1:]):
            if np.linalg.norm(c - a) > 0.04:
                linear(b, "Bearing", "wall", a, c, TABLE - 0.984, TABLE + 0.035, 0.88)
    # Vertical lights on the front and the westward return. Rear contact with the cap is blind.
    edges = inset(0.255)
    for i, (a, c) in enumerate(zip(edges, np.roll(edges, -1, axis=0))):
        length = np.linalg.norm(c - a)
        if i in (2, 3):
            linear(b, "Return", "wall", a, c, TABLE + 0.187, BEARING + 0.026, 0.77)
            continue
        v = (c - a) / length
        ang = atan2(*v[::-1]) - pi / 2
        count = max(1, round(length / 3.97))
        w = length / count
        for j in range(count):
            center = a + v * (j + 0.5) * w
            aperture = min(1.8, w - 0.86)
            portal(
                b,
                "Bay",
                center,
                ang,
                -0.753,
                0,
                w / 2,
                w / 2,
                TABLE + 0.185,
                BEARING + 0.018,
                74.30,
                76.66,
                1.155,
                aperture,
                shape=0.26,
                glass="leaded",
                deco=2,
                windows=2,
                splay=0.053,
                ns=12,
            )
        u = plane(ang)[0]
        for h in [73.52, 77.99, 78.291]:
            linear(b, "Trim", "trim", a - u * 0.04, c - u * 0.04, h, h + 0.131, 0.34, True)
    # Square returns close each joint, leaving the gallery volume open.
    for a, c in zip(inset(0.265), inset(0.905)):
        b.block("Respond", "wall", (a + c) * 0.5, 73.432, 78.576, 0.806, 0.812)
    caps(b, upper.buffer(-0.33), 78.373, 78.564, "Ceiling", "stone")
    return b
