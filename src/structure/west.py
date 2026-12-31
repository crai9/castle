"""Western shore, all dimensions in metres.

The E2 oval and T hillside share the dimensions reviewed in J. The two
revised turrets include the higher sill on S01. Ground and water are separate.
Adapted from studies/lake/l3b/code/oval.py and l3d/code/{rise,variant}.py.
"""

from math import cos, pi, radians, sin

import numpy as np

from .mason3 import Store

# Field centre, long-axis bearing, playing height and stand arc.
CENTRE = (-163.0, 104.0)
BEARING = radians(18.0)
FIELD_Z = 16.1
HALF_ARC = 0.64
PITCH = 0.08

# Centre X/Y, shaft radius, floor, eave and tip elevations.
TOWERS = {
    "S01": (-103.65, 70.5, 3.38, 34.3, 43.8, 53.1),
    "S02": (-95.55, 74.1, 3.50, 42.5, 53.25, 63.35),
    "S07": (-91, 6, 3.52, 31.8, 42, 52),
}


def _triangulate(face):
    """Keep the diagonal and vertex order of the original closed solids."""
    if len(face) == 4:
        a, b, c, d = face
        yield a, b, c
        yield a, c, d
    else:
        # The 32-sided tower caps clip alternate corners on each pass.
        if len(face) != 32:
            raise ValueError("Expected a quad or a 32-sided tower cap")
        while len(face) > 2:
            for i in range(0, len(face), 2):
                yield face[i - 1], face[i], face[i + 1]
            face = face[1::2]


def _solid(store, name, material, vertices, faces, decor=False):
    # The two banks and the two wall returns wind in opposite directions.
    # Reverse complete faces before splitting them, retaining the starting corner.
    v = np.asarray(vertices, dtype=float)
    a, b, c, d = v[[0, 1, len(v) // 2 - 1, len(v) // 2]]
    if np.dot(np.cross(b - a, c - a), d - a) < 0:
        faces = [[f[0], *f[:0:-1]] for f in faces]
    store.add(name, material, v, [t for f in faces for t in _triangulate(f)], decor)


def build(grey: bool) -> Store:
    store = Store(grey)
    store.tag = "L3"
    _oval(store)
    store.tag = "West"
    _hillside(store)
    return store


def _oval(store):
    grey = store.grey
    axis = np.array([sin(BEARING), -cos(BEARING)])
    inland = axis[::-1] * [-1, 1]

    # Local x follows the long axis. The water side is negative y.
    def at(x, y):
        return CENTRE + x * axis + y * inland

    def rim(t, r):
        return at((37 + r) * sin(t), side * (17 + r) * cos(t))

    def emit(name, material, vertices, decor=False):
        faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        _solid(store, name, material, vertices, faces, decor)

    def brick(n, xy, z, Z, m="wall", decor=False):
        if decor and grey:
            return
        emit(n, m, [[*a, h] for h in (z, Z) for a in xy], decor)

    def box(n, a, b, r, R, z, Z, m="wall", decor=False):
        brick(n, [rim(a, r), rim(b, r), rim(b, R), rim(a, R)], z, Z, m, decor)

    def beam(n, a, b, w, m="wood", decor=False):
        if grey and decor:
            return
        a = np.array(a)
        b = np.array(b)
        d = b - a
        d /= np.linalg.norm(d)
        x = np.cross(d, [0, 0, 1] if abs(d[2]) < 0.95 else [1, 0, 0])
        x *= w / 2 / np.linalg.norm(x)
        y = np.cross(d, x)
        emit(n, m, [t + h for t in (a, b) for h in (-x - y, x - y, x + y, -x + y)], decor)

    def arch(a, b, r, R, z, Z, h, name, m="wall", decor=False):
        if decor and grey:
            return
        rad = (b - a) * 24
        c = (h**2 - rad**2) / (2 * rad)

        def arrow(t):
            return z + np.sqrt(max(0, (rad + c) ** 2 - (abs((t - (a + b) / 2) * 48) + c) ** 2))

        ticks = np.linspace(a, b, 13)
        for left, t in zip(ticks, ticks[1:]):
            emit(
                name,
                m,
                [
                    [*rim(u, v), w]
                    for v in [r, R]
                    for u, w in [(left, arrow(left)), (t, arrow(t)), (t, Z), (left, Z)]
                ],
                decor,
            )

    def cap(t, w, H):
        def path(offset):
            return [
                rim(t - j, 12 - k)
                for j, k in [
                    (offset / 49, offset),
                    (-offset / 49, offset),
                    (-offset / 49, -offset),
                    (offset / 49, -offset),
                ]
            ]

        for a in [t - w / 49, t + w / 49]:
            for r in [12 - w, 12 + w]:
                box("TurretPosts", a - 0.004, a + 0.004, r - 0.19, r + 0.19, FIELD_Z, H - 2.6, "wood")
        brick("Lintel", path(w + 0.23), H - 2.84, H - 2.59, "dark")
        brick("Eaves", path(w + 0.36), H - 2.59, H - 2.42, "trim", True)
        emit("Hips", "slate", [[*a, z] for v, z in [(w + 0.37, H - 2.43), (0.53, H)] for a in path(v)])
        brick("Crown", path(0.56), H, H + 0.09, "trim", True)
        for u in [t - w / 49, t + w / 49]:
            for r in [12 - w, 12 + w]:
                beam(
                    "HipTrim",
                    [*rim(u, r), H - 2.42],
                    [*rim(t + (u - t) * 0.53 / w, 12 + (r - 12) * 0.53 / w), H],
                    0.09,
                    "trim",
                    True,
                )

    # Ovoid core in strips across the field with an outer walk and no end seating.
    ticks = np.r_[
        np.linspace(-pi / 2, -HALF_ARC, 33)[:-1],
        np.linspace(-HALF_ARC, HALF_ARC, 65),
        np.linspace(HALF_ARC, pi / 2, 33)[1:],
    ]

    # Quads across the short axis. Split narrow end caps with a short flat seam.
    def both(t, r, c):
        return at((37 + r) * sin(t), c * (17 + r) * max(cos(t), 0.0004))

    for a, b in zip(ticks, ticks[1:]):
        rect = [both(t, 0, c) for t, c in [(a, -1), (b, -1), (b, 1), (a, 1)]]
        brick("Core", rect, -3.8, FIELD_Z - 0.42, "dark")
        brick("Turf", rect, FIELD_Z - 0.42, FIELD_Z, "grass")
    for side in [-1, 1]:
        for a, b in zip(ticks, ticks[1:]):
            box("Apron", a, b, 0, 4, -4.5, FIELD_Z - 0.36, "dark")
            box("Walk", a, b, 0, 4, FIELD_Z - 0.36, FIELD_Z, "sand")
            if abs((a + b) / 2) > HALF_ARC:
                if (a + b) / 2 > -pi / 2 + 0.09:
                    box("EndWall", a, b, 3.77, 4, FIELD_Z, FIELD_Z + 0.98, "wall")
                    box("EndCoping", a, b, 3.71, 4.06, FIELD_Z + 0.98, FIELD_Z + 1.08, "trim", True)
                box("EndString", a, b, 4, 4.1, FIELD_Z - 0.42, FIELD_Z - 0.18, "trim", True)

        # Sixteen structural bays with paired lancets above. Gallery remains open behind.
        for j in range(16):
            a = -HALF_ARC + j * PITCH
            b = a + PITCH
            t = (a + b) * 0.5
            grid = np.linspace(a, b, 5)
            for left, h in zip(grid, grid[1:]):
                if side < 0:
                    box("Retaining", left, h, 4, 11.75, -7.25, 11.98, "dark")
                    box("Gallery", left, h, 4, 15, 11.98, 12.4)
                    box("InnerWall", left, h, 4, 9, 12.4, FIELD_Z - 0.43)
                    box("Deck", left, h, 4, 15, FIELD_Z - 0.43, FIELD_Z)
                    box("Course", left, h, 15, 15.26, 11.99, 12.38, "trim", True)
                    box("Course", left, h, 15, 15.22, FIELD_Z - 0.44, FIELD_Z + 0.03, "trim", True)
                else:
                    box("HillBase", left, h, 4, 15, -3, FIELD_Z - 0.44, "dark")
                    box("HillDeck", left, h, 4, 15, FIELD_Z - 0.44, FIELD_Z)
                box("BackRail", left, h, 14.77, 15, FIELD_Z, FIELD_Z + 5.6, "wood")
                box("RailCap", left, h, 14.72, 15.12, FIELD_Z + 5.6, FIELD_Z + 5.77, "oak", True)
            if side < 0:
                arch(a + 0.012, b - 0.012, 13.35, 15, 10.04, 11.98, 1.69, "WaterArch")
                arch(a + 0.012, b - 0.012, 15, 15.15, 10.04, 11.88, 1.69, "OuterRib", "trim", True)
                arch(a + 0.012, b - 0.012, 11.75, 13.35, 9.96, 11.98, 1.63, "Vault", "dark")
                for left, h in [(a, t), (t, b)]:
                    for u, v in [(left, left + 0.006), (h - 0.006, h)]:
                        box("Piers", u, v, 13.4, 15, 12.4, FIELD_Z - 0.43)
                    box("Sill", left + 0.006, h - 0.006, 13.4, 15, 12.4, 13.35, "dark")
                    arch(left + 0.006, h - 0.006, 13.4, 15, 14.58, FIELD_Z - 0.43, 0.89, "Arcades")
                    arch(
                        left + 0.006, h - 0.006, 15, 15.09, 14.58, FIELD_Z - 0.52, 0.89, "Archivolt", "trim", True
                    )
                for u in [a, b] if j == 15 else [a]:
                    box("Foot", u - 0.016, u + 0.016, 11.75, 15.57, -7.25, -1.08, "dark")
                    box("Base", u - 0.0135, u + 0.0135, 11.75, 15.34, -1.08, 0.64, "dark")
                    box("Shaft", u - 0.012, u + 0.012, 11.75, 15, 0.64, 11.98)
                    box("Reed", u - 0.006, u + 0.006, 15, 15.38, 0.64, 11.98, "wall", True)
                    for z in [0.64, 9.87, 11.79]:
                        box("Impost", u - 0.009, u + 0.009, 15, 15.51, z, z + 0.17, "trim", True)

            # Timber rake. Four radial stair aisles split five seating blocks.
            aisle = j in (1, 5, 10, 14)
            for r in [5.52, 9.4, 14.58]:
                z = FIELD_Z + 0.72 + max(0, int((r - 5.51) / 0.76)) * 0.36
                box("Posts", a, a + 0.004, r - 0.085, r + 0.085, FIELD_Z, z, "wood")
            for u in [a, b - 0.003]:
                beam("Stringer", [*rim(u, 5.48), FIELD_Z + 0.47], [*rim(u, 14.65), FIELD_Z + 4.68], 0.16)
            for i in range(12):
                y = 5.5 + 0.76 * i
                z = FIELD_Z + 0.72 + 0.36 * i
                if aisle:
                    for left, h, H in [(y, y + 0.38, z - 0.18), (y + 0.38, y + 0.76, z)]:
                        box("Treads", a, b, left, h, H - 0.23, H, "wood")
                else:
                    for left, h in [(a, t), (t, b)]:
                        box("Row", left, h, y, y + 0.76, z - 0.2, z, "wood")
                        box("Seat", left, h, y + 0.39, y + 0.75, z, z + 0.4, "wood")
                        box("Plank", left, h, y + 0.36, y + 0.76, z + 0.4, z + 0.46, "oak", True)
            if aisle:
                for i in [0, 1]:
                    box(
                        "Treads",
                        a,
                        b,
                        4.74 + i * 0.38,
                        5.12 + i * 0.38,
                        FIELD_Z,
                        FIELD_Z + (i + 1) * 0.18,
                        "wood",
                    )
            else:
                for u in [a + 0.003, b - 0.003]:
                    box("Fence", u, u + 0.0025, 5.49, 5.6, FIELD_Z + 0.72, FIELD_Z + 1.55, "wood", True)
                beam(
                    "Handrail",
                    [*rim(a, 5.54), FIELD_Z + 1.55],
                    [*rim(b, 5.54), FIELD_Z + 1.55],
                    0.11,
                    "oak",
                    True,
                )
            r = 15.14
            for left, h in [(a, b), (b, a)]:
                beam("Braces", [*rim(left, r), FIELD_Z + 0.25], [*rim(h, r), FIELD_Z + 4.94], 0.19, "oak")
            box("Upright", a - 0.0026, a + 0.0026, 14.98, 15.32, FIELD_Z, FIELD_Z + 5.74, "oak")
            if j in [0, 15]:
                u = a if j == 0 else b
                for i in range(12):
                    y = 5.5 + i * 0.76
                    H = FIELD_Z + 0.72 + 0.36 * i
                    box("RakeEdge", u - 0.002, u + 0.002, y, y + 0.76, H - 0.23, H + 1.03, "wood")
                for r in [5.62, 9.36, 14.51]:
                    box(
                        "Frame",
                        u - 0.003,
                        u + 0.003,
                        r - 0.1,
                        r + 0.1,
                        FIELD_Z,
                        FIELD_Z + 0.73 + int((r - 5.5) / 0.76) * 0.36,
                        "wood",
                    )
                for r, R, z, Z in [(5.6, 9.36, 0.7, 2.52), (9.36, 14.56, 2.5, 4.68)]:
                    for i, h in [(r, R), (R, r)]:
                        beam(
                            "Cross",
                            [*rim(u, i), FIELD_Z + 0.08],
                            [*rim(u, h), FIELD_Z + (Z if h == R else z)],
                            0.16,
                            "oak",
                        )
        if side > 0:
            for u in [-HALF_ARC, HALF_ARC]:
                box("Corner", u - 0.003, u + 0.003, 4, 5.5, FIELD_Z, FIELD_Z + 1.04)
        if side < 0:
            for u in [-HALF_ARC, HALF_ARC]:
                box("Return", u - 0.002, u + 0.002, 9, 13.4, 12.4, 13.47)
                box("EndPost", u - 0.005, u + 0.005, 12.53, 13.4, 13.47, FIELD_Z - 0.43)
                box("Corner", u - 0.003, u + 0.003, 4, 5.5, FIELD_Z, FIELD_Z + 1.04)
            cap(-0.52, 2.44, 25.85)
            cap(0.52, 2.99, 27.55)

    # North exit stair and socket across the break in the parapet.
    for a, b, z in [(-47.98, -44.58, 14.3), (-41.18, -40.74, FIELD_Z)] + [
        (-41.18 - (j + 1) * 0.34, -41.18 - j * 0.34, FIELD_Z - 0.18 * (j + 1)) for j in range(10)
    ]:
        for r, R, top, n in [
            (-1.8, 1.8, z, "Access"),
            (-2.06, -1.8, z + 1.03, "Cheek"),
            (1.8, 2.06, z + 1.03, "Cheek"),
        ]:
            brick(n, [at(t, v) for t, v in [(a, r), (b, r), (b, R), (a, R)]], -2, top)

    # The sand markings sit 8 mm above the turf in the detail pass.
    if not grey:
        for sign in [-1, 1]:
            grid = np.linspace(-1.568, 1.568, 61)
            for a, b in zip(grid, grid[1:]):
                brick(
                    "Sand",
                    [
                        at(sign * 28.8 + 6.95 * sin(t), c * 7.2 * cos(t))
                        for t, c in [(a, -1), (b, -1), (b, 1), (a, 1)]
                    ],
                    FIELD_Z - 0.04,
                    FIELD_Z + 0.008,
                    "sand",
                    True,
                )


def _hillside(store):
    grey = store.grey
    # Stations of the wall. Positive offsets face into the slope.
    ys = np.array([10, 14, 18, 22, 26, 30, 34, 38, 42, 46, 50, 54, 58, 62, 65.5])
    xs = np.interp(ys, [10, 22, 34, 66], [-94, -100.5, -105, -105])
    tops = [29, 29.4, 29.8, 30.2, 31.2, 33.2, 35, 36.1, 36.5, 36.9, 37.3, 37.7, 38.1, 38.5]

    def path(i, w):
        return [xs[i] + w, ys[i]]

    def rect(x, X, y, Y):
        return [(x, y), (X, y), (X, Y), (x, Y)]

    def loft(n, a, z, b, Z, mat="wall"):
        assert Z > z, (n, z, Z)
        v = [(*p, z) for p in a] + [(*p, Z) for p in b]
        count = len(a)
        f = [list(reversed(range(count))), list(range(count, count * 2))] + [
            [i, (i + 1) % count, count + (i + 1) % count, count + i] for i in range(count)
        ]
        decor = n.endswith(("_Belt", "_Rib", "_String", "_Corbel", "_Staff", "_Toe", "_Pier", "_Buttress"))
        _solid(store, n, mat, v, f, decor)

    def block(n, a, z, Z, m="wall"):
        loft(n, a, z, a, Z, m)

    def box(n, x, X, y, Y, z, Z, m="wall"):
        block(n, rect(x, X, y, Y), z, Z, m)

    # Wall openings go through the full thickness of each shaft.
    for code, (x, y, r, floor, e, tip) in TOWERS.items():
        N = 32
        step = 2 * pi / N

        def point(i, a):
            return (x + a * cos(step * (i - 0.5)), y + a * sin(step * (i - 0.5)))

        def disk(a):
            return [point(i, a) for i in range(N)]

        def drum(tag, a, b, z, Z, mat="wall"):
            loft(code + tag, disk(a), z, disk(b), Z, mat)

        def ring(tag, a, b, z, Z, mat="wall", skip=()):
            for i in range(N):
                if i in skip:
                    continue
                block(code + tag, [point(i, a), point(i, b), point(i + 1, b), point(i + 1, a)], z, Z, mat)

        base = {"S01": 17, "S02": 17, "S07": 18}[code]
        drum("_Foot", r + 0.45, r + 0.25, base, floor - 1.2, "dark")
        drum("_Shaft", r + 0.25, r, floor - 1.2, floor)
        lift = 2.25 if code == "S01" else 0.0
        ring("_Shaft", r - 1.6, r, floor, floor + 1 + lift)
        refine = code in ("S01", "S02")
        slots = [2, 10, 18, 22, 26, 30] if refine else [2, 10, 17, 22, 26, 30]
        ring("_Shaft", r - 1.6, r, floor + 1 + lift, floor + 2.55 + lift, skip=slots)
        ring("_Shaft", r - 1.6, r, floor + 2.55 + lift, e - 2.9 if code != "S01" else e - 0.6)
        if code != "S01":
            ring("_Shaft", r - 1.6, r, e - 2.9, e - 1.6, skip=[i for i in range(0, N, 4)])
            ring("_Shaft", r - 1.6, r, e - 1.6, e - 0.6)
        drum("_Cornice", r, r + 0.36, e - 0.6, e, "trim")
        if refine:
            # Swept foot to the cone, continuous seating over the cornice.
            drum("_Roof", r + 0.55, r - 0.25, e, e + 0.55, "slate")
            drum("_Roof", r - 0.25, r - 0.77, e + 0.55, e + 1.48, "slate")
            drum("_Roof", r - 0.77, 0.075, e + 1.48, tip, "slate")
        else:
            drum("_Roof", r + 0.55, r - 0.12, e, e + 0.64, "slate")
            drum("_Roof", r - 0.12, 0.075, e + 0.64, tip, "slate")
        if not grey:
            for z in (floor + 0.8 + lift, e - 0.96):
                ring("_Belt", r, r + 0.13, z, z + 0.17, "trim")
            if code == "S07":
                for z in [e + 1.4, e + 2.65, e + 4.4]:

                    def radius(h):
                        return 0.075 + (r - 0.195) * (tip - h) / (tip - e - 0.64)

                    for i in range(N):

                        def edge(h):
                            return [
                                point(i, radius(h)),
                                point(i, radius(h) + 0.095),
                                point(i + 1, radius(h) + 0.095),
                                point(i + 1, radius(h)),
                            ]

                        loft(code + "_Rib", edge(z), z, edge(z + 0.17), z + 0.17, "dark")
            if code != "S01":
                ring("_String", r, r + 0.10, e - 3.1, e - 2.96, "trim")
            for i in range(0, N, 2):
                block(
                    code + "_Corbel",
                    [
                        point(i - 0.24, r),
                        point(i - 0.24, r + 0.22),
                        point(i + 0.24, r + 0.22),
                        point(i + 0.24, r),
                    ],
                    e - 1.44,
                    e - 0.94,
                    "trim",
                )

    # The square lookout reserves a 3.4 m opening to the north.
    box("N02_Foot", -128, -121, 42.5, 49.5, 11, 23.25, "dark")
    box("N02_Deck", -128, -121, 42.5, 49.5, 23.25, 23.5, "trim")
    for x, X, y, Y in [
        (-128, -121, 42.5, 43.3),
        (-128, -127.2, 43.3, 49.5),
        (-121.8, -121, 43.3, 49.5),
        (-127.2, -126.2, 48.7, 49.5),
        (-122.8, -121.8, 48.7, 49.5),
    ]:
        box("N02_Parapet", x, X, y, Y, 23.5, 24.5)
        box("N02_Coping", x, X, y, Y, 24.5, 24.65, "trim")
    for j in range(5):
        x = -128 + j * 1.55
        box("N02_Merlon", x, x + 0.8, 42.5, 43.3, 24.65, 25.22)
    for x in [-128, -121.8]:
        for y in [44.2, 45.7, 47.2, 48.7]:
            box("N02_Merlon", x, x + 0.8, y, y + 0.8, 24.65, 25.22)
    if not grey:
        box("N02_Staff", -126.96, -126.82, 43.5, 43.64, 23.5, 27.3, "dark")
    # The dark footing and lighter pierced return have distinct names in J.
    box("N02_Bays", -121, -113.8, 43, 44.8, 11, 17.7, "dark")
    for x, X in [(-121, -120.2), (-118.1, -117.1), (-115, -113.8)]:
        box("N02_Bays.001", x, X, 43, 44.8, 17.7, 21.9)
    box("N02_Bays.001", -121, -113.8, 43, 44.8, 21.9, 23.1)
    box("N02_Coping", -121, -113.8, 43, 44.8, 23.1, 23.4, "trim")
    box("N02_Return", -115.6, -113.8, 44.8, 48, 12, 23.1)

    # Two rock-backed curtains. Leave the middle of the slope open.
    for i, z in enumerate(tops):
        if 4 <= i < 10:
            continue

        def strip(a, b):
            return [path(i, a), path(i, b), path(i + 1, b), path(i + 1, a)]

        n = "S03_End"
        block(n, strip(-0.94, 0.94), 13, z - 0.26)
        block("S03_Cope", strip(-1.03, 1.03), z - 0.26, z, "trim")
        if i in [1, 3, 11, 13]:
            x, y = path(i, -0.94)
            dx = (xs[i + 1] - xs[i]) * 0.25

            def butt(w):
                return [(x - w, y), (x, y), (x + dx, y + 1), (x + dx - w, y + 1)]

            loft(n + "Pier", butt(1.12), 13, butt(0.42), z - 0.8, "dark")
        if i in [0, 3, 10, 13]:
            j = i if i in (0, 10) else i + 1
            a, b = (0.94, 3.55)
            step = 1.6 if j == i else -1.6
            dx = (xs[i + 1] - xs[i]) * step / 4
            block(
                "S03_Return",
                [path(j, a), path(j, b), (xs[j] + b + dx, ys[j] + step), (xs[j] + a + dx, ys[j] + step)],
                13,
                z - 0.26,
                "dark",
            )

    # Low breastwork at the foot of the slit wall and upper return.
    box("S09_Core", -97.8, -84.4, -16.6, -11.6, 5, 20.25, "dark")
    box("S09_Face", -97.8, -84.4, -18.2, -16.6, 5, 21.15)
    box("S09_Coping", -97.8, -84.4, -18.3, -16.5, 21.15, 21.45, "trim")
    box("S09_Return", -97.8, -96.2, -16.6, -11.6, 20.25, 21.15)
    box("S09_Return", -86, -84.4, -16.6, -11.6, 20.25, 21.15)
    for i in range(5):
        x = -96.2 + 3.25 * i
        z = [25.7, 26.5, 26.5, 28.6, 32.4][i]
        n = "S10" if i < 3 else "S11"
        box(n + "_Base", x, x + 3.25, -11.6, -9.8, 5, z - 3.45, "dark")
        for a, b in [(0, 1.25), (2, 3.25)]:
            box(n + "_Slits", x + a, x + b, -11.6, -9.8, z - 3.45, z - 1.25)
        box(n + "_Slits", x, x + 3.25, -11.6, -9.8, z - 1.25, z - 0.27)
        box(n + "_Coping", x, x + 3.25, -11.7, -9.7, z - 0.27, z, "trim")
        for a in [0, 1.65]:
            box(n + "_Crown", x + a, x + a + 0.85, -11.55, -9.85, z, z + 0.68)
    box("S11_Return", -81.55, -79.95, -9.8, -6.5, 10, 32.13)

    # Keyed stone courses on the exposed faces.
    if not grey:
        for z in [15.4, 19.7]:
            box("S09_Belt", -97.8, -84.4, -18.39, -18.2, z, z + 0.28, "trim")
        for x in [-97.8, -93.6, -89.4, -85.4]:
            box("S09_Toe", x, x + 1, -19.1, -18.2, 5, 15.4, "dark")
            box("S09_Pier", x, x + 1, -18.78, -18.2, 15.68, 19.7, "dark")
        box("N02_Belt", -128, -121, 42.28, 42.5, 22.7, 23, "trim")
        for x in [-128, -122]:
            box("N02_Buttress", x, x + 1, 41.86, 42.5, 11, 22.7, "dark")
