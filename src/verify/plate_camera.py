"""Project world points or intersect a plate ray with a known wall, floor or section.

Use continuous native coordinates measured from the top left. Add 0.5 to each
component when starting from integer pixel indices and aiming at pixel centres.
"""

import argparse
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def inspection_views():
    """Independent PNGs stay in their own native frames, including any camera roll."""
    refs = json.loads((ROOT / "specs/study/references.json").read_text())
    return {
        name.removesuffix(".png"): {
            **row["inspection_camera"], "resolution_px": row["size_px"], "sha256": row["sha256"]
        }
        for name, row in refs["images"].items() if "inspection_camera" in row
    }


def inspection_quaternion(location, target, roll_deg):
    """Use the same native tracking and signed local roll in both Blender exports."""
    import math
    from mathutils import Quaternion, Vector

    direction = Vector(target) - location
    roll = Quaternion((0, 0, 1), math.radians(roll_deg))
    return direction.to_track_quat("-Z", "Y") @ roll


class PlateCamera:
    """Horizontal-fit perspective for the original locks and provisional inspection views."""

    def __init__(self, plate):
        if plate.lower() in ("above", "below"):
            spec = json.loads((ROOT / "specs/masterplan.json").read_text())
            cam = next(c for c in spec["reference_cameras"] if c["id"] == "CAM_REF_" + plate.upper())
        else:
            cam = inspection_views()[plate]
        self._set_pose(cam, cam.get("principal_offset_px", (0, 0)))

    @classmethod
    def from_inspection(cls, view):
        """An experimental 36 mm horizontal gate, with offsets in native pixels."""
        location, target, lens = view["pose"]
        fit = view["inspection"]
        camera = cls.__new__(cls)
        camera._set_pose(
            dict(location_xyz=location, target_xyz=target, lens_mm=lens, sensor_width_mm=36,
                 resolution_px=view["size"], roll_deg=fit["roll_deg"]),
            fit["principal_offset_px"],
        )
        return camera

    def _set_pose(self, cam, offset):
        self.origin = np.array(cam["location_xyz"], dtype=float)
        forward = np.array(cam["target_xyz"], dtype=float) - self.origin
        if np.linalg.norm(forward[:2]) < 1e-8:
            raise ValueError("A plate needs a nonvertical viewing direction")
        forward /= np.linalg.norm(forward)
        right = np.cross(forward, [0, 0, 1])
        right /= np.linalg.norm(right)
        self.axes = np.stack((right, -np.cross(right, forward), forward))
        if cam.get("roll_deg"):
            # Positive about the camera's local +Z. Image Y increases downwards.
            roll = np.deg2rad(cam["roll_deg"])
            c, s = np.cos(roll), np.sin(roll)
            self.axes[:2] = np.array([[c, -s], [s, c]]) @ self.axes[:2]
        self.size = np.asarray(cam["resolution_px"])
        self.centre = self.size / 2 + offset
        self.focal_px = cam["resolution_px"][0] * cam["lens_mm"] / cam["sensor_width_mm"]

    def clip_matrix(self):
        """Use X, Y and W for projection. Depth clipping belongs to Blender."""
        right, down, forward = self.axes
        fx, fy = 2 * self.focal_px / self.size
        sx, sy = 2 * self.centre / self.size - 1
        axes = np.stack((fx * right + sx * forward, -fy * down - sy * forward, forward, forward))
        return np.column_stack((axes, -axes @ self.origin))

    def project(self, xyz):
        local = (np.asarray(xyz) - self.origin) @ self.axes.T
        if np.any(local[..., 2] <= 0):
            raise ValueError("Point is on or behind the camera plane")
        return self.centre + self.focal_px * local[..., :2] / local[..., 2:]

    def ray(self, pixel):
        direction = np.append((np.array(pixel) - self.centre) / self.focal_px, 1) @ self.axes
        return direction / np.linalg.norm(direction)

    def intersect(self, pixel, axis, metres):
        direction = self.ray(pixel)
        i = "xyz".index(axis)
        if abs(direction[i]) < 1e-10:
            raise ValueError("Ray is parallel to the section")
        distance = (metres - self.origin[i]) / direction[i]
        if distance <= 0:
            raise ValueError("Section is on or behind the camera")
        return self.origin + distance * direction

    def height_at(self, pixel, xy):
        """Return Z and lateral miss in metres at the ray's closest approach to a vertical."""
        ray = self.ray(pixel)
        d = np.asarray(xy) - self.origin[:2]
        distance = np.dot(d, ray[:2]) / np.dot(ray[:2], ray[:2])
        if distance <= 0:
            raise ValueError("Vertical is on or behind the camera")
        point = self.origin + ray * distance
        return point[2], np.linalg.norm(point[:2] - xy)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plate", choices=("above", "below", *inspection_views()))
    pick = parser.add_mutually_exclusive_group(required=True)
    pick.add_argument("--world", type=float, nargs=3, metavar=("X", "Y", "Z"))
    pick.add_argument("--pixel", type=float, nargs=2, metavar=("U", "V"))
    plane = parser.add_mutually_exclusive_group()
    for axis in "xyz":
        plane.add_argument("--" + axis, type=float, metavar="METRES")
    args = parser.parse_args()
    camera = PlateCamera(args.plate)
    axis = next((a for a in "xyz" if getattr(args, a) is not None), None)
    if args.world and not axis:
        print("Plate pixels", camera.project(args.world).round(3))
    elif args.pixel and axis:
        print("World metres", camera.intersect(args.pixel, axis, getattr(args, axis)).round(4))
    else:
        parser.error("Use --world X Y Z or --pixel U V with one of --x, --y, --z.")
