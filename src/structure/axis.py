"""Arc-length parameter of the through gallery in metres. Positive y points away from the moonlit face."""

import numpy as np

from .portals4 import IV, NT

p, u = IV.mouth, IV.normal
q, n = NT.mouth, NT.normal


class Sweep:
    def __init__(self, a=16, b=17):
        self.P = P = np.vstack([p, p + u * a, q + n * b, q])
        self.T = t = np.linspace(0, 1, 2201)[:, None]
        self.C = c = np.c_[(1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * (1 - t) * t**2, t**3] @ P
        v = np.c_[(1 - t) ** 2, 2 * t * (1 - t), t * t] @ np.diff(P, axis=0)
        self.N = (v / np.linalg.norm(v, axis=1)[:, None])[:, ::-1] * [-1, 1]
        self.S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
        self.L = self.S[-1]

    def pos(self, s, y=0):
        return np.stack(
            [np.interp(s, self.S, c) + np.interp(s, self.S, a) * y for c, a in zip(self.C.T, self.N.T)], axis=-1
        )

    def bend(self, xyz):
        return np.c_[self.pos(xyz[:, 0], xyz[:, 1]), xyz[:, 2]]


sw = Sweep()
