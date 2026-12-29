"""Second blind bay, U detail only. Pure NumPy operations on world-metre arrays.

Pass the original measured Q tree pairs. Replace only the two corresponding U
instance placements. Keep U's other four instances and every original donor.
Rock blocks are zero-based chunks of STUDY_Ascent_FracturedCrag, 42 vertices
and 80 triangles apiece. All array-returning functions allocate new arrays.
"""
from pathlib import Path
import json

import numpy as np


def settings():
    return json.loads(Path(__file__).with_name("pocket.json").read_text())


def pair_matrix(code):
    """World-to-world column matrix from original Q donor to adjusted U copy."""
    site = settings()["pairs"][code]
    yaw, tilt = np.deg2rad([site["yaw_deg"], site["lean_about_world_y_deg"]])
    a, b = np.cos(yaw), np.sin(yaw)
    c, d = np.cos(tilt), np.sin(tilt)
    rotation = np.array([[c*a, -c*b, d], [b, a, 0.], [-d*a, d*b, c]])
    m = np.eye(4)
    m[:3, :3] = rotation @ np.diag(site["scale_xyz"])
    m[:3, 3] = site["buried_root_xyz"] - m[:3, :3] @ site["source_root_xyz"]
    return m


def place(code, wood_xyz, leaf_xyz):
    """Check both donors, return world-space vertices for the two linked parts."""
    site = settings()["pairs"][code]
    arrays = [np.asarray(p, dtype=np.float64) for p in (wood_xyz, leaf_xyz)]
    for p, count, bounds in zip(arrays, site["vertices"], site["source_bounds"]):
        if p.shape != (count, 3) or not np.isfinite(p).all():
            raise ValueError("Unexpected donor array")
        if not np.allclose([p.min(0), p.max(0)], bounds, atol=.002, rtol=0):
            raise ValueError("Check original world-space donor identity")
    if not np.allclose(arrays[0][:9].mean(0), site["source_root_xyz"], atol=.002, rtol=0):
        raise ValueError("Root ring differs from the measured donor")
    m = pair_matrix(code)
    return tuple(p @ m[:3, :3].T + m[:3, 3] for p in arrays)


def block(code, donor_xyz):
    """Place one whole existing clast. Copy its face loops and material indices.

    Map the north and south faces to a taper fitting the space between the
    second reveal and the inner kerb. X increases east. Y increases north.
    """
    slot = settings()["stones"][code]
    p = np.asarray(donor_xyz, dtype=np.float64)
    if p.shape != (42, 3) or not np.isfinite(p).all():
        raise ValueError("Expected one complete 42-vertex clast")
    if not np.allclose([p.min(0), p.max(0)], slot["source_bounds"], atol=.002, rtol=0):
        raise ValueError("Check fractured-crag order and world coordinates")
    a, b, c = ((p - p.min(0)) / np.ptp(p, axis=0)).T
    left, right = slot["x_limits"]
    west, east = slot["south_y_at_x_limits"]
    south = west + a * (east - west)
    base, top = slot["z_limits"]
    return np.stack([left + a * (right - left), south + b * (slot["north_y"] - south),
                     base + c * (top - base)], axis=1)


def stones(crag_xyz):
    """Two separate independent arrays, in A then B order. No in-place changes."""
    points = np.asarray(crag_xyz)
    if points.shape != (812 * 42, 3):
        raise ValueError("Expected the unmodified U fractured-crag survey")
    result = []
    for key, spec in settings()["stones"].items():
        start = spec["block_index"] * 42
        result.append(block(key, points[start:start+42]))
    return tuple(result)
