"""Portable placement for the Q retaining-arcade trial. Only needs NumPy and sites.json.

World space, metres, column-vector transform. No scene or registration API.
Each donor is a PAIR. Keep all original donors and their polygon/material data.
"""
import json
from pathlib import Path

import numpy as np


def sites():
    """Return the seven independent parameter records, in west-to-east order."""
    return json.loads(Path(__file__).with_name("sites.json").read_text())["sites"]


def affine(site):
    """Map donor world positions to their proposed positions, keeping +Z vertical."""
    if "matrix" in site: return np.asarray(site["matrix"], dtype=np.float64)
    angle = np.deg2rad(site["yaw_deg"])
    c, s = np.cos(angle) * site["scale_xy"], np.sin(angle) * site["scale_xy"]
    x, y, z = site["surface_xyz"]
    anchor = np.array([x, y, z - site["embed_m"]])
    donor = np.asarray(site["source_root_xyz"], dtype=np.float64)
    scale_z = (site["top_z"] - anchor[2]) / (site["source_top_z"] - donor[2])
    result = np.eye(4)
    result[:3, :3] = [[c, -s, 0], [s, c, 0], [0, 0, scale_z]]
    result[:3, 3] = anchor - result[:3, :3] @ donor
    return result


def place(site, wood, leaves, tolerance=0.002):
    """Return two independent new arrays. Fail early on changed donor geometry.

    Arguments are Nx3 world-space arrays in the same order as Q. If vertices
    have been reordered, verify identity and use affine(site) directly instead.
    Surface XYZ is frozen. Recheck anchoring if changing the ground first.
    """
    arrays = tuple(np.asarray(v, dtype=np.float64) for v in (wood, leaves))
    for xyz, count, box in zip(arrays, site["vertices"], site["source_bounds"]):
        if xyz.shape != (count, 3) or not np.isfinite(xyz).all():
            raise ValueError("Wrong source size or invalid coordinates")
        actual = np.array([xyz.min(0), xyz.max(0)])
        if not np.allclose(actual, box, atol=tolerance, rtol=0):
            raise ValueError("Expected the Q donor pair in world coordinates")
    if not np.allclose(arrays[0][:9].mean(0), site["source_root_xyz"],
                       atol=tolerance, rtol=0):
        raise ValueError("Unexpected donor trunk ring or vertex order")
    matrix = affine(site)
    return tuple(v @ matrix[:3, :3].T + matrix[:3, 3] for v in arrays)
