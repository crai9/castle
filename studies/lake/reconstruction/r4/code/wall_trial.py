"""Host proposal for the frozen Q retaining wall. Apply edit, then add build(grey).
The stair, landing, path posts and both galleries are read-only neighbours.
The original generators supply the complete mitres, cap stones, courses and piers.
"""
import hashlib
import re
from functools import lru_cache

import numpy as np

from mason3 import Store
from src.rear.geometry import banks
from src.rear.upper.common import ShellBuilder

DETAIL = "P3_RetainingWalls"
LAYOUT = ("STR_RearHighRetaining", "STR_RearTerraces")
INPUTS = {
    DETAIL: "749a02f560a7426fab9bac2b28271782552c1cb0ae5286157834536e352cffd0",
    LAYOUT[0]: "21a188af58a17d66676a09b8fd1a1cbe5c0eacad3c269b4d2a5f653684b5f338",
    LAYOUT[1]: "4cec54e32335ff89eb828222f3f2d1aa92b225ca196201df06e7dfe041234b55",
}
PARTS = re.compile(
    r"^Retaining_(West[0-5]_|WestButt[0-2]|RakePost[0-4]|Watch0($|_)|Rib7)"
)
SUMMIT = 84.35
TURN = 74.68
PASS = 66.20


@lru_cache(None)
def west():
    """Drop the two mitres below the long lamp gallery's vault."""
    stations = list(banks.WEST)
    for i, z in ((0, SUMMIT), (1, SUMMIT), (4, PASS)):
        stations[i] = (*stations[i][:2], z)
    b = ShellBuilder()
    banks.wall(b, "Retaining_West", stations, .96, bands=(-2.6,))
    # Keep the original third skyline point and step down behind the corner post.
    stations[3] = (*stations[3][:2], TURN)
    step = ShellBuilder()
    banks.wall(step, "Retaining_West", stations, .96, bands=(-2.6,))
    b.parts.update({k:v for k,v in step.parts.items() if k.startswith("Retaining_West3_")})
    return b.parts


def rib_head(v):
    """Narrow the projecting nose above its second string, keeping the old toe and crest."""
    for ring in v.reshape(-1, 4, 3):
        z = ring[0, 2]
        if z < 71.3:
            continue
        # All three upper sections remain strictly smaller than the one below.
        factor = .40 if z < 72.0 else 1.0 if z < 74.0 else .70
        side = ring[0, :2] - ring[1, :2]
        back = ring[2, :2] - ring[1, :2]
        ring[[1, 2], :2] += side * (.30 * factor / np.linalg.norm(side))
        ring[[0, 1], :2] += back * (1.12 * factor / np.linalg.norm(back))
    return v


def profile(tag, original):
    v = original.copy()
    if tag in west():
        v = west()[tag][0].copy()
        # On these mitres the planar underside otherwise leaves a shallow gap
        # over the triangulated wall crest. Seat the bed only and keep the visible top.
        if tag.startswith("Retaining_West1_Cap"):
            v[:4, 2] -= .075
        if tag.startswith("Retaining_West2_Cap"):
            v[:4, 2] -= .035
        # Follow the notch with a shallower projecting band above the upper landing.
        if tag == "Retaining_West3_Course0":
            v[[1, 2, 5, 6], 2] += 1.13
        if tag == "Retaining_West4_Course0":
            v[[0, 3, 4, 7], 2] += 1.13
    if tag.startswith("Retaining_RakePost0"):
        v[v[:, 2] > 60, 2] += SUMMIT - banks.WEST[1][2]
    if tag.startswith("Retaining_RakePost3"):
        v[v[:, 2] > 60, 2] += PASS - banks.WEST[4][2]
    if tag.startswith("Retaining_Rib7"):
        return rib_head(v)
    return v


@lru_cache(None)
def parts(k):
    # Reuse the exact Q component selection from the third study.
    from wardset3 import carve, tagged

    grey = k != DETAIL
    solids = tagged(grey)[k]
    points = np.vstack([v for v, _ in solids.values()])
    include = np.ones(len(points), bool) if k == LAYOUT[1] else carve(grey, k, points)
    entries = []
    i = j = 0
    for tag, (v, _) in solids.items():
        use = include[i:i + len(v)]
        i += len(v)
        if not use.any():
            continue
        assert use.all(), tag
        if PARTS.match(tag):
            entries.append((tag, slice(j, j + len(v)), v, profile(tag, v)))
        j += len(v)
    return entries


def edit(k, v, grey=False):
    if k not in (LAYOUT if grey else (DETAIL,)):
        return v, None, k
    assert hashlib.sha256(np.asarray(v, dtype="<f4").tobytes()).hexdigest() == INPUTS[k], k
    w = v.copy()
    for tag, indices, old, new in parts(k):
        assert np.max(np.abs(v[indices, :2] - old[:, :2])) < .0003, tag
        w[indices, 2] = new[:, 2]
        if tag.startswith("Retaining_RakePost2"):
            # Place the corner post astride the actual joint between the two levels.
            w[indices, :2] += [.26, .016]
        if tag.startswith("Retaining_WestButt2"):
            # Q's first course fixes the battered toe beside a stair cheek.
            toe = old[:, 2] < 68.2
            w[indices][toe] = v[indices][toe]
        if tag.startswith("Retaining_Rib7"):
            w[indices, :2] += new[:, :2] - old[:, :2]
    return w, None, k


def build(grey=False):
    """Rebuild only the surviving outer corner above Q's existing sixth return."""
    from shapely.geometry import Polygon, box
    import walk10 as lane

    b = ShellBuilder()
    banks.wall(b, "Retaining_Bend", banks.CORNER, 1.18)
    old = b.parts["Retaining_Bend6_Wall"][0][:4, :2]
    axes = np.array([-lane.t, -lane.u])
    p = Polygon((old - lane.at(0)) @ axes.T)
    shape = p.intersection(box(2.87, 2.055, 20, 20)).buffer(-.033, join_style=2)
    plan = np.array(shape.exterior.coords)[:-1] @ axes + lane.at(0)
    assert len(plan) == 4 and shape.area > 1.
    centre = plan.mean(0)

    def level(scale, z):
        return np.c_[centre + scale * (plan - centre), np.full(len(plan), z)]

    store = Store(grey)
    store.tag = "R4_Shoulder"
    crest = 73.30
    store.layers("Pier", "wall", [level(1, 65.43), level(1, crest - .185)])
    store.layers("Cap", "trim", [level(1.051, crest - .212), level(1.05, crest)])
    return store
