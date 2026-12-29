"""Optional detail for the measured rear ranges. No changes to the building Store.

The plant paths use the two blank wall faces and the north gable of ivy_middle.
Stem paths and branch forks are in metres. The two front stems touch the folded
slates at their upper joints. The eastern plant starts on the lead apron.
No file I/O or scene interaction. Materials are already used by the oriel.
"""
from math import pi
import numpy as np
from mason3 import Store, ringpoints, skinfaces
from ivy_middle import O, U, V, FRONT, JOINT

Z = np.array([0., 0., 1.])
NORMAL = np.r_[V, 0.]
GREEN = (['vine', 'deep', 'cress', 'moss'], [.345, .388, .184, .083])
OCHRE = (['russet', 'currant', 'brick', 'chestnut', 'ember', 'oldGold', 'twig'],
         [.19, .145, .244, .196, .119, .04, .066])
SAGE = (['vine', 'cress', 'deep', 'moss', 'twig', 'chestnut'],
        [.327, .187, .148, .235, .087, .016])


def _unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1.e-10)


def _batch(store, label, v, f, materials):
    """One closed triangulated component per piece, grouped by material."""
    materials = np.asarray(materials)
    for mat in sorted(set(materials.tolist())):
        a = v[materials == mat]
        faces = f[None] + np.arange(len(a), dtype='i')[:, None, None]*v.shape[1]
        store.add(label, mat, a.reshape(-1, 3), faces.reshape(-1, 3), decor=True)


def _rods(store, label, lines, sides=5):
    if not lines:
        return
    p, q, r, s, mats = (np.asarray(a) for a in zip(*lines))
    delta = q-p
    assert np.all(np.linalg.norm(delta, axis=1) > .0004)
    d = _unit(delta)
    # Very short overlaps close the inner bend and separate successive end caps.
    p = p - d*r[:, None]*.16
    q = q + d*s[:, None]*.16
    u = _unit(np.cross(d, np.where((np.abs(d[:, 2]) < .9)[:, None], Z, [1., 0., 0.])))
    v = np.cross(d, u)
    h = ringpoints(sides, 1.) @ np.stack((u, v), axis=1)
    a = np.concatenate((p[:, None]+r[:, None, None]*h,
                        q[:, None]+s[:, None, None]*h), axis=1)
    _batch(store, label, a, skinfaces(sides, 2), mats)


def _blades(store, label, rng, leaves, palette, bud=False, step=False):
    """Folded, closed, pointed leaves or small pale umbels. Origin is on the stem."""
    if not leaves:
        return
    p, axis, r = (np.asarray(a) for a in zip(*leaves))
    n = len(r)
    t = _unit(np.cross(axis, Z))
    angle = rng.normal(0., 1.16 if not step else 1.55, n)[:, None]
    tip = _unit(t*np.sin(angle) - Z*np.cos(angle) + axis*rng.uniform(.07, .89, (n, 1)))
    side = _unit(np.cross(tip, axis) + rng.normal(0., .145, (n, 3)))
    face = _unit(np.cross(side, tip))
    width = rng.uniform(.68, 1.03, n)
    if bud:
        s = np.arange(10)*2*pi/10
        l = np.tile([.91, .57], 5)
        pattern = np.c_[l*np.sin(s), .91-l*np.cos(s), .12*np.sin(s*4)]
        middle = .91
    elif step:
        pattern = np.array([[0., 0., 0.], [.29, .18, -.056], [.405, .41, .09],
                            [.266, .68, -.035], [.047, 1.03, -.102], [-.275, .65, .033],
                            [-.424, .38, -.037], [-.265, .16, .074]])
        middle = .416
    else:
        pattern = np.array([[0., 0., 0.], [.231, -.056, .062], [.438, .100, .081],
                            [.324, .253, -.049], [.586, .449, -.084], [.269, .504, .017],
                            [.029, 1.06, -.124], [-.254, .526, .056], [-.568, .385, .046],
                            [-.321, .26, -.042], [-.422, .059, -.077], [-.225, -.041, .038]])
        middle = .378
    # The petiole end of every blade is the exact terminal point of a branch.
    x, y, w = pattern.T
    m = (side*(r*width)[:, None])[:, None]
    a = (tip*r[:, None])[:, None]
    k = (face*r[:, None])[:, None]
    v = p[:, None] + m*x[:, None] + a*y[:, None] + k*w[:, None]
    centre = p[:, None] + a*middle + k*.124
    verts = np.concatenate([v, centre, centre-k*(.109 if bud else .031)], axis=1)
    size = len(pattern)
    j = np.arange(size)
    f = np.vstack([np.c_[j, (j+1)%size, j*0+size],
                   np.c_[(j+1)%size, j, j*0+size+1]])
    mats = ['bud']*n if bud else rng.choice(palette[0], n, p=palette[1])
    _batch(store, label, verts, f, mats)


def _stroke(nodes, step, rng, wobble):
    """Cubic interpolation preserves the exact attachment point at each fork."""
    q = np.asarray(nodes, float)
    tangents = np.gradient(q, axis=0)
    result = [q[0]]
    for i, (a, b) in enumerate(zip(q, q[1:])):
        length = np.linalg.norm(b-a)
        steps = max(1, round(length/step))
        t = np.arange(1, steps+1)[:, None] / steps
        k = t*t*(3-2*t)
        p = a + (b-a)*k + (tangents[i]*(1-t) - tangents[i+1]*t)*t*(1-t)
        # Stem irregularity, diminishing to zero at the exact fork.
        n = rng.normal(size=(1, len(a)))
        p += n * np.sin(pi*t) * np.sin(8*length*t)*min(wobble, .042*length)
        result.extend(p)
    return np.asarray(result)


def _profile(z, upper):
    """Smooth drape over the real corbel and drip projections on each wall."""
    if upper:
        return np.interp(z, [84.55, 84.66, 84.88, 86.52, 86.75, 86.895, 87.17, 87.4],
                         JOINT + np.array([.055, .055, .009, .009, .119, .183, .183, .089]))
    return np.interp(z, [85.65, 85.815, 86.06, 86.145, 86.318, 86.855, 86.97, 87.65],
                     FRONT + np.array([0., .068, .068, .055, .179, .179, .068, .068]))


def _place(iz, upper, reach=.048):
    i, z = np.asarray(iz).T
    r = _profile(z, upper) + reach
    return np.c_[O + i[:, None]*U + r[:, None]*V, z]


def _clear(i, z, upper):
    if upper:
        return (z > 84.679) & (z < 87.23) & (i < 11.06) & (i > 6.45)
    # Keep the western corner of the wall's top band exposed.
    ceiling = 87.476 - np.clip((-3.136-i)*.674, 0., .493)
    return (z > 85.62-1.205*np.abs(i)) & (z < ceiling) & (np.abs(i) < 4.41)


class _Vine:
    def __init__(self, store, label, seed, palette, upper=False):
        self.store = store
        self.label = label
        self.rng = np.random.default_rng(seed)
        self.palette = palette
        self.upper = upper
        self.stems, self.sprigs, self.leaves, self.buds = [], [], [], []

    def grow(self, nodes, radius, width, density, start=0., root=False, pendant=False):
        rng, upper = self.rng, self.upper
        path = _stroke(nodes, .067, rng, .032)
        n = len(path)
        s = np.linspace(0., 1., n)
        # A hanging stem frees itself from the wall gradually beyond its fork.
        lift = .048 + (.115*np.sin(1.83*s) if pendant else 0.)
        centre = _place(path, upper, lift)
        r = radius*(1.-.848*s)
        if root:
            # Seeded cracks above the roof junctions and in the rear lead bed.
            foot = centre[0].copy()
            foot[2] = 84.615 if upper else 80.385
            foot[:2] = O + path[0, 0]*U + (JOINT+.036 if upper else .236)*V
            self.stems.append((foot, centre[0], .0037, radius, 'stem'))
        for i in range(1, n):
            self.stems.append((centre[i-1], centre[i], r[i-1], r[i], 'stem'))
        # Short adhesive rootlets hold the older growth to the blank stone.
        if not pendant:
            for i in range(1, n, 7):
                x, z = path[i]
                face = JOINT+.009 if upper else FRONT
                if abs(_profile(z, upper)-face) > .0001:
                    continue
                pad = np.r_[O + (x+.028)*U + (face-.0015)*V, z+.022]
                self.stems.append((centre[i], pad, min(.0082, r[i]), .0037, 'tendril'))
        for i in range(1, n):
            if path[i, 1] < start or rng.random() > density:
                continue
            reach = rng.uniform(.33, 1.) * width
            steps = max(2, round(reach/.072))
            t = np.linspace(0., 1., steps+1)
            direction = _unit(np.array([(-1.)**i*rng.uniform(.38, 1.), rng.normal(-.17, .68)]))
            lateral = path[i]+reach*t[:, None]*direction
            lateral[:, 0] += rng.uniform(-.044, .044)*np.sin(t*pi*1.5)
            lateral[:, 1] -= (.22 if pendant else .135)*t*t
            clear = _clear(*lateral.T, upper)
            if not clear.all():
                stop = np.flatnonzero(~clear)[0]
                if stop < 2:
                    continue
                lateral = lateral[:stop]
                t = t[:stop]
            deps = .047 + t*rng.uniform(.152, .294)
            if pendant:
                deps += lift[i]-.048
            verts = _place(lateral, upper, deps)
            verts[0] = centre[i]
            thick = rng.uniform(.0061, .0111)
            for j in range(1, len(verts)):
                a, b = verts[j-1], verts[j]
                self.sprigs.append((a, b, thick*(1-.79*t[j-1]), thick*(1-.79*t[j]), 'tendril'))
                for f in ([1., .48] if rng.random() < .80 else [1.]):
                    p = f*b+(1.-f)*a
                    size = rng.uniform(.087, .168)
                    if _profile(p[2], upper) - (p[:2]-O)@V > -.071:
                        continue
                    self.leaves.append((p, NORMAL, size))
                    if self.palette is GREEN and j == len(verts)-1 and f == 1. and rng.random() < .31:
                        self.buds.append((p, NORMAL, rng.uniform(.029, .049)))

    def emit(self):
        _rods(self.store, self.label+'Stems', self.stems, 6)
        _rods(self.store, self.label+'Shoots', self.sprigs, 4)
        _blades(self.store, self.label+'Leaves', self.rng, self.leaves, self.palette)
        _blades(self.store, self.label+'Buds', self.rng, self.buds, self.palette, True)


def _walls(b):
    b.tag = 'STUDY_Foliage_IvyMiddle'
    # An evergreen loop and several irregular curtains flank the single pot.
    green = _Vine(b, 'Front', 723009, GREEN)
    a, c, d, e = (-3.81, 83.04), (-2.39, 83.89), (-2.754, 85.19), (-3.37, 86.533)
    f, k, h, l = (-2.11, 86.39), (-1.58, 86.55), (-.93, 86.392), (-.37, 86.5)
    green.grow([(-4., 80.532), (-3.91, 81.24), (-4.079, 82.21), a,
                (-3.13, 83.26), c, (-2.32, 84.54), d, (-3.11, 85.71), e,
                (-3.93, 86.89), (-4.11, 87.19)], .043, .51, .94, 83.812, True)
    green.grow([c, (-1.99, 84.453), (-2.07, 85.45), f, k, h, l, (-.046, 86.65)],
               .027, .478, .96)
    green.grow([a, (-3.76, 83.59), (-3.37, 84.36), (-3.51, 85.098),
                (-3.696, 85.83), e], .028, .415, .98, 83.615)
    green.grow([d, (-2.26, 85.65), (-1.33, 85.484), (-.55, 85.871),
                (-.12, 86.202)], .021, .519, .96)
    green.grow([e, (-2.846, 86.783), (-2.459, 86.59), f], .019, .522, .93)
    green.grow([e, (-3.261, 85.851), (-3.002, 85.19), (-3.19, 84.323),
                (-3.119, 83.698)], .017, .457, .9, pendant=True)
    green.grow([e, (-3.96, 86.226), (-4.03, 85.37), (-3.905, 84.723)],
               .016, .378, .97, pendant=True)
    green.grow([k, (-1.656, 85.917), (-1.29, 85.169), (-1.381, 84.463)],
               .016, .413, .91, pendant=True)
    green.grow([h, (-.77, 85.824), (-.748, 85.127)], .014, .411, .98, pendant=True)
    green.grow([l, (-.188, 86.013), (-.31, 85.511)], .014, .306, .835, pendant=True)
    green.grow([h, (-1.62, 86.692), (-2.17, 86.738), (-2.875, 86.467)],
               .013, .388, .861, pendant=True)
    green.grow([e, (-3.831, 86.431), (-4.221, 86.945), (-4.286, 87.108)],
               .013, .368, .931)
    green.grow([l, (-.73, 86.856), (-1.263, 86.723)], .012, .302, .844)
    green.emit()

    # Autumn Virginia creeper. The paler central stone patch remains visible.
    red = _Vine(b, 'Amber', 27051, OCHRE)
    a, c, d = (3.92, 85.62), (3.61, 86.778), (2.734, 86.853)
    e, f = (2.232, 87.142), (1.54, 87.195)
    red.grow([(4., 80.532), (4.074, 81.33), (3.802, 82.51), (3.972, 83.72),
              (3.638, 84.577), a, (4.13, 86.308), c, d, e, f, (.876, 87.008)],
             .038, .514, .877, 84.894, True)
    red.grow([a, (3.487, 85.413), (2.957, 85.676), (2.851, 86.416), d],
             .023, .313, .62)
    red.grow([c, (3.91, 87.083), (4.23, 86.865)], .017, .334, .818)
    red.grow([d, (2.293, 86.342), (2.08, 86.066), (1.65, 85.234), (1.45, 84.48)],
             .017, .353, .821, pendant=True)
    red.grow([e, (2.85, 87.207), (3.332, 86.979)], .015, .351, .89)
    red.grow([f, (1.42, 86.908), (1.135, 86.51)], .014, .425, .82, pendant=True)
    red.grow([a, (3.175, 85.39), (2.87, 84.803), (2.548, 84.546)],
             .014, .263, .699, pendant=True)
    red.grow([f, (1.976, 87.299), (2.412, 87.049), (2.979, 86.637)],
             .014, .344, .883)
    red.grow([a, (4.082, 86.027), (4.146, 86.544)], .011, .272, .817)
    red.emit()

    # Green mantle beneath the taller eave, with a break above the lead apron.
    upper = _Vine(b, 'Upper', 190476, GREEN, True)
    a, c, d, e = (10.366, 85.306), (10.18, 86.64), (9.05, 86.636), (8.045, 86.74)
    upper.grow([(10.289, 84.731), a, (10.461, 85.814), c, (9.576, 86.857), d, e,
                (7.39, 86.859), (7.096, 86.541)], .035, .514, .979, root=True)
    upper.grow([a, (9.88, 85.514), (9.744, 86.255), c, (10.628, 86.813)],
               .024, .438, .9)
    upper.grow([c, (10.732, 86.385), (10.718, 85.541), (10.45, 84.744)],
               .02, .499, .939, pendant=True)
    upper.grow([d, (8.674, 86.141), (8.33, 85.704), (8.624, 85.039)],
               .019, .494, .936, pendant=True)
    upper.grow([e, (8.08, 86.013), (7.94, 85.56), (7.759, 85.021)],
               .015, .337, .85, pendant=True)
    upper.grow([a, (9.883, 85.047), (9.195, 84.941), (8.74, 85.285)],
               .016, .298, .83)
    upper.grow([e, (8.59, 87.031), (9.124, 86.956), (9.603, 87.012), c],
               .015, .383, .941)
    upper.grow([d, (9.19, 86.306), (9.025, 85.775), (8.87, 85.061)],
               .016, .341, .822, pendant=True)
    upper.emit()


# Main forks. The second column specifies lean in X and Y and the change
# in rise, all per metre of leader. Every secondary fork inherits its leader.
# The western tips are kept below the long ridge behind the crown.
FORKS = (0, 0, 2, 3, 4, 5, 5, 7, 7, 7, 10, 10, 5, 13)
LEADERS = {0: (-.112, -.014, -.148), 2: (.055, -.065, -.225),
           4: (-.032, -.015, -.375), 5: (.078, -.156, -.130),
           7: (.055, -.33, -.225), 10: (.025, -.03, -.116)}


def _step(b):
    """One slender deciduous tree in the open well between the Step and the cross.

    The original photographs constrain the crown. The bole below the eaves is
    inferred, using the open strip from the retained grade up to the courtyard.
    """
    b.tag = 'STUDY_Foliage_IvyStep'
    rng = np.random.default_rng(7852)
    trunk, limbs, shoots, leaves = [], [], [], []
    def branch(group, pts, r0, r1, mat):
        t = np.linspace(0., 1., len(pts))
        radii = r0+(r1-r0)*t
        for i in range(1, len(pts)):
            group.append((pts[i-1], pts[i], radii[i-1], radii[i], mat))

    base = np.array([33.337, 79.419, 63.642])
    collar = np.array([33.35, 79.411, 64.496])
    a = (33.112, 79.37, 72.991)
    c = (32.959, 79.626, 77.704)
    d = (31.947, 79.911, 80.971)
    e = (31.077, 79.622, 82.862)
    f = (30.204, 78.808, 84.081)
    branch(trunk, [base, collar], .547, .341, 'stem')
    for t in np.arange(7)*2*pi/7:
        vec = np.array([np.cos(t), np.sin(t), 0.])
        branch(trunk, [collar+vec*.193, base+vec*.826+Z*.202], .128, .094, 'stem')
    branch(trunk, _stroke([collar, (33.217, 79.485, 67.114), a,
                           (33.241, 79.459, 74.728), c], .846, rng, .056), .346, .233, 'stem')
    branch(trunk, _stroke([c, d, e, f], .43, rng, .044), .23, .118, 'stem')
    # Each primary fork begins at a knot on its parent. The open side of the
    # courtyard permits the taller forks to lean out beyond the west gable.
    h = (30.311, 78.61, 85.652)
    k = (28.883, 78.294, 85.174)
    m = (32.351, 79.51, 83.58)
    n = (30.904, 77.717, 85.879)
    o = (29.33, 78.41, 87.424)
    paths = [
        ([c, (32.567, 79.881, 80.862), m, (32.513, 79.984, 85.312), (32.131, 80.363, 86.644)], .124, 83.4),
        ([m, (33.171, 79.861, 84.925), (33.076, 79.376, 86.58), (33.57, 79.22, 87.324)], .064, 84.6),
        ([d, (31.971, 79.618, 82.248), (32.318, 78.28, 83.611),
          (32.914, 77.121, 84.61), (33.676, 76.67, 85.608)], .092, 83.34),
        ([e, (30.193, 80.004, 83.118), (29.476, 80.456, 84.052), (28.386, 80.177, 84.694)], .083, 83.15),
        ([e, (30.498, 80.02, 83.657), (30.094, 79.915, 85.277),
          (30.699, 80.202, 86.191), (30.51, 80.406, 87.005)], .091, 84.01),
        ([f, (29.511, 78.604, 84.291), k, (27.811, 78.447, 85.309),
          (27.265, 78.042, 86.183)], .082, 84.32),
        ([k, (28.248, 77.587, 85.869), (27.895, 77.616, 86.829),
          (27.654, 77.088, 87.586)], .063, 85.77),
        ([f, h, (29.922, 78.019, 86.606), o, (28.524, 77.775, 88.748)], .109, 85.896),
        ([o, (28.994, 78.675, 88.313), (28.854, 78.349, 89.245)], .04, 87.976),
        ([h, (29.326, 77.105, 86.672), (29.652, 75.932, 87.483),
          (29.971, 74.497, 88.108)], .076, 86.79),
        ([e, (31.447, 78.873, 84.437), n, (31.232, 76.363, 86.715),
          (32.284, 75.32, 87.413)], .088, 85.71),
        ([n, (30.961, 77.141, 86.906), (30.452, 76.44, 88.138)], .049, 86.67),
        ([k, (28.378, 77.002, 85.373), (27.766, 76.483, 85.443),
          (27.832, 75.862, 86.604)], .054, 85.694),
        ([e, (30.617, 79.51, 83.254), (29.711, 79.445, 83.113),
          (28.979, 79.107, 83.335)], .056, 83.032),
    ]
    for index, (nodes, radius, first) in enumerate(paths):
        prior = [len(limbs), len(shoots), len(leaves)]
        path = _stroke(nodes, .286, rng, .062)
        branch(limbs, path, radius, .018, 'stem')
        indices = np.flatnonzero(path[:, 2] >= first)
        for count, i in enumerate(indices[::-3]):
            p = path[i]
            theta = count*2.4+rng.uniform(-.69, .69)+.62*len(nodes)
            axis = np.array([np.cos(theta), np.sin(theta), 0.])
            height = np.clip(89.5-p[2], .1, 1.45)
            vec = axis*rng.uniform(.31, .895)+Z*rng.uniform(.04, .765)*height
            v = _stroke([p, p+vec*.488-Z*.093, p+vec], .234, rng, .066)
            branch(limbs, v, .021, .006, 'tendril')
            for j in range(5):
                loc = v[-1-j % min(3, len(v)-1)]
                phi = theta+2.404*j+rng.uniform(-.5, .5)
                a0 = np.array([np.cos(phi), np.sin(phi), 0.])
                rise = rng.uniform(-.217, .453)
                rise = min(89.574-loc[2], rise)
                dest = loc+a0*rng.uniform(.152, .422)+rise*Z
                branch(shoots, [loc, dest], .007, .00365, 'tendril')
                for l0 in range(4):
                    angle = phi + 2.39*l0 + rng.uniform(-.42, .42)
                    normal = np.array([np.cos(angle), np.sin(angle), 0.])
                    q = loc+(dest-loc)*(1-l0*.204)
                    tip = q+rng.uniform(.132, .314)*normal+rng.uniform(-.18, .224)*Z
                    branch(shoots, [q, tip], .00475, .00216, 'twig')
                    for u in np.linspace(.149, 1., 6):
                        pos = q+(tip-q)*u
                        ax = _unit(normal+rng.normal(0., .48, 3)*[1., 1., 0.])
                        leaves.append((pos, ax, rng.uniform(.096, .207)))
        # Set each leader's bearing before adding wood thickness or leaf blades.
        # Keep the original fork, so the crown is continuous from the trunk out.
        key = FORKS[index]
        if key in LEADERS:
            lean = np.asarray(LEADERS[key])
            z0 = paths[key][0][0][2]
            def at(p):
                return p+(p[2]-z0)*lean
            for items, start in zip((limbs, shoots), prior[:2]):
                items[start:] = [(at(p), at(q), r, s, mat) for p, q, r, s, mat in items[start:]]
            start = prior[2]
            leaves[start:] = [(at(p), ax, r) for p, ax, r in leaves[start:]]
    _rods(b, 'Bole', trunk, 9)
    _rods(b, 'Limbs', limbs, 6)
    _rods(b, 'Shoots', shoots, 4)
    _blades(b, 'Leaves', rng, leaves, SAGE, step=True)


def build(grey=False, include_step=True):
    b = Store(grey)
    if not grey:
        _walls(b)
        if include_step:
            _step(b)
    return b


def additions(include_step=True):
    return dict(build(False, include_step).arrays())
