"""Identify disconnected architectural solids from evaluated, world-space triangles."""
import numpy as np

HALL = 'STR_GreatHall'
TURRET = 'STR_NorthRoundTurret'


def solids(scene, owner):
    if owner not in scene['names']:
        return
    indices = np.flatnonzero(scene['ids'] == list(scene['names']).index(owner))
    parent = {}
    def root(v):
        parent.setdefault(v, v)
        while parent[v] != v:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v
    for a, b, c in scene['f'][indices]:
        parent[root(a)] = root(b)
        parent[root(c)] = root(b)
    groups = {}
    for i in indices:
        groups.setdefault(root(scene['f'][i, 0]), []).append(i)
    for faces in groups.values():
        verts = np.unique(scene['f'][faces])
        yield np.array(faces), verts, scene['v'][verts]


def bay_cap(scene):
    # The nave roof is a long triangular prism. Its west gable defines the facade
    # plane. Only the hipped, rectangular loft projecting outside that plane qualifies.
    components = list(solids(scene, HALL))
    roofs = [v for _, _, v in components if len(v) == 6 and np.ptp(v[:, 0]) > np.ptp(v[:, 1])]
    if not roofs:
        return None
    nave = max(roofs, key=lambda v: np.ptp(v[:, 0]))
    facade = nave[:, 0].min()
    candidates = []
    for faces, verts, v in components:
        if len(v) != 8 or v[:, 0].mean() >= facade:
            continue
        if not nave[:, 1].min() < v[:, 1].mean() < nave[:, 1].max():
            continue
        levels = np.unique(v[:, 2])
        if len(levels) != 2:
            continue
        bottom, top = [v[v[:, 2] == z] for z in levels]
        if len(bottom) == len(top) == 4 and np.all(np.ptp(top[:, :2],axis=0) < np.ptp(bottom[:, :2],axis=0)):
            corner = bottom[np.lexsort((bottom[:, 1], bottom[:, 0]))[0]]
            candidates.append((faces, verts, corner))
    if len(candidates) > 1:
        raise ValueError('Ambiguous projecting bay cap')
    return candidates[0] if candidates else None


def parapet(scene):
    # The widest complete circular course forms the corbel/rim. Partial circular
    # sectors above it are individual merlons. The shaft extends below the course.
    components = list(solids(scene, TURRET))
    rings = [(f, v) for f, _, v in components if len(np.unique(v[:, 0])) > 8
             and len(v) >= 32 and len(np.unique(v[:, 2])) == 2]
    if len(rings) < 2:
        return [], []
    rim, v = max(rings, key=lambda part: np.ptp(part[1][:, 0]))
    shaft = min(rings, key=lambda part: part[1][:, 2].min())[1]
    if np.ptp(v[:, 0]) <= np.ptp(shaft[:, 0]):
        return [], []
    # The merlon foot defines the deck level. Only the top surface at that
    # level can close a crenel. The side of the projecting corbel is not a crest.
    merlons = [(f, points) for f, _, points in components
               if len(points) < 32 and points[:, 2].min() >= v[:, 2].max()]
    if not merlons:
        return [], rim
    foot = min(points[:, 2].min() for _, points in merlons)
    upper = [f for f, _ in merlons]
    for f, _, points in components:
        if points[:, 2].max() == foot:
            heights = scene['v'][scene['f'][f], 2]
            upper.append(f[(heights == foot).all(axis=1)])
    return np.concatenate(upper), rim


def belfry_sections(scene):
    """Identify the square stages under each of the two tall west pyramids."""
    components = list(solids(scene,HALL))
    tips = [v for _,_,v in components if len(v)==5 and np.ptp(v[:,2]) > 2*np.ptp(v[:,0])]
    if len(tips)!=2:
        return [], []
    sections = []
    for tip in sorted(tips,key=lambda v:-v[:,1].mean()):
        center = (tip[:,:2].min(0)+tip[:,:2].max(0))/2
        bodies = [f for f,_,v in components if len(v)==8 and
                  np.max(abs((v[:,:2].min(0)+v[:,:2].max(0))/2-center)) < .01]
        sections.append(np.concatenate(bodies) if bodies else [])
    return sections
