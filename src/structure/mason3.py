"""Metre-scale masonry primitives. Each emitted solid is closed. Z is global up.
The shared solids are emitted once. Only the detailed scene takes the dressing.
"""

import collections
from math import cos, pi, sin

import numpy as np

Z = np.array([0.0, 0.0, 1.0])


def unit(v):
    a = np.array(v, dtype=float)
    return a / np.linalg.norm(a)


def xyz(v, h=0.0):
    return np.r_[v, h]


def plane(a):
    return np.array([cos(a), sin(a)]), np.array([-sin(a), cos(a)])


def ringpoints(N, r, phi=0):
    th = phi + np.arange(N) * (2 * pi / N)
    return np.column_stack((r * np.cos(th), r * np.sin(th)))


def arr(v):
    return np.ascontiguousarray(v, dtype=float)


def cv(a):
    return np.ascontiguousarray(a, dtype=np.int32)


def fl(v):
    return np.ascontiguousarray(v, dtype=np.float64)


def polyfaces(n):
    # convex polygons. Global winding is fixed by each part's enclosed volume.
    return np.vstack([np.zeros(n - 2, dtype=np.int32), np.arange(1, n - 1), np.arange(2, n)]).T


def skinfaces(n, levels, closed=False, cap=True):
    faces = []
    i = np.arange(n, dtype=np.int32)
    for j in range(levels if closed else levels - 1):
        k = (j + 1) % levels
        a = j * n + i
        b = j * n + (i + 1) % n
        c = k * n + (i + 1) % n
        d = k * n + i
        faces.extend((np.c_[a, b, c], np.c_[a, c, d]))
    if not closed and cap:
        faces.extend((polyfaces(n)[:, ::-1], polyfaces(n) + (levels - 1) * n))
    return np.vstack(faces)


class Store:
    def __init__(self, grey):
        self.grey = grey
        self.data = collections.defaultdict(list)
        self.tag = None

    def select(self, k):
        self.tag = "R3_" + k
        return self

    def add(self, l, mat, v, f, decor=False):
        if self.grey and decor:
            return
        n = self.tag + "_" + l
        v = arr(v).reshape(-1, 3)
        f = cv(f).reshape(-1, 3)
        assert np.isfinite(v).all() and len(f) > 0
        a, b, c = (v - v[0])[f].transpose((1, 0, 2))
        h = np.cross(b - a, c - a)
        area = np.linalg.norm(h, axis=1).min() * 0.5
        vol = np.sum(a * np.cross(b, c)) / 6.0
        if area < 1e-9 or abs(vol) < 1e-10:
            raise ValueError((n, vol, area, v[:5]))
        if vol < 0:
            f = f[:, ::-1]
        self.data[n].append((v, f, mat, abs(vol), area, decor))

    def arrays(self):
        for k, items in self.data.items():
            mats = list(dict.fromkeys(t[2] for t in items))
            start = np.cumsum([0] + [len(t[0]) for t in items])
            v = np.vstack([t[0] for t in items])
            f = np.vstack([t[1] + int(a) for t, a in zip(items, start)])
            mi = np.concatenate([np.full(len(t[1]), mats.index(t[2]), np.int32) for t in items])
            yield (
                k,
                dict(
                    v=v,
                    f=f,
                    mi=mi,
                    mats=mats,
                    solids=len(items),
                    min_area=min(t[4] for t in items),
                    volume=sum(t[3] for t in items),
                    decor=all(t[5] for t in items),
                ),
            )

    def model(self, structural=False):
        names = []
        v = []
        f = []
        c = []
        off = 0
        for k, a in self.arrays():
            if structural and a["decor"]:
                continue
            names.append(k)
            v.append(a["v"])
            f.append(a["f"] + off)
            c.append(len(a["f"]))
            off += len(a["v"])
        return dict(
            names=np.array(names),
            v=np.vstack(v),
            f=cv(np.vstack(f)),
            ids=np.repeat(np.arange(len(c), dtype=np.int32), c),
        )

    def layers(self, l, m, stack, ring=False, decor=False):
        if self.grey and decor:
            return
        v = arr(stack)
        self.add(l, m, v, skinfaces(v.shape[1], len(v), ring), decor)

    def axial(self, l, m, p, profile, N=32, phi=0, ring=False, decor=False):
        if self.grey and decor:
            return
        dirs = ringpoints(N, 1, phi)
        a = np.empty((len(profile), N, 3))
        a[:, :, :2] = np.asarray(p[:2]) + dirs[None, :, :] * np.array([q[1] for q in profile])[:, None, None]
        a[:, :, 2] = np.array([q[0] for q in profile])[:, None]
        self.layers(l, m, a, ring, decor)

    def cyl(self, l, m, p, z, h, r, R=None, N=32, phi=0, decor=False):
        self.axial(l, m, p, [(z, r), (h, r if R == None else R)], N, phi, False, decor)

    def band(self, l, m, p, z, h, r, R, N=32, phi=0, decor=False):
        assert R > r and h > z, (self.tag, l, r, R, z, h)
        self.axial(l, m, p, [(z, r), (z, R), (h, R), (h, r)], N, phi, True, decor)

    def block(self, l, m, p, z, h, a, b, phi=0, decor=False, top=(1, 1)):
        if self.grey and decor:
            return
        assert a > 0 and b > 0 and h > z, (l, z, h, a, b)
        u, v = plane(phi)
        d = np.array([u * a / 2, v * b / 2])
        xy = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]])
        self.layers(
            l, m, [np.c_[xy @ d + p, np.full(4, z)], np.c_[(xy * top) @ d + p, np.full(4, h)]], False, decor
        )

    def rod(self, l, m, start, end, r, s=None, n=6, decor=True):
        if self.grey and decor:
            return
        start, end = arr(start), arr(end)
        axis = unit(end - start)
        a = unit(np.cross(axis, Z if abs(axis[2]) < 0.96 else [1, 0, 0]))
        b = np.cross(axis, a)
        u = ringpoints(n, 1) @ np.array([a, b])
        self.layers(l, m, [start + r * u, end + (r if s == None else s) * u], False, decor)

    def frieze(self, l, m, profile, centre, axis, out1, out2, decor=False):
        if self.grey and decor:
            return
        a, b = plane(axis)
        p = np.array(centre)
        xy = arr(profile)
        layers = [np.c_[p + xy[:, 0, None] * b + o * a, xy[:, 1]] for o in [out1, out2]]
        self.layers(l, m, layers, False, decor)

    def frame(self, l, m, layer1, layer2, decor=False):
        # Cuboidal annulus defined by four closed contours in 3D.
        self.layers(l, m, [layer1[0], layer1[1], layer2[1], layer2[0]], True, decor)


def arch(hw, sill, spring, rise, shape=0.0, ns=8):
    # Clockwise from bottom left, with a pointed or semicircular arch.
    assert spring > sill and rise > 0
    th = np.linspace(pi, 0.0, ns + 1)
    u = np.cos(th)
    v = np.maximum(0, np.sin(th))
    if shape:
        v = (1 - shape) * v + shape * (1 - abs(u)) ** 0.69
    return np.vstack(([-hw, sill], np.c_[hw * u, spring + rise * v], [hw, sill]))


def portal(
    b,
    l,
    p,
    angle,
    rin,
    rout,
    halfwidth,
    hinside,
    z,
    h,
    sill,
    spring,
    rise,
    aperture,
    mat="wall",
    shape=0.3,
    glass="glass",
    deco=1,
    ns=8,
    windows=1,
    relief=0.17,
    trim="trim",
    splay=0.0,
):
    # halfwidth is the outside half-span. The opening is a real reveal with an empty volume behind.
    u, t = plane(angle)
    c = np.asarray(p)

    def place(xz, r):
        return np.c_[c + u * r + xz[:, 0, None] * t, xz[:, 1]]

    def box(w, top, bottom):
        a = np.linspace(-w, w, ns + 1)
        return np.vstack(([-w, bottom], np.c_[a, np.full(len(a), top)], [w, bottom]))

    a = arch(aperture * 0.5, sill, spring, rise, shape, ns)
    inside = arch(aperture * 0.5 - splay, sill + splay, spring, rise - splay, shape, ns)
    assert h > spring + rise and z < sill and min(hinside + splay, halfwidth) > 0.5 * aperture, (
        b.tag,
        l,
        z,
        h,
        sill,
        spring,
        rise,
        aperture,
        halfwidth,
        hinside,
    )
    # contour bridge with triangles to corners. Interior ring surface and all side faces are closed.
    b.frame(
        l,
        mat,
        [place(box(halfwidth, h, z), rout), place(a, rout)],
        [place(box(hinside, h, z), rin), place(inside, rin)],
    )
    if b.grey:
        return
    if glass:
        k = rin + (rout - rin) * 0.34
        glassarch = a * 0.34 + inside * 0.66
        b.layers("Lights", glass, [place(glassarch, k - 0.035), place(glassarch, k)], False, True)
        if windows >= 2:
            for x in np.linspace(-0.5, 0.5, windows + 1)[1:-1]:
                x = x * (aperture - 1.32 * splay)
                b.block(
                    "Tracery",
                    trim,
                    c + u * (rout - 0.13) + t * x,
                    sill,
                    spring + rise * 0.55,
                    0.19,
                    0.085 if aperture < 1.7 else 0.12,
                    angle,
                    True,
                )
                for sign in [-1, 1]:
                    q = np.array([[x, spring + rise * 0.45], [x + sign * aperture * 0.15, spring + rise * 0.83]])
                    b.rod("Tracery", trim, *place(q, rout - 0.10), 0.044, n=5)
        if windows >= 3:
            b.block(
                "Tracery", trim, c + u * (rout - 0.13), spring - 0.15, spring - 0.035, 0.18, aperture, angle, True
            )
    if not deco:
        return
    off = min(relief, 0.85 * (halfwidth - 0.5 * aperture), 0.8 * (sill - z), 0.75 * (h - spring - rise))
    if off <= 0.012:
        return

    def border(r, s, t0, t1, mm):
        inner = arch(0.5 * aperture + r, sill - r, spring, rise + r, shape, ns)
        outer = arch(0.5 * aperture + s, sill - s, spring, rise + s, shape, ns)
        b.frame("Hoods", mm, [place(inner, t0), place(outer, t0)], [place(inner, t1), place(outer, t1)], True)

    border(-0.015, off, rout - 0.016, rout + off * 0.6, trim)
    if deco >= 2:
        border(off * 0.20, off * 0.47, rout + off * 0.60, rout + off * 0.93, "coping")
        b.block(
            "Sills",
            "coping",
            c + u * (rout + 0.12),
            sill - off - 0.105,
            sill - off + 0.038,
            0.26,
            aperture + off * 2 + 0.13,
            angle,
            True,
        )
        b.block(
            "Keys",
            "trim",
            c + u * (rout + off * 0.74),
            spring + rise - 0.02,
            spring + rise + off * 1.48,
            0.21,
            max(0.17, off * 1.14),
            angle,
            True,
            top=(1.0, 1.3),
        )


def towerwall(b, p, r, rin, N, phi, z, h, rows, m="wall", back=None):
    # One coursed annular shell, no hidden cylinder across the windows.
    da = 2 * pi / N
    C, S = cos(da * 0.5), sin(da * 0.5)
    pre = z
    for i, row in enumerate(rows):
        low, high, w, sill, spring, rise, shape, panes, *extra = row
        if low > pre + 0.0001:
            b.band("Shaft", m, p, pre, low, rin, r, N, phi - da / 2)
        assert low >= pre - 0.0001
        for j in range(N):
            angle = phi + j * da
            opts = extra[0].copy() if extra else {}
            use = opts.pop("use", None)
            if (use and not use(j)) or (back and back(angle, low)):
                u, v = plane(angle)
                xy = [
                    p + u * rad * C + v * rad * S * sign for rad, sign in [(rin, -1), (r, -1), (r, 1), (rin, 1)]
                ]
                b.layers("Shaft", m, [np.c_[xy, np.full(4, t)] for t in (low, high)])
                continue
            glass = opts.pop("glass", "glass")
            if glass == "mixed":
                glass = "warm" if (j * 13 + i * 5 + 3) % 11 == 0 else "glass"
            portal(
                b,
                "Shaft",
                p,
                angle,
                rin * C,
                r * C,
                r * S,
                rin * S,
                low,
                high,
                sill,
                spring,
                rise,
                w,
                m,
                shape,
                glass,
                windows=panes,
                **opts,
            )
        pre = high
    if pre < h - 0.0001:
        b.band("Shaft", m, p, pre, h, rin, r, N, phi - da / 2)
    assert h >= pre - 0.0001


def tooth(b, p, r, z, h, count, deep, w, phi=0, mat="wall", cap=True):
    # Masonry battlements, structural guard envelope kept in the greybox.
    for j in range(count):
        a = phi + j * 2 * pi / count
        u, t = plane(a)
        centre = p + u * (r - deep / 2)
        b.block("Parapet", mat, centre, z, h, deep, w, a)
        if cap:
            b.block("Copes", "coping", centre, h, h + 0.105, deep + 0.075, w + 0.1, a, True)


def parapet(b, p, r, z, h, phi, N, depth=0.5):
    b.band("Parapet", "wall", p, z, h, r - depth, r, N * 2, phi)
    b.band("Parapet", "trim", p, h, h + 0.14, r - depth - 0.04, r + 0.08, N * 2, phi)
    tooth(b, p, r, h + 0.14, h + 0.67, N, depth, pi * r / N, phi)


def polygon_roof(b, p, z, tip, r, N=12, phi=0, shape="sweep", material="slate", spike=0.8):
    assert tip > z + spike
    h = tip - z - spike
    if shape == "sweep":
        prof = [(z, r), (z + 0.04 * h, r * 0.919), (z + 0.11 * h, r * 0.82), (tip - spike, 0.09)]
    elif shape == "hood":
        prof = [(z, r), (z + 0.09 * h, r * 0.97), (z + 0.28 * h, r * 0.67), (tip - spike, 0.11)]
    elif shape == "square":
        prof = [(z, r), (z + 0.09 * h, r * 0.92), (tip - spike, 0.12)]
    else:
        prof = [(z, r), (tip - spike, 0.09)]
    b.axial("Roof", material, p, prof, N, phi)
    if spike:
        b.axial(
            "Finial",
            "metal",
            p,
            [(tip - spike, 0.104), (tip - spike * 0.74, 0.122), (tip - spike * 0.63, 0.073), (tip, 0.025)],
            8,
            0,
            False,
            True,
        )
    if b.grey:
        return
    for u in ringpoints(N, 1, phi):
        for (a, w), (c, v) in zip(prof, prof[1:]):
            b.rod("Ridges", "lead", xyz(p + u * (w + 0.025), a), xyz(p + u * (v + 0.013), c), 0.046, 0.036, 5)


def dome(b, p, z, tip, r, N=24, phi=0, spike=0.85):
    ang = np.linspace(0, 1.50, 13)
    h = tip - z - spike
    prof = [(z + h * sin(a), r * cos(a)) for a in ang] + [(tip - spike, r * 0.067)]
    b.axial("Roof", "copper", p, prof, N, phi)
    if spike:
        b.axial(
            "Finial",
            "metal",
            p,
            [
                (tip - spike, r * 0.075),
                (tip - spike * 0.82, r * 0.065),
                (tip - spike * 0.75, 0.11),
                (tip - spike * 0.56, 0.20),
                (tip - spike * 0.37, 0.105),
                (tip - spike * 0.23, 0.136),
                (tip, 0.021),
            ],
            10,
            phi,
            False,
            True,
        )
    if b.grey:
        return
    for u in ringpoints(N // 2, 1, phi):
        for (a, w), (c, v) in zip(prof, prof[1:]):
            b.rod("Ridges", "lead", xyz(p + u * (w + 0.026), a), xyz(p + u * (v + 0.026), c), 0.047, n=5)


def brackets(b, p, r, z, over=0.37, count=32, phi=0, h=0.65, w=0.31):
    if b.grey:
        return
    for j in range(count):
        a = phi + 2 * pi * j / count
        u, t = plane(a)
        b.block(
            "Brackets",
            "trim",
            p + u * (r + 0.28 * over - 0.025),
            z - h,
            z - 0.17,
            over * 0.66 + 0.08,
            w * 0.76,
            a,
            True,
            top=(1.19, 1.1),
        )
        b.block("Brackets", "coping", p + u * (r + 0.47 * over - 0.02), z - 0.17, z, over + 0.07, w, a, True)
