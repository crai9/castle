"""Conditional solutions in the native winter frame. No Blender state, no geometry edits."""

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SPEC = ROOT / "specs/rear"
OUT = ROOT / "build/study/rear"
PICKS = json.loads((SPEC / "winter.json").read_text())
W, H = PICKS["size"]
CX, CY = W / 2, H / 2
FIT = PICKS["fit"]
BELL = np.array([65, 16, 107.0])
TALL = np.array([39.7, 28, 106.0])
ROUND = np.array([7.2, 26, 115.6])
EAST = np.array([120.8, 20, 107.07])


def axes(bearing, pitch):
    """World to image axes. Bearing is the back azimuth of the optical axis."""
    a, b = np.radians(bearing), np.radians(pitch)
    c, s, t, u = np.cos(a), np.sin(a), np.cos(b), np.sin(b)
    return np.array([[-c, s, 0], [s * u, c * u, -t], [-s * t, -c * t, -u]])


class View:
    def __init__(self, origin, bearing, pitch, lens):
        self.origin = np.array(origin)
        self.axes = axes(bearing, pitch)
        self.focal = W * lens / 36

    def project(self, xyz):
        local = (np.asarray(xyz) - self.origin) @ self.axes.T
        if np.any(local[..., 2] <= 0):
            raise ValueError("Behind camera")
        return [CX, CY] + self.focal * local[..., :2] / local[..., 2:]

    def ray(self, uv):
        return np.r_[(np.asarray(uv) - [CX, CY]) / self.focal, 1] @ self.axes

    def clip(self):
        r, d, f = self.axes
        m = np.stack([r * self.focal / CX, -d * self.focal / CY, f, f])
        return np.column_stack((m, -m @ self.origin))


def perspective():
    # The brighter right return of each course drops towards the same horizon.
    mid, side = np.array(FIT["shaft_bands"])[:, 1:]
    slope, offset = np.polyfit(mid, side - mid, 1)
    horizon = -offset / slope
    # Grid over pitch and focal length. Allow for tapered shafts and eccentric finials.
    lens, pitch = np.meshgrid(np.arange(16, 141, 1.0), np.arange(1, 25.01, 0.25))
    f = lens * W / 36
    vp = CY + f / np.tan(np.radians(pitch))
    cost = ((CY - f * np.tan(np.radians(pitch)) - horizon) / 120) ** 2
    for ((x, y), (u, v)), err in zip(FIT["verticals"].values(), FIT["centre_error"]):
        cost += ((x + (CX - x) * (v - y) / (vp - y) - u) / err) ** 2
    return horizon, lens, pitch, cost


def sweep():
    horizon, lenses, pitches, costs = perspective()
    print("Apparent horizon", round(horizon, 1))
    # Sensitivity to uncertain verticals. Fit a free vanishing point,
    # once with the right needle and once without it.
    ends = np.array(list(FIT["verticals"].values()))
    for count in (3, 4):
        (sx, sy), (ex, ey) = ends[:count].transpose(1, 2, 0)
        slopes = (ex - sx) / (ey - sy)
        weights = (ey - sy) / FIT["centre_error"][:count]
        system = np.stack([weights, -weights * slopes], axis=1)
        vx, vy = np.linalg.lstsq(system, (sx - sy * slopes) * weights, rcond=None)[0]
        print(
            count,
            "verticals, VP",
            round(vx),
            round(vy),
            "tilt from centre",
            round(np.degrees(np.arctan2(vx - CX, vy - CY)), 2),
        )
    # Keep the best pitch for each focal length, then profile over azimuth
    # and axial distance (parameterised by focal pixels / depth).
    out = {}
    cols = {}
    u = np.mean(FIT["bell_lip"], axis=0)[0]
    v = FIT["bell_courses"][0]
    x, y = FIT["shaft_axis"]
    left, corner, right = np.array(FIT["bell_face"])[:, 0]
    fraction = (corner - left) / (right - left)
    width = np.diff(np.array(FIT["bell_lip"])[:, 0])[0]
    for lens, pitch, cost in zip(lenses.T, pitches.T, costs.T):
        i = cost.argmin()
        mm, b, vp_cost = lens[i], pitch[i], cost[i]
        f = mm * W / 36
        rows = []
        for a in np.arange(-60, 111, 1.0):
            R = axes(a, b)
            back = np.array([u - CX, v - CY, f]) @ R
            ray = np.array([x - CX, y - CY, f]) @ R
            # Intersect two plan sightlines. No assigned height for the cropped shaft.
            n = np.array([ray[1], -ray[0], 0])
            den = (BELL - TALL) @ n
            forced = (back @ n) / den if abs(den) > 1e-8 else -1
            if not 8 <= forced <= 55:
                forced = 55.0
            scale = np.r_[np.arange(10, 42.01, 0.1), forced]
            # Near and far corners of the north and east clock faces.
            delta = np.array(
                [
                    [5.2, -5.2, 0],
                    [5.2, 5.2, 0],
                    [-5.2, 5.2, 0],
                    [0, 5.2, 0],
                    [0, 5.2, -7.1],
                    TALL - BELL,
                ]
            )
            local = (delta @ R.T)[None, :, :] * scale[:, None, None] + [
                u - CX,
                v - CY,
                f,
            ]
            uv = [CX, CY] + f * local[:, :, :2] / local[:, :, 2:]
            lo, mid, hi = uv[:, :3, 0].T
            span = hi - lo
            drop = uv[:, 4, 1] - uv[:, 3, 1]
            axis = uv[:, 5, 0] + (CX - uv[:, 5, 0]) * (y - uv[:, 5, 1]) / (
                CY + f / np.tan(np.radians(b)) - uv[:, 5, 1]
            )
            # Deliberately wider than reading errors. The saved trim and
            # proportions are themselves estimates. No silhouette terms.
            face = ((mid - lo) / np.maximum(span, 1) - fraction) / 0.05
            score = (
                vp_cost
                + face**2
                + ((span - width) / 20) ** 2
                + ((drop - np.diff(FIT["bell_courses"])[0]) / 10) ** 2
            )
            score[(mid <= lo) | (mid >= hi)] = np.inf
            for key, obj in (("A", score + ((axis - x) / 85) ** 2), ("B", score)):
                j = obj.argmin() if key == "A" else -1
                if key == "B" and abs(axis[j] - x) > 0.01:
                    continue
                if not np.isfinite(obj[j]):
                    continue
                params = dict(
                    origin=(BELL - back / scale[j]).round(8).tolist(),
                    bearing=float(a),
                    pitch=float(b),
                    lens=float(mm),
                )
                rec = [
                    float(t)
                    for t in (
                        obj[j],
                        mm,
                        b,
                        a,
                        scale[j],
                        span[j],
                        drop[j],
                        axis[j],
                        vp_cost,
                    )
                ]
                rows.append([key, *rec])
                if key not in out or rec[0] < out[key][0]:
                    out[key] = (rec[0], params)
        for key in out:
            vals = [r[1:] for r in rows if r[0] == key]
            if vals:
                cols.setdefault(key, []).append(min(vals))
    for key, data in cols.items():
        np.savetxt(
            OUT / f"profile_{key}.csv",
            data,
            delimiter=",",
            fmt="%.5f",
            header="cost,lens,pitch,bearing,scale,lip_width,drop,shaft_x,perspective_cost",
        )
        print(key, out[key], min(data))
    return {k: v for k, (_, v) in out.items()}


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    poses = sweep()
    (OUT / "solutions.json").write_text(json.dumps(poses, indent=2) + "\n")
    if poses != json.loads((SPEC / "cameras.json").read_text()):
        raise ValueError(
            "New solutions differ from the frozen cameras. Review before using."
        )
