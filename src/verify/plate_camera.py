"""Project world points or intersect a plate ray with a known wall, floor or section.

Use continuous native coordinates measured from the top left. Add 0.5 to each
component when starting from integer pixel indices and aiming at pixel centres.
"""

import argparse
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]


class PlateCamera:
    """The two locked, level-roll, horizontal-fit perspective cameras."""

    def __init__(self, plate):
        spec = json.loads((ROOT / "specs/masterplan.json").read_text())
        cam = next(c for c in spec["reference_cameras"] if c["id"] == "CAM_REF_" + plate.upper())
        self.origin = np.array(cam["location_xyz"])
        forward = np.array(cam["target_xyz"]) - self.origin
        forward /= np.linalg.norm(forward)
        right = np.cross(forward, [0, 0, 1])
        right /= np.linalg.norm(right)
        self.axes = np.stack((right, -np.cross(right, forward), forward))
        self.centre = np.array(cam["resolution_px"]) / 2
        self.focal_px = cam["resolution_px"][0] * cam["lens_mm"] / cam["sensor_width_mm"]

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
    parser.add_argument("plate", choices=("above", "below"))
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
