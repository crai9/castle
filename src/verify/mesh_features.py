"""Identify disconnected architectural solids from evaluated, world-space triangles."""

import numpy as np

HALL = "STR_GreatHall"


def solids(scene, owner):
    if owner not in scene["names"]:
        return
    indices = np.flatnonzero(scene["ids"] == list(scene["names"]).index(owner))
    parent = {}

    def root(v):
        parent.setdefault(v, v)
        while parent[v] != v:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v

    for a, b, c in scene["f"][indices]:
        parent[root(a)] = root(b)
        parent[root(c)] = root(b)
    groups = {}
    for i in indices:
        groups.setdefault(root(scene["f"][i, 0]), []).append(i)
    for faces in groups.values():
        verts = np.unique(scene["f"][faces])
        yield np.array(faces), verts, scene["v"][verts]


def bay_cap(scene):
    # The nave roof is a long triangular prism. Its west gable defines the facade
    # plane. Only the hipped, rectangular loft projecting outside that plane qualifies.
    components = list(solids(scene, HALL))
    roofs = [v for _, _, v in components if len(v) == 6 and np.ptp(v[:, 0]) > np.ptp(v[:, 1])]
    if not roofs:
        return None
    nave = max(roofs, key=lambda v: np.ptp(v[:, 0]))
    facade = nave[:, 0].min()
    centre_y = (nave[:, 1].min() + nave[:, 1].max()) / 2
    candidates = []
    for faces, verts, v in components:
        if len(v) != 8 or v[:, 0].mean() >= facade:
            continue
        # The bay spans the nave centre. The nearby tapered pinnacle courses do not.
        if not v[:, 1].min() < centre_y < v[:, 1].max():
            continue
        levels = np.unique(v[:, 2])
        if len(levels) != 2:
            continue
        bottom, top = [v[v[:, 2] == z] for z in levels]
        if len(bottom) == len(top) == 4 and np.all(
            np.ptp(top[:, :2], axis=0) < np.ptp(bottom[:, :2], axis=0)
        ):
            corner = bottom[np.lexsort((bottom[:, 1], bottom[:, 0]))[0]]
            candidates.append((faces, verts, corner))
    if len(candidates) > 1:
        raise ValueError("Ambiguous projecting bay cap")
    return candidates[0] if candidates else None
