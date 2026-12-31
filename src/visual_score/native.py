"""Native-grid visibility and semantic picks for frozen triangle packets.

The face helper is the same one used for greybox verification. No Blender, render,
frame cache or image resampling is involved. Radial tests resample object IDs only.
"""
import ctypes
from dataclasses import dataclass
from pathlib import Path
import subprocess

import numpy as np


def validate_mesh(g):
    """Verify buffers before entering the unchecked native triangle loop."""
    v, f, ids, names = (np.asarray(g[k]) for k in ("v", "f", "ids", "names"))
    if (v.ndim != 2 or v.shape[1] != 3 or v.dtype.kind != "f" or not len(v)
            or not np.isfinite(v).all() or np.abs(v).max() > 1e6):
        raise ValueError("Invalid world vertices")
    if (f.ndim != 2 or f.shape[1] != 3 or not 0 < len(f) < 2**31 // 3 or f.dtype.kind not in "iu"
            or f.min() < 0 or f.max() >= len(v) or f.max() >= 2**29):
        raise ValueError("Invalid triangle indices")
    if (names.ndim != 1 or names.dtype.kind != "U" or len(set(names)) != len(names)
            or not 0 < len(names) < 65535 or "" in names):
        raise ValueError("Invalid mesh names")
    if ids.shape != (len(f),) or ids.dtype.kind not in "iu" or ids.min() < 0 or ids.max() >= len(names):
        raise ValueError("Invalid face owners")
    return dict(v=v, f=np.ascontiguousarray(f, dtype=np.int32), ids=ids.astype(np.int32), names=names)


def vertices(g, choice):
    select = np.isin(g["names"], list(choice))
    return np.unique(g["f"][select[g["ids"]]])


def corrected_q(g):
    """Mirror the one surgical stair adjustment in the corrected Q scene."""
    index = vertices(g, ["R3_EastGable_Stooping"])
    y = g["v"][index, 1]
    if len(index) != 64 or abs(float(y.min()) - (153.23 - 8 * .321)) > .0001:
        raise ValueError("Expected the original Q packet before its stair correction")
    g["v"][index, 1] = 153.23 + (y - 153.23) * .266 / .321


def apex(points):
    """Reject multi-spire or broad/flat tops instead of inventing a centre."""
    if not len(points):
        return None
    cap = points[points[:, 2] >= points[:, 2].max() - 1e-5]
    return cap.mean(axis=0, dtype=float) if np.ptp(cap[:, :2], axis=0).max() < .35 else None


def chimney_centres(points):
    """Separate the three visible chimney crowns along their model principal axis."""
    if not len(points):
        return None
    ring = points[points[:, 2] >= points[:, 2].max() - .0001].astype(float)
    if len(ring) < 9:
        return None
    axis = np.linalg.svd(ring[:, :2] - ring[:, :2].mean(0), full_matrices=False)[2][0]
    if len(ring) % 3:
        return None
    pieces = np.split(ring[(ring[:, :2] @ axis).argsort()], 3)
    centres = np.array([part.mean(0) for part in pieces])
    pitch = np.linalg.norm(np.diff(centres, axis=0), axis=1)
    radius = np.linalg.norm(np.array(pieces) - centres[:, None], axis=-1)
    if (pitch.min() < .32 or pitch.max() - pitch.min() > .01
            or radius.max() * 2 >= pitch.min() or not np.allclose(np.sort(radius), np.sort(radius[0]), atol=.001)):
        return None
    return centres


def pinhole(pose, size):
    """Rotation follows the castle bearing, pitch and roll conventions."""
    a, t, r = np.deg2rad(pose[3:6])
    sa, st, sr = np.sin([a, t, r])
    ca, ct, cr = np.cos([a, t, r])
    down = np.array([sa * st, ca * st, -ct])
    right = np.array([ca, -sa, 0.])
    forward = np.array([sa * ct, ca * ct, st])
    w, h = size
    q = pose[6] / 18
    sx, sy = np.r_[pose[7:], 0., 0.][:2] * 2 / [w, h]
    basis = np.array([(right * cr - down * sr) * q + forward * sx,
                      -(down * cr + right * sr) * q * w / h - forward * sy, forward, forward])
    return np.c_[basis, -basis @ pose[:3]]


@dataclass(frozen=True)
class Camera:
    key: str
    label: str
    source: str
    size: tuple
    matrix: np.ndarray
    role: str
    radial: tuple = ()

    @classmethod
    def checked(cls, key, record):
        role = {"Locked frame": "locked", "Locked sensitivity": "diagnostic",
                "Camera alternative": "diagnostic", "Fitted study": "fitted"}[record["view"]]
        m = np.asarray(record["matrix"], float)
        size = tuple(record["size"])
        if (m.shape != (4, 4) or not np.allclose(m, pinhole(record["pose"], size), atol=1e-8, rtol=0)
                or not np.isfinite(m).all() or not 1 <= min(size) <= max(size) <= 10000):
            raise ValueError(f"Camera matrix changed for {key}")
        cam = cls(key, record["name"].split(maxsplit=1)[1], record["source"], size, m, role)
        expected, xyz = map(np.array, zip(*record["checks"]))
        actual = cam.project(xyz)
        if (expected.shape != (15, 2) or actual is None
                or not np.allclose(actual, expected, rtol=0, atol=.012)):
            raise ValueError(f"Camera projection failure for {key}")
        return cam

    def project(self, points):
        clip = np.asarray(points) @ self.matrix[:2, :3].T + self.matrix[:2, 3]
        z = np.asarray(points) @ self.matrix[3, :3] + self.matrix[3, 3]
        if np.any(z <= .1):
            return None
        half = np.asarray(self.size) / 2
        d = clip * [half[0], -half[1]] / z[..., None]
        if self.radial:
            k1, k2 = self.radial
            radius = (d * d).sum(axis=-1, keepdims=True) / half[0]**2
            scale = np.ones_like(radius)
            for _ in range(8):
                a = radius * scale**2
                scale -= (scale * (1 + a * (k1 + a * k2)) - 1) / (1 + a * (3 * k1 + 5 * k2 * a))
            d *= scale
        return half + d

    def sensor(self):
        """Pad the ideal raster so curved rays at the photo edges cannot wrap."""
        w, h = self.size
        if not self.radial:
            return self.matrix, w, h, 0, 0
        k1, k2 = self.radial
        r2 = 1 + (h / w)**2
        dx, dy = np.ceil(np.asarray(self.size) / 2 * r2 * (k1 + k2 * r2)).astype(int) + 2
        m = self.matrix.copy()
        m[0] *= w / (w + 2 * dx)
        m[1] *= h / (h + 2 * dy)
        return m, w + 2 * dx, h + 2 * dy, dx, dy

    def sample(self, ideal, dx, dy):
        if not self.radial:
            return ideal
        w, h = self.size
        k1, k2 = self.radial
        codes = np.empty((h, w), ideal.dtype)
        x = np.arange(w) + .5 - w / 2
        for start in range(0, h, 96):
            y = np.arange(start, min(h, start + 96))[:, None] + .5 - h / 2
            r = (x * x + y * y) / (w / 2)**2
            t = 1 + r * (k1 + r * k2)
            ix = np.floor(w / 2 + dx + x * t).astype(int)
            iy = np.floor(h / 2 + dy + y * t).astype(int)
            if ix.min() < 0 or iy.min() < 0 or ix.max() >= ideal.shape[1] or iy.max() >= ideal.shape[0]:
                raise ValueError("Radial domain exceeded")
            codes[start:start + len(y)] = ideal[iy, ix]
        return codes


class Scene:
    def __init__(self, g, labels):
        self.g = g
        unknown = set(g["names"]) - labels.keys()
        if unknown:
            raise ValueError(f"Supply atlas keys for {len(unknown)} unknown meshes. First {sorted(unknown)[:3]}")
        self.codes = sorted({labels[k] for k in g["names"]})
        self.lookup = {k: i + 1 for i, k in enumerate(self.codes)}
        if "HL" in self.lookup and "WL" in self.lookup:
            raise ValueError("Ambiguous lantern identity in candidate")
        self.lookup["sky"] = 0
        self.codes.insert(0, "sky")
        dtype = np.uint8 if len(self.codes) <= 256 else np.uint16
        self.face_codes = np.zeros(len(g["f"]) + 1, dtype=dtype)
        self.face_codes[:-1] = np.array([self.lookup[labels[k]] for k in g["names"]])[g["ids"]]
        self.lookup["lantern"] = self.lookup.get("HL", self.lookup.get("WL", -1))
        self.tips = {}
        for key in ("NT", "DS", "LC", "CH", "OB", "RO", "MC", "SC", "RT", "CB", "HR",
                    "S1", "S2", "S7", "WP", "IV", "SP", "lantern"):
            if key in self.lookup:
                ix = np.unique(g["f"][self.face_codes[:-1] == self.lookup[key]])
                self.tips[key] = apex(g["v"][ix])
        pots = vertices(g, ["R4_Clerestory_HipCowl", "R3_Clerestory_Neck"])
        self.chimneys = chimney_centres(g["v"][pots])

    def code(self, key):
        return self.lookup.get(key, -1)


class Visibility:
    """Use the project z-test, built in isolated scratch space. No image output."""

    def __init__(self, source: Path, directory: Path):
        output = directory / "visibility.so"
        subprocess.run(["cc", "-O3", "-shared", "-fPIC", str(source), "-o", str(output)], check=True)
        self.raster = ctypes.CDLL(str(output)).raster
        ptr, n = ctypes.c_void_p, ctypes.c_int
        self.raster.argtypes = [ptr, ptr, n, n, n, ptr, ptr]
        self.raster.restype = None

        self._mountain_profiles = {}

    def ridge(self, scene, camera, mountains):
        # The detail packet omits the rear range. The snow neck is its *interior*
        # edge. Test bare layers, without towers hiding the two measurements.
        def profile(g, selector):
            selected = np.isin(g['names'], selector)[g['ids']]
            if not selected.any():
                return np.full(camera.size[0], camera.size[1])
            sub = dict(v=g['v'], f=g['f'][selected])
            mask = self._sample(sub, camera, None)
            y = mask.argmax(axis=0)
            y[~mask.any(axis=0)] = mask.shape[0]
            return y

        rear_key = "Rear mountain ranges"
        if rear_key in scene.g['names']:
            rear = profile(scene.g, [rear_key])
        else:
            if camera.key not in self._mountain_profiles:
                self._mountain_profiles[camera.key] = profile(mountains, [rear_key])
            rear = self._mountain_profiles[camera.key]
        south = profile(scene.g, ["TER_R3_SouthRange"])
        return np.minimum(rear, south), rear

    def project(self, scene, camera):
        return self._sample(scene.g, camera, scene.face_codes)

    def _sample(self, g, camera, lookup):
        matrix, w, h, dx, dy = camera.sensor()
        mat = matrix[[0, 1, 3]]
        points = np.ascontiguousarray(g["v"] @ mat[:, :3].T, dtype=np.float64)
        points += mat[:, 3]
        depth = np.zeros((h, w), np.float32)
        faces = np.full((h, w), -1, np.int32)
        self.raster(points.ctypes.data, g["f"].ctypes.data, len(g["f"]), w, h,
                    depth.ctypes.data, faces.ctypes.data)
        del depth
        return camera.sample(faces >= 0 if lookup is None else lookup[faces], dx, dy)
