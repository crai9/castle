"""Metre-scale closed volumes for the isolated rear layout comparisons."""

import json
import numpy as np

from .calibrate import ROOT, SPEC, View

DEST = ROOT / "build/study/layout"
VIEWS = {
    k: View(**p) for k, p in json.loads((SPEC / "cameras.json").read_text()).items()
}
A = VIEWS["A"]
FRAME = np.array([A.axes[0, :2], A.axes[2, :2] / np.linalg.norm(A.axes[2, :2])])
ANGLE = np.degrees(np.arctan2(*FRAME[0, ::-1]))


def xy(s, d):
    """Plan axes aligned with camera A. S increases right, D away, independent of pitch."""
    return A.origin[:2] + np.array([s, d]) @ FRAME


def sd(x, y):
    return (np.array([x, y]) - A.origin[:2]) @ FRAME.T


def hit(u, v, d):
    ray = A.ray([u, v])
    r = ray * (d / (ray[:2] @ FRAME[1]))
    return np.array([r[:2] @ FRAME[0], d, A.origin[2] + r[2]])


def rect(x, y, w, d, angle):
    a = np.deg2rad(angle)
    c, s = np.cos(a), np.sin(a)
    return [x, y] + (
        np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * [w / 2, d / 2]
    ) @ [[c, s], [-s, c]]


class Masses:
    def __init__(self):
        self.parts = {}
        self.dimensions = {}

    def solid(self, name, vertices, faces):
        if name in self.parts:
            raise ValueError(name)
        v = np.asarray(vertices, dtype=float)
        self.parts[name] = (v, [tuple(f) for f in faces])
        self.dimensions[name] = dict(min_xyz=v.min(0), max_xyz=v.max(0))

    def loft(self, name, lower, upper):
        n = len(lower)
        assert n == len(upper) and n >= 3
        faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
        for i in range(n):
            j = (i + 1) % n
            faces.extend([(i, j, j + n), (i, j + n, i + n)])
        self.solid(name, list(lower) + list(upper), faces)

    def box(self, name, x, y, w, d, bottom, top, angle=0):
        p = rect(x, y, w, d, angle)
        self.loft(name, *[[(a, b, z) for a, b in p] for z in (bottom, top)])
        self.dimensions[name].update(centre=[x, y], width=w, depth=d, yaw=angle)

    def gable(self, name, x, y, w, d, eave, ridge, angle=0):
        p = rect(x, y, w, d, angle)
        v = [(*a, eave) for a in p] + [
            (*(p[i] + p[3 - i]) * 0.5, ridge) for i in (0, 1)
        ]
        self.solid(
            name, v, [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)]
        )
        self.dimensions[name].update(
            centre=[x, y], width=w, depth=d, yaw=angle, ridge=v[4:]
        )

    def tower(self, name, x, y, r, bottom, top, sides=8, angle=0, cap=None):
        a = np.arange(sides) * 2 * np.pi / sides + np.deg2rad(angle)
        p = [x, y] + np.stack([np.cos(a), np.sin(a)], axis=1) * r
        self.loft(name, *[[(a, b, z) for a, b in p] for z in (bottom, top)])
        self.dimensions[name].update(centre=[x, y], radius=r, yaw=angle)
        if cap is not None:
            self.solid(
                name + "Cap",
                [(*a, top) for a in p] + [(x, y, cap)],
                [tuple(reversed(range(sides)))]
                + [(i, (i + 1) % sides, sides) for i in range(sides)],
            )
