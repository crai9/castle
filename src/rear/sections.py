"""Measure rock support at the plateau cut."""

import numpy as np

CLIFF = "TER_MainCliffCampus"
SLAB = "STR_CampusPlateauSlabs"
ARCADE = "STUDY_Range_GardenArcade"


def segment_sets(scene, x):
    """Cut each solid by a vertical plane, preserving the winding of closed sections."""
    v, f = scene["v"], scene["f"]
    positive = (v[:, 0] > x)[f]
    hit = positive.any(1) & ~positive.all(1)
    tri = v[f[hit]]
    # One edge enters the positive half-space. One leaves it.
    a = tri.reshape(-1, 3)
    b = np.roll(tri, -1, axis=1).reshape(-1, 3)
    edges = (b[:, 0] > x).astype(int) - (a[:, 0] > x)

    def cross(sign):
        p, q = a[edges == sign], b[edges == sign]
        t = (x - p[:, 0]) / (q[:, 0] - p[:, 0])
        return p[:, 1:] + t[:, None] * (q[:, 1:] - p[:, 1:])

    segments = np.stack([cross(1), cross(-1)], axis=1)
    ids = scene["ids"][hit]
    return {scene["names"][i]: segments[ids == i] for i in np.unique(ids)}


def crossings(segments, y):
    """Z intersections of a vertical line with an object's cut, sorted low to high."""
    p, q = segments.transpose(1, 0, 2)
    hits = (p[:, 0] > y) != (q[:, 0] > y)
    a, b = p[hits], q[hits]
    t = (y - a[:, 0]) / (b[:, 0] - a[:, 0])
    return sorted(a[:, 1] + (b[:, 1] - a[:, 1]) * t)
